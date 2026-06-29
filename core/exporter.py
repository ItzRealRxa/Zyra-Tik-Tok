import os
import sys
import subprocess
import re
import threading
import json
from pathlib import Path
from PIL import Image
from core.ffmpeg_utils import find_binaries, get_video_metadata
from core.position import PositionManager

class Exporter:
    def __init__(self, progress_callback=None, status_callback=None):
        self.progress_callback = progress_callback
        self.status_callback = status_callback
        self.process = None
        self.is_cancelled = False

    def cancel(self):
        self.is_cancelled = True
        if self.process:
            try:
                self.process.terminate()
            except Exception:
                pass

    def export(
        self,
        video_path,
        bg_path,
        output_path,
        target_coords,
        mode="fit",
        scale=1.0,
        offset_x=0,
        offset_y=0,
        trim_start=0.0,
        trim_end=0.0,
        speed=1.0,
        rotate=0,
        flip_h=False,
        flip_v=False,
        brightness=0.0,
        contrast=1.0,
        keep_audio=True,
        resolution_str="1080x1920",
        fps=30,
        quality="High",
        gpu_accel=False
    ):
        self.is_cancelled = False
        
        # 1. Verify FFmpeg binaries
        binaries = find_binaries()
        ffmpeg = binaries.get("ffmpeg")
        if not ffmpeg:
            raise FileNotFoundError("FFmpeg executable not found. Please install FFmpeg.")

        if self.status_callback:
            self.status_callback("Analyzing media...")
            
        # 2. Get Video & Background Metadata
        video_meta = get_video_metadata(video_path)
        video_w = video_meta["width"]
        video_h = video_meta["height"]
        orig_duration = video_meta["duration"]
        has_audio = video_meta["has_audio"]
        
        # Open background to get native resolution
        with Image.open(bg_path) as bg_img:
            bg_w, bg_h = bg_img.size

        # Swap video dimensions if rotated 90 or 270 degrees
        # (This matches video_loader.py dimension handling)
        if rotate in [90, 270]:
            effective_video_w = video_h
            effective_video_h = video_w
        else:
            effective_video_w = video_w
            effective_video_h = video_h

        # 3. Calculate Layout in background coordinate space
        layout = PositionManager.calculate_layout(
            effective_video_w, effective_video_h,
            bg_w, bg_h,
            target_coords["x"], target_coords["y"], 
            target_coords["width"], target_coords["height"],
            mode, scale, offset_x, offset_y,
            snap=False # No snapping during export
        )
        
        # Parse output resolution (e.g. "1080x1920")
        try:
            out_w, out_h = map(int, resolution_str.lower().split("x"))
        except Exception:
            out_w, out_h = 1080, 1920

        # Calculate output scaling ratio to fit background in output resolution (matching preview letterbox/pillarbox)
        scale_factor = min(out_w / bg_w, out_h / bg_h)
        scaled_bg_w = int(bg_w * scale_factor)
        scaled_bg_h = int(bg_h * scale_factor)
        
        pad_x = (out_w - scaled_bg_w) // 2
        pad_y = (out_h - scaled_bg_h) // 2
        
        vx_out = int(pad_x + layout["x"] * scale_factor)
        vy_out = int(pad_y + layout["y"] * scale_factor)
        vw_out = int(layout["width"] * scale_factor)
        vh_out = int(layout["height"] * scale_factor)
        
        crop_box = layout["crop_box"]

        # Calculate export durations
        # Trim times
        t_start = max(0.0, trim_start)
        t_end = min(orig_duration, trim_end) if trim_end > 0.0 else orig_duration
        clip_duration = max(0.1, t_end - t_start)
        
        # Final output duration after speed modification
        output_duration = clip_duration / speed

        # 4. Construct FFmpeg command
        cmd = [ffmpeg, "-y"]
        
        # Background Input (Looped)
        cmd.extend(["-loop", "1", "-i", bg_path])
        
        # Video Input (With trim options applied BEFORE input for fast seeking)
        cmd.extend(["-ss", f"{t_start:.4f}", "-t", f"{clip_duration:.4f}", "-i", video_path])
        
        # Build Filter Graph
        filter_complex = []
        
        # Scale background to fit and pad with black to export resolution
        filter_complex.append(f"[0:v]scale={scaled_bg_w}:{scaled_bg_h},pad={out_w}:{out_h}:{pad_x}:{pad_y}:color=black[bg_scaled]")
        
        # Construct Video Filter for Input 1
        v_filters = []
        
        # Rotation
        if rotate == 90:
            v_filters.append("transpose=1")
        elif rotate == 180:
            v_filters.append("transpose=2,transpose=2")
        elif rotate == 270:
            v_filters.append("transpose=2")
            
        # Flips
        if flip_h:
            v_filters.append("hflip")
        if flip_v:
            v_filters.append("vflip")
            
        # Brightness & Contrast
        # eq filter: brightness goes from -1.0 to 1.0 (default 0.0), contrast from -2.0 to 10.0 (default 1.0)
        eq_brightness = brightness / 100.0
        eq_contrast = contrast
        if eq_brightness != 0.0 or eq_contrast != 1.0:
            v_filters.append(f"eq=brightness={eq_brightness:.4f}:contrast={eq_contrast:.4f}")
            
        # Crop (if Fill mode is active)
        if mode == "fill" and crop_box:
            cx1, cy1, cx2, cy2 = crop_box
            cw = cx2 - cx1
            ch = cy2 - cy1
            v_filters.append(f"crop={cw}:{ch}:{cx1}:{cy1}")
            
        # Scale video overlay to final output size
        if vw_out > 0 and vh_out > 0:
            v_filters.append(f"scale={vw_out}:{vh_out}")
            
        # Speed modification for video
        if speed != 1.0:
            v_filters.append(f"setpts=PTS/{speed:.4f}")
            
        # Join video filters
        v_filter_str = ",".join(v_filters) if v_filters else "copy"
        filter_complex.append(f"[1:v]{v_filter_str}[vid_processed]")
        
        # Overlay processed video on background
        filter_complex.append(f"[bg_scaled][vid_processed]overlay=x={vx_out}:y={vy_out}:shortest=1[outv]")
        
        # Construct Audio Filter if applicable
        has_output_audio = keep_audio and has_audio
        if has_output_audio:
            a_filters = []
            if speed != 1.0:
                # Build atempo chain to handle values outside [0.5, 2.0]
                temp_speed = speed
                while temp_speed > 2.0:
                    a_filters.append("atempo=2.0")
                    temp_speed /= 2.0
                while temp_speed < 0.5:
                    a_filters.append("atempo=0.5")
                    temp_speed /= 0.5
                a_filters.append(f"atempo={temp_speed:.4f}")
                
            a_filter_str = ",".join(a_filters) if a_filters else None
            if a_filter_str:
                filter_complex.append(f"[1:a]{a_filter_str}[outa]")
                
        cmd.extend(["-filter_complex", "; ".join(filter_complex)])
        
        # Map video
        cmd.extend(["-map", "[outv]"])
        
        # Map audio
        if has_output_audio:
            if speed != 1.0:
                cmd.extend(["-map", "[outa]"])
            else:
                cmd.extend(["-map", "1:a"])
        else:
            cmd.append("-an") # disable audio
            
        # Encoding Settings
        cmd.extend(["-r", str(fps)])
        
        # Quality presets mapping
        if gpu_accel:
            # NVENC (Nvidia H264)
            cmd.extend(["-c:v", "h264_nvenc", "-pix_fmt", "yuv420p"])
            if quality == "Low":
                cmd.extend(["-cq", "30", "-preset", "fast"])
            elif quality == "Medium":
                cmd.extend(["-cq", "25", "-preset", "medium"])
            else: # High
                cmd.extend(["-cq", "19", "-preset", "slow"])
        else:
            # CPU (x264)
            cmd.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p"])
            if quality == "Low":
                cmd.extend(["-crf", "28", "-preset", "fast"])
            elif quality == "Medium":
                cmd.extend(["-crf", "23", "-preset", "medium"])
            else: # High
                cmd.extend(["-crf", "18", "-preset", "slow"])
                
        # Audio Encoder (standard AAC)
        if has_output_audio:
            cmd.extend(["-c:a", "aac", "-b:a", "192k"])
            
        cmd.append(output_path)
        
        if self.status_callback:
            self.status_callback("Starting FFmpeg render...")
            
        # Ensure target output directory exists
        Path(output_path).parent.mkdir(exist_ok=True)
        
        # Start subprocess
        startupinfo = None
        if sys.platform == "win32":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
        self.process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            startupinfo=startupinfo
        )
        
        # Monitor stderr in real-time
        self.read_progress(output_duration)
        
        # Wait for finish
        stdout, stderr = self.process.communicate()
        exit_code = self.process.returncode
        
        if self.is_cancelled:
            if self.status_callback:
                self.status_callback("Render cancelled.")
            return False
            
        if exit_code != 0:
            raise RuntimeError(f"FFmpeg failed with exit code {exit_code}.\nError details:\n{stderr}")
            
        if self.progress_callback:
            self.progress_callback(1.0)
        if self.status_callback:
            self.status_callback("Done!")
            
        return True

    def read_progress(self, output_duration):
        """
        Parses FFmpeg's stderr output to calculate render progress.
        """
        def parse_loop():
            # FFmpeg reports status lines ending with carriage returns (\r)
            # We must parse chunks of characters
            buffer = ""
            while True:
                if self.is_cancelled or not self.process:
                    break
                    
                char = self.process.stderr.read(1)
                if not char:
                    break
                    
                if char in ['\r', '\n']:
                    self.parse_line(buffer, output_duration)
                    buffer = ""
                else:
                    buffer += char
                    
        t = threading.Thread(target=parse_loop, daemon=True)
        t.start()

    def parse_line(self, line, total_duration):
        if "time=" in line:
            parts = line.split("time=")
            if len(parts) > 1:
                time_str = parts[1].split()[0]
                try:
                    # hh:mm:ss.xx
                    h, m, s = time_str.split(":")
                    seconds = float(s) + int(m) * 60 + int(h) * 3600
                    if total_duration > 0:
                        progress = min(1.0, seconds / total_duration)
                        if self.progress_callback:
                            self.progress_callback(progress)
                except Exception:
                    pass
