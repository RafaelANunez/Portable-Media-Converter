# Media Studio Pro: Portable Media Converter

An elegant, high-performance, and **portable** media conversion suite built with Python and PyQt6. This tool leverages the power of FFmpeg to handle video, audio, and image processing with a sleek, modern user interface.

---

## 🚀 Quick Start

To get Media Studio Pro running on your machine, follow these simple steps:

1. **Install Dependencies**: Run the provided batch file to ensure you have the necessary libraries.
* Double-click `install_dependencies.bat`.




2. **Add FFmpeg**: Place `ffmpeg.exe` and `ffprobe.exe` in the same directory as the script.
3. **Launch**: Use the runner to start the app without a background console.
* Double-click `run_app.bat`.





---

## ✨ Key Features

* **Batch Processing**: Convert multiple files simultaneously with customizable prefixes and suffixes.
* **Smart Probing**: Automatically detects media types (Video, Audio, Image, or Document) to suggest the best conversion formats.
* **Live Preview**: Generates instant thumbnails for videos, images, and even embedded album art in audio files.
* **Theme Engine**: Custom "Cyberpunk" dark theme with a built-in color picker to change accent colors on the fly.
* **Drag & Drop Feel**: Double-click empty space in the queue to quickly add files.

---

## 🛠 Technical Stack

| Component | Technology |
| --- | --- |
| **Language** | Python 3.x |
| **GUI Framework** | PyQt6 |
| **Processing Engine** | FFmpeg / FFprobe |
| **Concurrency** | QThread (for non-blocking UI during conversion) |

---

## 📸 Interface Overview

### Conversion Settings

* **Format Selection**: Tailored options based on file type (e.g., MP4/MKV for video, MP3/FLAC for audio).
* **Encoder Speed**: Choose from `ultrafast` to `veryslow` to balance conversion time versus file compression.
* **Naming Rules**: Add custom text to the beginning (prefix) or end (suffix) of your converted files automatically.

---

## 📂 Project Structure

* `portable_converter.py`: The main application logic and UI.
* 
`install_dependencies.bat`: Automates `pip install PyQt6` and checks for Python.


* 
`run_app.bat`: Launches the application using `pythonw` to suppress the terminal window.


* `/cache`: (Auto-generated) Stores temporary thumbnails for the preview window.
