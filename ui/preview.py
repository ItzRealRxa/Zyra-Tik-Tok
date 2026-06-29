import os
import math
import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk
from core.video_loader import VideoLoader
from core.compositor import Compositor
from core.position import PositionManager

class VideoPreview(ctk.CTkFrame):
    def __init__(self, master, on_layout_changed=None, **kwargs):
        super().__init__(master, fg_color="#14141D", corner_radius=14, border_width=1.5, border_color="#25253C", **kwargs)
        
        self.on_layout_changed = on_layout_changed
        
        # Video Loader and State
        self.video_loader = None
        self.bg_image = None
        self.bg_path = None
        self.target_coords = {"x": 0, "y": 0, "width": 1080, "height": 1920, "mode": "stretch"}
        
        # Transform parameters (bind to sliders)
        self.mode = "fit"
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.trim_start = 0.0
        self.trim_end = 0.0
        self.speed = 1.0
        self.rotate = 0
        self.flip_h = False
        self.flip_v = False
        
        # Audio Control
        self.keep_audio = True
        
        # Playback variables
        self.is_playing = False
        self.current_frame_float = 0.0
        self.total_frames = 0
        self.fps = 30.0
        self.playback_after_id = None
        
        # Drag/Resize Interaction State
        self.drag_mode = None # "move" or "resize"
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.drag_start_offset_x = 0
        self.drag_start_offset_y = 0
        self.drag_start_scale = 1.0
        self.drag_start_dist = 1.0
        
        # UI Layout
        self.rowconfigure(0, weight=1)
        self.rowconfigure(1, weight=0)
        
        # Canvas Container
        self.canvas_container = ctk.CTkFrame(self, fg_color="transparent")
        self.canvas_container.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # Canvas sizes (360x640 is perfect 9:16 vertical video ratio)
        self.canvas_w = 330
        self.canvas_h = 586
        
        self.canvas = tk.Canvas(
            self.canvas_container,
            width=self.canvas_w,
            height=self.canvas_h,
            bg="#08080C",
            bd=0,
            highlightthickness=0
        )
        self.canvas.pack(expand=True)
        
        # Canvas Events
        self.canvas.bind("<ButtonPress-1>", self._on_canvas_press)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)
        
        # Controls Frame (Timeline, Play/Pause)
        self.controls_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.controls_frame.grid(row=1, column=0, sticky="ew", padx=15, pady=(5, 15))
        
        self.controls_frame.columnconfigure(0, weight=0) # Play Button
        self.controls_frame.columnconfigure(1, weight=1) # Seek Slider
        self.controls_frame.columnconfigure(2, weight=0) # Time Label
        
        # Play/Pause Button
        self.play_button = ctk.CTkButton(
            self.controls_frame, 
            text="▶", 
            width=36,
            height=28,
            fg_color="#FF007F",
            hover_color="#FF409C",
            command=self.toggle_play
        )
        self.play_button.grid(row=0, column=0, padx=(0, 10))
        
        # Seek Slider
        self.seek_slider = ctk.CTkSlider(
            self.controls_frame, 
            from_=0, 
            to=100,
            button_color="#00F5FF",
            button_hover_color="#50FFFF",
            progress_color="#00F5FF",
            command=self._on_seek_slider
        )
        self.seek_slider.set(0)
        self.seek_slider.grid(row=0, column=1, sticky="ew")
        
        # Timecode Label
        self.time_label = ctk.CTkLabel(
            self.controls_frame, 
            text="00:00 / 00:00", 
            font=ctk.CTkFont(family="Courier", size=11, weight="bold"),
            text_color="#A0A0B0"
        )
        self.time_label.grid(row=0, column=2, padx=(10, 0))

    def load_video(self, video_path):
        """Loads a video into the preview system."""
        self.stop()
        if self.video_loader:
            self.video_loader.close()
            
        self.video_loader = VideoLoader(video_path)
        self.total_frames = self.video_loader.total_frames
        self.fps = self.video_loader.fps
        
        # Initialize timeline
        self.current_frame_float = 0.0
        self.seek_slider.configure(to=self.total_frames - 1)
        self.seek_slider.set(0)
        
        self.update_preview()

    def set_background(self, bg_path, target_coords):
        """Loads background and coordinates."""
        self.bg_path = bg_path
        self.target_coords = target_coords
        
        # Load image
        if bg_path and os.path.exists(bg_path):
            self.bg_image = Image.open(bg_path)
        else:
            self.bg_image = None
            
        self.update_preview()

    def set_parameters(
        self, mode=None, scale=None, offset_x=None, offset_y=None,
        trim_start=None, trim_end=None, speed=None, rotate=None,
        flip_h=None, flip_v=None
    ):
        """Updates parameters and redraws the preview."""
        if mode is not None: self.mode = mode
        if scale is not None: self.scale = scale
        if offset_x is not None: self.offset_x = offset_x
        if offset_y is not None: self.offset_y = offset_y
        if trim_start is not None: self.trim_start = trim_start
        if trim_end is not None: self.trim_end = trim_end
        if speed is not None: self.speed = speed
        if rotate is not None: self.rotate = rotate
        if flip_h is not None: self.flip_h = flip_h
        if flip_v is not None: self.flip_v = flip_v
        
        self.update_preview()

    def update_preview(self):
        """
        Renders the current frame and overlays on the background template,
        scaling it to fit the Canvas UI size.
        """
        # 1. Base Image background
        if self.bg_image:
            bg_w, bg_h = self.bg_image.size
        else:
            bg_w, bg_h = 1080, 1920
            
        # Calculate Canvas fit scaling ratio
        self.scale_ratio = min(self.canvas_w / bg_w, self.canvas_h / bg_h)
        disp_w = int(bg_w * self.scale_ratio)
        disp_h = int(bg_h * self.scale_ratio)
        
        # If no background image, generate a solid black template canvas
        if self.bg_image:
            bg_base = self.bg_image
        else:
            bg_base = Image.new("RGB", (1080, 1920), "#0A0A0C")
            
        # 2. Get active Video Frame
        vid_frame = None
        if self.video_loader:
            frame_idx = int(self.current_frame_float)
            vid_frame = self.video_loader.get_frame(
                frame_idx,
                rotate=self.rotate,
                flip_h=self.flip_h,
                flip_v=self.flip_v,
                brightness=self.offset_y if hasattr(self, 'brightness') else 0.0, # Will set from app
                contrast=self.scale if hasattr(self, 'contrast') else 1.0
            )
            # Fetch custom values for brightness/contrast if bound (passed from main UI)
            # Default to direct loader params if not updated
            
        # Use our Compositor to render the frame + template guides
        # Let's pass the brightness & contrast from local state if set, else standard
        brightness_val = getattr(self, 'brightness_val', 0.0)
        contrast_val = getattr(self, 'contrast_val', 1.0)
        
        # Retrieve video frame with transformations
        if self.video_loader:
            vid_frame = self.video_loader.get_frame(
                int(self.current_frame_float),
                rotate=self.rotate,
                flip_h=self.flip_h,
                flip_v=self.flip_v,
                brightness=brightness_val,
                contrast=contrast_val
            )
            
        composite_image = Compositor.compose(
            bg_base,
            vid_frame,
            self.target_coords,
            mode=self.mode,
            scale=self.scale,
            offset_x=self.offset_x,
            offset_y=self.offset_y,
            snap=self.drag_mode == "move", # snap only when dragging
            draw_guides=True,
            selected=True
        )
        
        # Save composite image coordinates for mouse interaction
        # We need the calculated layout positions in template coordinates
        if vid_frame:
            # Handle orientation swapping
            if self.rotate in [90, 270]:
                ev_w, ev_h = vid_frame.size[1], vid_frame.size[0]
            else:
                ev_w, ev_h = vid_frame.size
                
            self.layout_coords = PositionManager.calculate_layout(
                ev_w, ev_h, bg_w, bg_h,
                self.target_coords["x"], self.target_coords["y"],
                self.target_coords["width"], self.target_coords["height"],
                self.mode, self.scale, self.offset_x, self.offset_y,
                snap=self.drag_mode == "move"
            )
        else:
            self.layout_coords = None
            
        # Resize composited image to screen size
        resized_composite = composite_image.resize((disp_w, disp_h), Image.Resampling.NEAREST)
        
        # Display on Tkinter Canvas
        self.photo_img = ImageTk.PhotoImage(resized_composite)
        self.canvas.delete("all")
        
        # Center image in Canvas
        cx = self.canvas_w // 2
        cy = self.canvas_h // 2
        self.canvas.create_image(cx, cy, image=self.photo_img)
        
        # Update seekbar and timecode label
        self._update_time_label()

    def _update_time_label(self):
        if self.video_loader:
            total_sec = self.video_loader.duration
            curr_sec = int(self.current_frame_float) / self.fps if self.fps else 0
            
            total_min, total_s = divmod(int(total_sec), 60)
            curr_min, curr_s = divmod(int(curr_sec), 60)
            
            self.time_label.configure(
                text=f"{curr_min:02d}:{curr_s:02d} / {total_min:02d}:{total_s:02d}"
            )
            
            # Update seek slider block callback loop
            self.seek_slider.block_callback = True
            self.seek_slider.set(self.current_frame_float)
            self.seek_slider.block_callback = False
        else:
            self.time_label.configure(text="00:00 / 00:00")
            self.seek_slider.set(0)

    # --- Mouse Event Handlers for Canvas Interaction ---
    
    def _on_canvas_press(self, event):
        if not self.layout_coords or not self.video_loader:
            return
            
        # 1. Translate screen mouse coordinates to background coordinate space
        # Calculate canvas margin offsets
        bg_w, bg_h = (self.bg_image.size) if self.bg_image else (1080, 1920)
        disp_w = int(bg_w * self.scale_ratio)
        disp_h = int(bg_h * self.scale_ratio)
        
        mx_offset = (self.canvas_w - disp_w) // 2
        my_offset = (self.canvas_h - disp_h) // 2
        
        # Mouse in display coordinates
        mx_disp = event.x - mx_offset
        my_disp = event.y - my_offset
        
        # Mouse in template space
        mx = mx_disp / self.scale_ratio
        my = my_disp / self.scale_ratio
        
        # Final layout in template space
        vx, vy, vw, vh = (
            self.layout_coords["x"], 
            self.layout_coords["y"], 
            self.layout_coords["width"], 
            self.layout_coords["height"]
        )
        
        # 2. Check if clicked near any of the 8 resize handles
        handle_tol = 12 / self.scale_ratio # tolerance in template space
        handles = [
            (vx, vy), (vx + vw // 2, vy), (vx + vw, vy),
            (vx, vy + vh // 2), (vx + vw, vy + vh // 2),
            (vx, vy + vh), (vx + vw // 2, vy + vh), (vx + vw, vy + vh)
        ]
        
        clicked_handle = False
        for hx, hy in handles:
            if math.hypot(mx - hx, my - hy) < handle_tol:
                clicked_handle = True
                break
                
        if clicked_handle:
            # Start Resize Mode
            self.drag_mode = "resize"
            self.drag_start_x = mx
            self.drag_start_y = my
            self.drag_start_scale = self.scale
            
            # Calculate distance from cursor to layer center
            cx = vx + vw / 2
            cy = vy + vh / 2
            self.drag_start_dist = math.hypot(mx - cx, my - cy)
            if self.drag_start_dist < 5:
                self.drag_start_dist = 5
        elif vx <= mx <= vx + vw and vy <= my <= vy + vh:
            # Start Move Mode
            self.drag_mode = "move"
            self.drag_start_x = mx
            self.drag_start_y = my
            self.drag_start_offset_x = self.offset_x
            self.drag_start_offset_y = self.offset_y
            
    def _on_canvas_drag(self, event):
        if not self.drag_mode or not self.layout_coords or not self.video_loader:
            return
            
        bg_w, bg_h = (self.bg_image.size) if self.bg_image else (1080, 1920)
        disp_w = int(bg_w * self.scale_ratio)
        disp_h = int(bg_h * self.scale_ratio)
        
        mx_offset = (self.canvas_w - disp_w) // 2
        my_offset = (self.canvas_h - disp_h) // 2
        
        mx = (event.x - mx_offset) / self.scale_ratio
        my = (event.y - my_offset) / self.scale_ratio
        
        if self.drag_mode == "move":
            # Drag to reposition
            dx = mx - self.drag_start_x
            dy = my - self.drag_start_y
            
            self.offset_x = int(self.drag_start_offset_x + dx)
            self.offset_y = int(self.drag_start_offset_y + dy)
            
            # Snap calculations:
            # Run PositionManager.calculate_layout to see if it snaps,
            # and adjust offsets accordingly to snap on cursor
            temp_layout = PositionManager.calculate_layout(
                self.layout_coords["width"], self.layout_coords["height"],
                bg_w, bg_h,
                self.target_coords["x"], self.target_coords["y"],
                self.target_coords["width"], self.target_coords["height"],
                self.mode, self.scale, self.offset_x, self.offset_y,
                snap=True
            )
            
            # Adjust offsets to snapped coordinates if snapped
            if temp_layout["snap_x_active"] or temp_layout["snap_y_active"]:
                # Back-calculate snapped offsets
                tx_coords = self.target_coords
                if self.mode == "fill":
                    self.offset_x = temp_layout["x"] - tx_coords["x"]
                    self.offset_y = temp_layout["y"] - tx_coords["y"]
                else:
                    cx = tx_coords["x"] + (tx_coords["width"] - temp_layout["width"]) // 2
                    cy = tx_coords["y"] + (tx_coords["height"] - temp_layout["height"]) // 2
                    self.offset_x = temp_layout["x"] - cx
                    self.offset_y = temp_layout["y"] - cy

            self.update_preview()
            
            # Fire callback to sync dashboard entry boxes
            if self.on_layout_changed:
                self.on_layout_changed(self.scale, self.offset_x, self.offset_y)
                
        elif self.drag_mode == "resize":
            # Scale video layer based on distance from center
            vx, vy, vw, vh = (
                self.layout_coords["x"], 
                self.layout_coords["y"], 
                self.layout_coords["width"], 
                self.layout_coords["height"]
            )
            cx = vx + vw / 2
            cy = vy + vh / 2
            
            curr_dist = math.hypot(mx - cx, my - cy)
            
            # New scale
            self.scale = max(0.1, min(5.0, self.drag_start_scale * (curr_dist / self.drag_start_dist)))
            self.update_preview()
            
            if self.on_layout_changed:
                self.on_layout_changed(self.scale, self.offset_x, self.offset_y)

    def _on_canvas_release(self, event):
        self.drag_mode = None
        self.update_preview() # Redraw one last time without drag guides

    # --- Timeline Seek slider callback ---
    
    def _on_seek_slider(self, val):
        if getattr(self.seek_slider, 'block_callback', False):
            return
        if self.video_loader:
            self.current_frame_float = float(val)
            if self.is_playing:
                import time
                self.play_start_time = time.time()
                self.play_start_frame = self.current_frame_float
                self._play_audio_from(self.current_frame_float / self.fps if self.fps else 0.0)
            self.update_preview()

    # --- Playback System ---
    
    def toggle_play(self):
        if self.is_playing:
            self.pause()
        else:
            self.play()

    def play(self):
        if not self.video_loader:
            return
        self.is_playing = True
        self.play_button.configure(text="❚❚")
        
        import time
        self.play_start_time = time.time()
        self.play_start_frame = self.current_frame_float
        
        # Start playing audio
        start_sec = self.current_frame_float / self.fps if self.fps else 0.0
        self._play_audio_from(start_sec)
        
        self._playback_loop()

    def pause(self):
        self.is_playing = False
        self.play_button.configure(text="▶")
        if self.playback_after_id:
            self.after_cancel(self.playback_after_id)
            self.playback_after_id = None
        try:
            import winsound
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass

    def stop(self):
        self.pause()
        self.current_frame_float = 0.0
        self.update_preview()

    def _play_audio_from(self, start_sec):
        if not self.video_loader or not self.keep_audio:
            return
        try:
            import subprocess
            import winsound
            winsound.PlaySound(None, winsound.SND_PURGE)
            
            from core.ffmpeg_utils import find_binaries
            bins = find_binaries()
            ffmpeg_path = bins.get("ffmpeg")
            if not ffmpeg_path or not os.path.exists(ffmpeg_path):
                return
                
            video_path = self.video_loader.video_path
            
            # Make sure assets folder exists
            assets_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")
            os.makedirs(assets_dir, exist_ok=True)
            wav_path = os.path.join(assets_dir, "temp_preview.wav")
            
            # Build audio speed filters if playback speed is modified
            filters = []
            if self.speed != 1.0:
                s = self.speed
                if s < 0.5:
                    filters.append("atempo=0.5")
                elif s > 2.0:
                    while s > 2.0:
                        filters.append("atempo=2.0")
                        s /= 2.0
                    filters.append(f"atempo={s}")
                else:
                    filters.append(f"atempo={s}")
            
            cmd = [
                ffmpeg_path,
                "-y",
                "-ss", f"{start_sec:.3f}",
                "-i", video_path,
                "-vn"
            ]
            if filters:
                cmd.extend(["-filter:a", ",".join(filters)])
                
            cmd.extend([
                "-acodec", "pcm_s16le",
                "-ar", "44100",
                "-ac", "2",
                wav_path
            ])
            
            # Run without showing console window
            startupinfo = None
            if os.name == 'nt':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                
            subprocess.run(cmd, startupinfo=startupinfo, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            if os.path.exists(wav_path):
                winsound.PlaySound(wav_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception as e:
            print(f"Error playing preview audio: {e}")

    def _playback_loop(self):
        if not self.is_playing or not self.video_loader:
            return
            
        import time
        elapsed = time.time() - self.play_start_time
        
        # Advance frame dynamically based on time elapsed
        self.current_frame_float = self.play_start_frame + (elapsed * self.fps * self.speed)
        
        # Check boundary
        # If we reach trim limits, loop back
        t_end_frame = (self.trim_end * self.fps) if (self.trim_end > 0) else self.total_frames
        t_start_frame = (self.trim_start * self.fps)
        
        if self.current_frame_float >= t_end_frame:
            self.current_frame_float = t_start_frame
            self.play_start_time = time.time()
            self.play_start_frame = t_start_frame
            self._play_audio_from(t_start_frame / self.fps if self.fps else 0.0)
        elif self.current_frame_float < t_start_frame:
            self.current_frame_float = t_start_frame
            self.play_start_time = time.time()
            self.play_start_frame = t_start_frame
            self._play_audio_from(t_start_frame / self.fps if self.fps else 0.0)
            
        self.update_preview()
        
        # Trigger next tick (using 15ms for high resolution timer updates)
        self.playback_after_id = self.after(15, self._playback_loop)
