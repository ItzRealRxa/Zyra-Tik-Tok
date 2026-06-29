import os
import threading
from pathlib import Path
from core.exporter import Exporter

class BatchProcessor:
    def __init__(
        self,
        video_paths,
        bg_path,
        output_dir,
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
        keep_audio=True,
        resolution_str="1080x1920",
        fps=30,
        quality="High",
        gpu_accel=False,
        on_video_start=None,
        on_video_progress=None,
        on_video_complete=None,
        on_batch_complete=None
    ):
        self.video_paths = list(video_paths)
        self.bg_path = bg_path
        self.output_dir = output_dir
        self.target_coords = target_coords
        self.mode = mode
        self.scale = scale
        self.offset_x = offset_x
        self.offset_y = offset_y
        self.trim_start = trim_start
        self.trim_end = trim_end
        self.speed = speed
        self.rotate = rotate
        self.flip_h = flip_h
        self.flip_v = flip_v
        self.keep_audio = keep_audio
        self.resolution_str = resolution_str
        self.fps = fps
        self.quality = quality
        self.gpu_accel = gpu_accel
        
        # Callbacks
        self.on_video_start = on_video_start
        self.on_video_progress = on_video_progress
        self.on_video_complete = on_video_complete
        self.on_batch_complete = on_batch_complete
        
        self.current_exporter = None
        self.current_index = 0
        self.is_cancelled = False
        self.thread = None

    def start(self):
        """Starts batch processing on a background thread."""
        self.is_cancelled = False
        self.current_index = 0
        self.thread = threading.Thread(target=self._run_queue, daemon=True)
        self.thread.start()

    def cancel(self):
        """Cancels the active export and aborts the queue."""
        self.is_cancelled = True
        if self.current_exporter:
            self.current_exporter.cancel()

    def _run_queue(self):
        os.makedirs(self.output_dir, exist_ok=True)
        
        for idx, video_path in enumerate(self.video_paths):
            if self.is_cancelled:
                break
                
            self.current_index = idx
            if self.on_video_start:
                self.on_video_start(idx, video_path)
                
            # Create a unique output path
            video_name = Path(video_path).stem
            output_path = os.path.join(self.output_dir, f"{video_name}_zyra.mp4")
            
            # Deconflict filename if it already exists
            counter = 1
            while os.path.exists(output_path):
                output_path = os.path.join(self.output_dir, f"{video_name}_zyra_{counter}.mp4")
                counter += 1
                
            self.current_exporter = Exporter(
                progress_callback=lambda p: self._handle_progress(idx, p),
                status_callback=None
            )
            
            success = False
            error_msg = ""
            
            try:
                success = self.current_exporter.export(
                    video_path=video_path,
                    bg_path=self.bg_path,
                    output_path=output_path,
                    target_coords=self.target_coords,
                    mode=self.mode,
                    scale=self.scale,
                    offset_x=self.offset_x,
                    offset_y=self.offset_y,
                    trim_start=self.trim_start,
                    trim_end=self.trim_end,
                    speed=self.speed,
                    rotate=self.rotate,
                    flip_h=self.flip_h,
                    flip_v=self.flip_v,
                    keep_audio=self.keep_audio,
                    resolution_str=self.resolution_str,
                    fps=self.fps,
                    quality=self.quality,
                    gpu_accel=self.gpu_accel
                )
            except Exception as e:
                success = False
                error_msg = str(e)
                
            if self.on_video_complete:
                self.on_video_complete(idx, success, error_msg)
                
        if self.on_batch_complete:
            self.on_batch_complete()

    def _handle_progress(self, index, progress):
        if self.on_video_progress:
            self.on_video_progress(index, progress)
