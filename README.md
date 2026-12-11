# Guide: Setting Up the Woof Voice Model with Mimik

## First Step: Install Mimik

- Go to [Mimik Extension](https://mimik.westpoint.io/).
- Download and install the extension.

## Second Step: Clone the Repository

Clone this repository to your local machine.

## Requirements

1. Python
2. NumPy
3. FFmpeg

## Third Step: Install Dependencies

### Python packages

```bash
pip install --target deps -r requirements.txt
```

### System dependency: FFmpeg

Required for MP3 encoding.

**Ubuntu/Debian:**
```bash
sudo apt-get install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

**Windows:**

Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add FFmpeg to your system PATH.

## Fourth Step: Start the Server

Run the following command:

```bash
python woof_server.py
```

The server starts at:

```text
http://127.0.0.1:8765
```

### Test the server

If you have curl installed, run:

```bash
curl http://127.0.0.1:8765/health
```

Add the following URL as the **Server Base URL** in Mimik API settings:

```text
http://127.0.0.1:8765/v1
```

No API key is required.

## Fifth Step: Configure Mimik (Follow the GUI Guide)

### Step 1: Configure the API Base URL

Go to Mimik settings and open the API key section.

![Configure API Base URL](./images/add_base_url.png)

### Step 2: Configure AI Settings

Navigate to the AI section.

![AI Settings](./images/setup_ai_sound_step2.png)

Scroll down to **Video Voice Over**:

- Select your own server from the dropdown.
- Enter `juno` in the voice input field.
- Click the **Test** button to verify that the server is working.

### Step 3: Test the Voice

![Test Voice](./images/test.png)

## Notes

- Only **Juno** voice is currently enabled.
- Only **MP3** output format is supported.
- Maximum input length: **2,000 characters**.
- Model weights (`woof_int8.npz`) are bundled with the repository.

## Demo Video

https://github.com/user-attachments/assets/9568ba66-67b6-4f6a-8419-fcc3761931c9



> [!NOTE]
> This repository uses the [Woof Voice Model](https://loyal.ai/woof).
