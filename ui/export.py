import os
import time
import threading
import customtkinter as ctk

class ExportProgressDialog(ctk.CTkToplevel):
    def __init__(self, master, export_params, is_batch=False, batch_videos=None, **kwargs):
        super().__init__(master, **kwargs)
        
        self.export_params = export_params
        self.is_batch = is_batch
        self.batch_videos = batch_videos or []
        
        self.title("Zyra Render Suite")
        self.geometry("560x420")
        self.resizable(False, False)
        self.configure(fg_color="#0F0F16")
        
        # Keep window on top (modal behavior)
        self.transient(master)
        self.grab_set()
        
        self.exporter = None
        self.batch_processor = None
        self.start_time = 0.0
        
        # Build UI Elements
        self._build_ui()
        
        # Start export in thread
        self.start_export_thread()

    def _build_ui(self):
        # Title Header
        self.title_label = ctk.CTkLabel(
            self, 
            text="EXporting content".upper(), 
            font=ctk.CTkFont(family="Inter", size=14, weight="bold"),
            text_color="#FF007F" # Hot Pink accent
        )
        self.title_label.pack(anchor="w", padx=25, pady=(25, 10))
        
        # Current file being processed
        self.file_label = ctk.CTkLabel(
            self, 
            text="Preparing render pipeline...", 
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            text_color="#FFFFFF"
        )
        self.file_label.pack(anchor="w", padx=25, pady=2)
        
        # Progress status text (e.g. "Progress: 12% | Speed: 1.2x")
        self.status_label = ctk.CTkLabel(
            self, 
            text="Status: Initializing", 
            font=ctk.CTkFont(family="Inter", size=12),
            text_color="#A0A0B0"
        )
        self.status_label.pack(anchor="w", padx=25, pady=2)
        
        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(
            self, 
            width=510,
            height=14,
            corner_radius=7,
            progress_color="#00F5FF", # Cyan progress
            fg_color="#252538"
        )
        self.progress_bar.set(0.0)
        self.progress_bar.pack(padx=25, pady=(15, 5))
        
        # Elapsed/Remaining Time
        self.time_label = ctk.CTkLabel(
            self, 
            text="Time Elapsed: 00:00 | Time Remaining: Calculating...", 
            font=ctk.CTkFont(family="Inter", size=11),
            text_color="#A0A0B0"
        )
        self.time_label.pack(anchor="w", padx=25, pady=2)
        
        # Queue Progress (only if batch mode)
        if self.is_batch:
            self.queue_label = ctk.CTkLabel(
                self, 
                text=f"Queue Progress: 0 of {len(self.batch_videos)} files completed", 
                font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
                text_color="#8A2BE2"
            )
            self.queue_label.pack(anchor="w", padx=25, pady=(15, 2))
            
            self.queue_bar = ctk.CTkProgressBar(
                self, 
                width=510,
                height=8,
                corner_radius=4,
                progress_color="#8A2BE2",
                fg_color="#252538"
            )
            self.queue_bar.set(0.0)
            self.queue_bar.pack(padx=25, pady=5)
            
        # Logging Console Box (highly professional)
        self.console = ctk.CTkTextbox(
            self,
            width=510,
            height=120 if not self.is_batch else 80,
            fg_color="#08080C",
            border_color="#252538",
            border_width=1,
            text_color="#8FDF8F", # Green monospace text
            font=ctk.CTkFont(family="Courier", size=11),
            corner_radius=8
        )
        self.console.pack(padx=25, pady=(15, 15))
        
        # Controls Frame (Cancel / Close)
        self.action_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.action_frame.pack(fill="x", padx=25, pady=(5, 10))
        
        self.cancel_button = ctk.CTkButton(
            self.action_frame, 
            text="CANCEL RENDER", 
            fg_color="#451515",
            hover_color="#7B1A1A",
            text_color="#FF8A8A",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            command=self.cancel_render
        )
        self.cancel_button.pack(side="right")
        
        self.close_button = ctk.CTkButton(
            self.action_frame, 
            text="CLOSE WINDOW", 
            fg_color="#252538",
            hover_color="#3A3A55",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            state="disabled",
            command=self.destroy
        )
        self.close_button.pack(side="right", padx=(0, 10))

    def log(self, text):
        self.console.insert("end", text + "\n")
        self.console.see("end")

    def start_export_thread(self):
        self.start_time = time.time()
        self.log("Initializing export process...")
        
        if self.is_batch:
            from core.batch import BatchProcessor
            self.batch_processor = BatchProcessor(
                video_paths=self.batch_videos,
                bg_path=self.export_params["bg_path"],
                output_dir=self.export_params["output_dir"],
                target_coords=self.export_params["target_coords"],
                mode=self.export_params["mode"],
                scale=self.export_params["scale"],
                offset_x=self.export_params["offset_x"],
                offset_y=self.export_params["offset_y"],
                trim_start=self.export_params["trim_start"],
                trim_end=self.export_params["trim_end"],
                speed=self.export_params["speed"],
                rotate=self.export_params["rotate"],
                flip_h=self.export_params["flip_h"],
                flip_v=self.export_params["flip_v"],
                keep_audio=self.export_params["keep_audio"],
                resolution_str=self.export_params["resolution_str"],
                fps=self.export_params["fps"],
                quality=self.export_params["quality"],
                gpu_accel=self.export_params["gpu_accel"],
                on_video_start=self._on_batch_video_start,
                on_video_progress=self._on_batch_video_progress,
                on_video_complete=self._on_batch_video_complete,
                on_batch_complete=self._on_batch_complete
            )
            self.batch_processor.start()
        else:
            from core.exporter import Exporter
            self.exporter = Exporter(
                progress_callback=self._on_single_progress,
                status_callback=self._on_single_status
            )
            
            # Run in daemon thread to avoid freezing UI
            t = threading.Thread(target=self._run_single_export, daemon=True)
            t.start()

    def _run_single_export(self):
        try:
            self.file_label.configure(text=f"Processing Video: {os.path.basename(self.export_params['video_path'])}")
            
            success = self.exporter.export(
                video_path=self.export_params["video_path"],
                bg_path=self.export_params["bg_path"],
                output_path=self.export_params["output_path"],
                target_coords=self.export_params["target_coords"],
                mode=self.export_params["mode"],
                scale=self.export_params["scale"],
                offset_x=self.export_params["offset_x"],
                offset_y=self.export_params["offset_y"],
                trim_start=self.export_params["trim_start"],
                trim_end=self.export_params["trim_end"],
                speed=self.export_params["speed"],
                rotate=self.export_params["rotate"],
                flip_h=self.export_params["flip_h"],
                flip_v=self.export_params["flip_v"],
                keep_audio=self.export_params["keep_audio"],
                resolution_str=self.export_params["resolution_str"],
                fps=self.export_params["fps"],
                quality=self.export_params["quality"],
                gpu_accel=self.export_params["gpu_accel"]
            )
            
            if success:
                self.progress_bar.set(1.0)
                self.status_label.configure(text="Render complete!", text_color="#00E676")
                self.log("SUCCESS: Export completed successfully.")
                self._finish(True)
            else:
                self.status_label.configure(text="Render failed.", text_color="#FF8A8A")
                self.log("FAILED: Export process was terminated.")
                self._finish(False)
        except Exception as e:
            self.status_label.configure(text="Error rendering video.", text_color="#FF8A8A")
            self.log(f"ERROR: {str(e)}")
            self._finish(False)

    def _on_single_progress(self, progress):
        self.progress_bar.set(progress)
        
        # Calculate time estimates
        elapsed = time.time() - self.start_time
        elapsed_str = self._format_duration(elapsed)
        
        if progress > 0.05:
            remaining = (elapsed / progress) - elapsed
            remaining_str = self._format_duration(remaining)
        else:
            remaining_str = "Calculating..."
            
        self.time_label.configure(
            text=f"Time Elapsed: {elapsed_str} | Time Remaining: {remaining_str}"
        )
        self.status_label.configure(text=f"Status: Rendering ({int(progress*100)}%)")
        self.log(f"Render progress: {int(progress * 100)}% ...")

    def _on_single_status(self, msg):
        self.status_label.configure(text=f"Status: {msg}")
        self.log(msg)

    # --- Batch Processor Events ---
    
    def _on_batch_video_start(self, index, path):
        self.log(f"[{index + 1}/{len(self.batch_videos)}] Starting rendering: {os.path.basename(path)}")
        self.file_label.configure(text=f"Processing Video ({index + 1} of {len(self.batch_videos)}): {os.path.basename(path)}")
        self.progress_bar.set(0.0)
        
        # Reset elapsed timer for this video specifically if desired, 
        # but let's keep global queue stats active.
        self.queue_label.configure(
            text=f"Queue Progress: {index} of {len(self.batch_videos)} files completed"
        )
        self.queue_bar.set(index / len(self.batch_videos))

    def _on_batch_video_progress(self, index, progress):
        self.progress_bar.set(progress)
        self.status_label.configure(text=f"Video Progress: {int(progress*100)}%")
        self.log(f"  └─ File [{index + 1}] Progress: {int(progress * 100)}%")
        
        # Global Queue estimations
        total_items = len(self.batch_videos)
        total_progress = (index + progress) / total_items
        self.queue_bar.set(total_progress)
        
        elapsed = time.time() - self.start_time
        elapsed_str = self._format_duration(elapsed)
        if total_progress > 0.05:
            remaining = (elapsed / total_progress) - elapsed
            remaining_str = self._format_duration(remaining)
        else:
            remaining_str = "Calculating..."
            
        self.time_label.configure(
            text=f"Total Elapsed: {elapsed_str} | Queue Est. Remaining: {remaining_str}"
        )

    def _on_batch_video_complete(self, index, success, error_msg):
        if success:
            self.log(f"[{index + 1}/{len(self.batch_videos)}] SUCCESS: Saved output.")
        else:
            self.log(f"[{index + 1}/{len(self.batch_videos)}] FAILED: {error_msg}")

    def _on_batch_complete(self):
        self.queue_bar.set(1.0)
        self.progress_bar.set(1.0)
        self.queue_label.configure(
            text=f"Queue Progress: {len(self.batch_videos)} of {len(self.batch_videos)} files completed", 
            text_color="#00E676"
        )
        self.file_label.configure(text="Batch export complete!")
        self.status_label.configure(text="All files rendered.")
        self.log("\n==============================")
        self.log("BATCH EXPORT WORKFLOW FINISHED")
        self.log("==============================")
        self._finish(True)

    def _finish(self, success):
        self.cancel_button.configure(state="disabled")
        self.close_button.configure(state="normal")
        
        # Flash progress bar color based on success
        if success:
            self.progress_bar.configure(progress_color="#00E676")
            if hasattr(self, 'queue_bar'):
                self.queue_bar.configure(progress_color="#00E676")
        else:
            self.progress_bar.configure(progress_color="#FF8A8A")
            if hasattr(self, 'queue_bar'):
                self.queue_bar.configure(progress_color="#FF8A8A")

    def cancel_render(self):
        self.log("\n[!] Cancelling render pipeline...")
        if self.is_batch and self.batch_processor:
            self.batch_processor.cancel()
        elif self.exporter:
            self.exporter.cancel()
            
        self.status_label.configure(text="Cancelled", text_color="#FF8A8A")
        self._finish(False)

    def _format_duration(self, seconds):
        mins, secs = divmod(int(seconds), 60)
        hrs, mins = divmod(mins, 60)
        if hrs > 0:
            return f"{hrs:02d}:{mins:02d}:{secs:02d}"
        return f"{mins:02d}:{secs:02d}"
