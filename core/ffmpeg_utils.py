import os
import sys
import subprocess
import json
import urllib.request
import zipfile
import shutil
from pathlib import Path

def get_root_dir():
    # Return the absolute path of the project root
    return Path(__file__).resolve().parent.parent

def find_binaries():
    """
    Finds ffmpeg and ffprobe.
    Checks:
    1. config/settings.json custom paths
    2. Project root ffmpeg/ directory
    3. System PATH
    Returns a dict with 'ffmpeg' and 'ffprobe' paths, or None if not found.
    """
    root_dir = get_root_dir()
    settings_path = root_dir / "config" / "settings.json"
    
    ffmpeg_path = None
    ffprobe_path = None
    
    # 1. Check settings.json
    if settings_path.exists():
        try:
            with open(settings_path, 'r') as f:
                data = json.load(f)
                if data.get("ffmpeg_path") and os.path.exists(data["ffmpeg_path"]):
                    ffmpeg_path = data["ffmpeg_path"]
                if data.get("ffprobe_path") and os.path.exists(data["ffprobe_path"]):
                    ffprobe_path = data["ffprobe_path"]
        except Exception:
            pass

    # 2. Check project root ffmpeg/ directory
    local_ffmpeg_dir = root_dir / "ffmpeg"
    if not ffmpeg_path:
        local_exe = local_ffmpeg_dir / "ffmpeg.exe"
        if local_exe.exists():
            ffmpeg_path = str(local_exe)
    if not ffprobe_path:
        local_exe = local_ffmpeg_dir / "ffprobe.exe"
        if local_exe.exists():
            ffprobe_path = str(local_exe)

    # 3. Check system PATH
    if not ffmpeg_path:
        system_path = shutil.which("ffmpeg")
        if system_path:
            ffmpeg_path = system_path
    if not ffprobe_path:
        system_path = shutil.which("ffprobe")
        if system_path:
            ffprobe_path = system_path

    return {
        "ffmpeg": ffmpeg_path,
        "ffprobe": ffprobe_path
    }

def get_video_metadata(video_path):
    """
    Retrieves video metadata using ffprobe.
    Returns: {
        'width': int,
        'height': int,
        'fps': float,
        'duration': float,
        'has_audio': bool,
        'rotation': int
    }
    """
    binaries = find_binaries()
    ffprobe = binaries.get("ffprobe")
    if not ffprobe:
        raise FileNotFoundError("ffprobe not found. Please install FFmpeg.")

    # Get video stream info
    cmd = [
        ffprobe,
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,duration,nb_frames:side_data=",
        "-show_entries", "format=duration",
        "-of", "json",
        video_path
    ]
    
    try:
        startupinfo = None
        if sys.platform == "win32":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, startupinfo=startupinfo)
        data = json.loads(result.stdout)
        
        streams = data.get("streams", [])
        fmt = data.get("format", {})
        
        if not streams:
            raise ValueError("No video streams found in the file.")
            
        stream = streams[0]
        
        # Calculate FPS
        fps_str = stream.get("r_frame_rate", "30/1")
        if "/" in fps_str:
            num, den = fps_str.split("/")
            fps = float(num) / float(den) if float(den) != 0 else 30.0
        else:
            fps = float(fps_str)
            
        width = int(stream.get("width", 1080))
        height = int(stream.get("height", 1920))
        
        # Duration fallback
        duration = float(stream.get("duration") or fmt.get("duration") or 0.0)
        
        # Check rotation from side_data or tags
        rotation = 0
        # Search side data for displaymatrix (rotation)
        side_data_list = stream.get("side_data_list", [])
        for sd in side_data_list:
            if "rotation" in sd:
                rotation = int(sd["rotation"])
                
        # Also check tags for rotation (common in some files)
        tags = stream.get("tags", {})
        if "rotate" in tags:
            try:
                rotation = int(tags["rotate"])
            except ValueError:
                pass
                
        # Get audio stream presence
        audio_cmd = [
            ffprobe,
            "-v", "error",
            "-select_streams", "a",
            "-show_entries", "stream=codec_type",
            "-of", "json",
            video_path
        ]
        
        audio_result = subprocess.run(audio_cmd, capture_output=True, text=True, check=True, startupinfo=startupinfo)
        audio_data = json.loads(audio_result.stdout)
        has_audio = len(audio_data.get("streams", [])) > 0
        
        return {
            "width": width,
            "height": height,
            "fps": fps,
            "duration": duration,
            "has_audio": has_audio,
            "rotation": rotation
        }
        
    except Exception as e:
        # Fallback values
        return {
            "width": 1080,
            "height": 1920,
            "fps": 30.0,
            "duration": 10.0,
            "has_audio": False,
            "rotation": 0,
            "error": str(e)
        }

def download_ffmpeg_binaries(progress_callback=None):
    """
    Downloads FFmpeg static binaries for Windows and extracts them to the local ffmpeg/ folder.
    progress_callback receives a float value from 0.0 to 1.0 representing download progress,
    or a string message.
    """
    root_dir = get_root_dir()
    local_ffmpeg_dir = root_dir / "ffmpeg"
    local_ffmpeg_dir.mkdir(exist_ok=True)
    
    zip_path = local_ffmpeg_dir / "ffmpeg-temp.zip"
    
    # Mirror URL for Windows Build (Essentials Release)
    # Using a reliable direct link to essentials zip
    url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
    
    if progress_callback:
        progress_callback("Connecting to download server...")
        
    try:
        # Request with headers to mimic browser
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        
        import ssl
        context = ssl._create_unverified_context()
        with urllib.request.urlopen(req, context=context) as response:
            total_size = int(response.info().get('Content-Length', 0))
            downloaded = 0
            block_size = 8192
            
            with open(zip_path, 'wb') as f:
                while True:
                    buffer = response.read(block_size)
                    if not buffer:
                        break
                    downloaded += len(buffer)
                    f.write(buffer)
                    if total_size > 0 and progress_callback:
                        pct = downloaded / total_size
                        progress_callback(pct)
                        
        if progress_callback:
            progress_callback("Extracting binaries...")
            
        # Extract only ffmpeg.exe and ffprobe.exe
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            for file_info in zip_ref.infolist():
                filename = os.path.basename(file_info.filename)
                if filename in ["ffmpeg.exe", "ffprobe.exe"]:
                    # Read the binary data and write it directly
                    with zip_ref.open(file_info) as source, open(local_ffmpeg_dir / filename, 'wb') as target:
                        shutil.copyfileobj(source, target)
                        
        # Clean up zip
        if zip_path.exists():
            zip_path.unlink()
            
        if progress_callback:
            progress_callback("FFmpeg successfully installed!")
        return True
    except Exception as e:
        if zip_path.exists():
            zip_path.unlink()
        if progress_callback:
            progress_callback(f"Error downloading FFmpeg: {str(e)}")
        return False
