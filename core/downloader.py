import os
from pathlib import Path
import yt_dlp
from core.ffmpeg_utils import find_binaries, get_root_dir

def download_social_video(url, progress_callback=None):
    """
    Downloads a video from a social media URL (TikTok, Facebook, YouTube, Instagram)
    using yt-dlp and places it in the input/ folder.
    
    Returns the path to the downloaded video file on success, or raises Exception.
    """
    root_dir = get_root_dir()
    input_dir = root_dir / "input"
    input_dir.mkdir(exist_ok=True)
    
    binaries = find_binaries()
    ffmpeg_path = binaries.get("ffmpeg")
    
    # Custom logger to parse yt-dlp logs
    class YTDLCallbackLogger:
        def debug(self, msg):
            if "[download]" in msg and "%" in msg:
                # Extract percent if available
                parts = msg.split()
                for p in parts:
                    if "%" in p:
                        if progress_callback:
                            progress_callback(f"Downloading: {p}")
                        break
            elif progress_callback:
                # General message
                if not msg.startswith("http") and len(msg) < 120:
                    progress_callback(msg)
                    
        def info(self, msg):
            if progress_callback:
                progress_callback(msg)
            print(msg)
            
        def warning(self, msg):
            print(f"Warning: {msg}")
            
        def error(self, msg):
            if progress_callback:
                progress_callback(f"Error: {msg}")
            print(f"Error: {msg}")

    ydl_opts = {
        'outtmpl': str(input_dir / '%(title)s.%(ext)s'),
        # Download best MP4 container formats if possible, fallback to best standard
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'logger': YTDLCallbackLogger(),
        'noprogress': True,
        # Bypasses SSL certificate issues in case the user has them in yt-dlp as well
        'nocheckcertificate': True,
    }
    
    # Supply FFmpeg directory if local build exists
    if ffmpeg_path:
        ydl_opts['ffmpeg_location'] = os.path.dirname(ffmpeg_path)

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        if progress_callback:
            progress_callback("Connecting to page & parsing info...")
            
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        
        # Deconflict actual file format written (e.g. if container got muxed to MKV)
        base, _ = os.path.splitext(filename)
        for ext in ['.mp4', '.mkv', '.mov', '.avi', '.webm']:
            full_path = base + ext
            if os.path.exists(full_path):
                return full_path
                
        if os.path.exists(filename):
            return filename
            
        raise FileNotFoundError(f"Could not locate downloaded file: {filename}")
