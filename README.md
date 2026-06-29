# 🎬 Zyra Tik Tok — Pro Video Editor

A high-performance Python + CustomTkinter desktop video editor designed to compile vertical content (TikTok/Reels/Shorts) by compositing input video layers onto background/meme templates in real-time.

![Python Version](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python)
![CustomTkinter](https://img.shields.io/badge/GUI-CustomTkinter-blueviolet?style=for-the-badge)
![OpenCV](https://img.shields.io/badge/Processing-OpenCV-green?style=for-the-badge&logo=opencv)
![FFmpeg](https://img.shields.io/badge/Engine-FFmpeg-red?style=for-the-badge&logo=ffmpeg)

---

## 🖥️ Application Preview

![Zyra Tik Tok Main Page](assets/screenshot.png)

---

## 🚀 Key Features

* **⚡ Precision Compositing**
  * Auto-loads coordinates, aspect ratios, and centering targets.
  * Drag-and-drop support for templates and background layers.
* **🎯 Real-Time Canvas Editor**
  * Resize and reposition video frames on a virtual canvas.
  * Snap-to-grid controls and alignment guides (vertical/horizontal centering).
* **⚙️ Advanced Media Controls**
  * Video Trim (set precision millisecond-level start and end cuts).
  * Speed manipulation (from `0.25x` up to `4.0x`).
  * Video rotation (90-degree steps) and orientation flips (horizontal/vertical).
  * Color grading dashboard (brightness & contrast offset sliders).
* **🔥 High-Speed FFmpeg Render Pipeline**
  * Renders vertical resolutions (720p, 1080p, 2K, 4K) at 30 or 60 FPS.
  * Hardware acceleration fallback (uses NVIDIA NVENC where available).
* **📦 Batch Render Queue**
  * Queue multiple videos to process simultaneously with matching settings.
  * View active status logs, time elapsed, progress percentage, and ETA.
* **🔌 Auto-Setup FFmpeg Installer**
  * Built-in script automatically fetches, extracts, and hooks FFmpeg and FFprobe binaries.

---

## 📁 Project Directory Structure

```text
Zyra Tik Tok/
├── app.py                      # App window frame & protocol hooks
├── main.py                     # Project bootstrap & entry launcher
├── requirements.txt            # Package specifications
├── README.md                   # Project overview & documentation
├── assets/                     # App logo, icon assets, and screenshots
├── bg/                         # Background template assets
├── config/                     # Template registry and global configs
│   ├── settings.json
│   └── templates.json
├── core/                       # Core media processing services
│   ├── batch.py                # Serial batch queue manager
│   ├── compositor.py           # Layer math & alignment rendering
│   ├── downloader.py           # Auto-installer download helper
│   ├── exporter.py             # FFmpeg process orchestrator
│   ├── ffmpeg_utils.py         # Binary resolver & probe runner
│   ├── position.py             # Coordinates, snaps, drag-drop calculations
│   └── video_loader.py         # Frame extraction & video transformations
├── ui/                         # CustomTkinter interface widgets
│   ├── export.py               # Batch render progress layout
│   ├── home.py                 # Main dashboard sidebar
│   ├── preview.py              # Canvas player & controls
│   ├── settings.py             # Setup configurations dialog
│   └── widgets.py              # Custom slider and card widgets
├── input/                      # (Git Ignored) User source media
├── output/                     # (Git Ignored) Final rendered videos
├── temp/                       # (Git Ignored) Temp audio/video segments
└── ffmpeg/                     # (Git Ignored) Dynamic binary container
```

---

## 🛠️ Setup & Installation

### 1️⃣ Clone and Prepare Directory
```bash
git clone https://github.com/your-username/zyra-tik-tok.git
cd "Zyra Tik Tok"
```

### 2️⃣ Install Dependencies
Ensure you have Python 3.10+ installed, then install all requirements:
```bash
pip install -r requirements.txt
```

### 3️⃣ Start the Application
Run the project bootstrap loader:
```bash
python main.py
```

### 4️⃣ Setup FFmpeg Engine
On the first application launch:
1. Click **⚙ SYSTEM DIAGNOSTICS & SETTINGS** at the bottom of the sidebar.
2. Under the diagnostic warnings, click **INSTALL FFmpeg ENGINE**.
3. The application will automatically download, extract, and configure the correct binaries.
