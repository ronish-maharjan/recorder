import sys
from pathlib import Path

# Load bundled dependencies from the local deps/ directory.
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR / "deps"))

import io
import json
import logging
import subprocess
import threading
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
from underdog_woof import Woof, SR


HOST = "127.0.0.1"
PORT = 8765
MAX_TEXT_LENGTH = 2000

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("woof-server")

log.info("Loading Underdog Woof — Juno...")
tts = Woof(voice="juno")
tts_lock = threading.Lock()
log.info("Juno is ready. Sample rate: %s Hz", SR)


def make_wav(audio: np.ndarray) -> bytes:
    audio = np.asarray(audio, dtype=np.float32)
    audio = np.nan_to_num(audio)
    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2")

    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SR)
        wav.writeframes(pcm.tobytes())

    return output.getvalue()


def make_mp3(wav_bytes: bytes) -> bytes:
    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-f", "wav",
            "-i", "pipe:0",
            "-vn",
            "-ac", "1",
            "-ar", "44100",
            "-c:a", "libmp3lame",
            "-b:a", "128k",
            "-f", "mp3",
            "pipe:1",
        ],
        input=wav_bytes,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=55,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode(errors="replace"))

    return result.stdout


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        log.info(fmt, *args)

    def send_bytes(self, status, data, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type, Authorization",
        )
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, payload):
        self.send_bytes(
            status,
            json.dumps(payload).encode(),
            "application/json",
        )

    def do_OPTIONS(self):
        self.send_bytes(204, b"", "text/plain")

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {
                "status": "ok",
                "engine": "underdog-woof",
                "voice": "juno",
                "sample_rate": SR,
            })
            return

        self.send_json(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/v1/audio/speech":
            self.send_json(404, {"error": "Unknown endpoint"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))

            if length <= 0 or length > 64 * 1024:
                self.send_json(413, {"error": "Invalid request size"})
                return

            payload = json.loads(self.rfile.read(length))

            text = payload.get("input", "")
            voice = payload.get("voice", "juno")
            response_format = payload.get("response_format", "mp3")

            if not isinstance(text, str) or not text.strip():
                self.send_json(400, {"error": "Input text is required"})
                return

            if len(text) > MAX_TEXT_LENGTH:
                self.send_json(400, {"error": "Text is too long"})
                return

            if not isinstance(voice, str) or voice.lower() != "juno":
                self.send_json(400, {"error": "Only the Juno voice is enabled"})
                return

            if response_format != "mp3":
                self.send_json(400, {"error": "Only mp3 output is supported"})
                return

            log.info("Generating Juno narration (%d characters)", len(text))

            # Serialize inference because Woof uses shared model/RNG state.
            with tts_lock:
                audio = tts(text.strip())

            wav_bytes = make_wav(audio)
            mp3_bytes = make_mp3(wav_bytes)

            self.send_bytes(200, mp3_bytes, "audio/mpeg")

            log.info(
                "Generated %.1f seconds of Juno narration",
                len(audio) / SR,
            )

        except json.JSONDecodeError:
            self.send_json(400, {"error": "Invalid JSON"})

        except subprocess.TimeoutExpired:
            self.send_json(504, {"error": "Audio conversion timed out"})

        except (BrokenPipeError, ConnectionResetError):
            log.warning("Client disconnected during synthesis")

        except Exception:
            log.exception("TTS request failed")
            self.send_json(500, {"error": "Speech generation failed"})


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    log.info("Woof API listening on http://%s:%s", HOST, PORT)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log.info("Stopping Woof API...")
    finally:
        server.server_close()

