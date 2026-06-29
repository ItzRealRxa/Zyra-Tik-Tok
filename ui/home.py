import os
import shutil
import json
import customtkinter as ctk
from tkinter import filedialog, messagebox
from pathlib import Path

from ui.widgets import CardFrame, LabeledSlider, FileSelector
from ui.preview import VideoPreview
from ui.settings import SettingsDialog
from ui.export import ExportProgressDialog
from core.background_loader import BackgroundLoader
from core.ffmpeg_utils import find_binaries, get_root_dir, get_video_metadata

class ZyraEditorApp(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="#08080C", **kwargs)
        
        self.master = master
        self.root_dir = get_root_dir()
        
        # Loaders
        self.bg_loader = BackgroundLoader()
        self.bg_list = []
        self.active_bg = None
        self.imported_videos = [] # Hold paths of imported files
        
        # Grid Configuration
        self.columnconfigure(0, weight=0) # Sidebar
        self.columnconfigure(1, weight=1) # Preview Canvas
        self.rowconfigure(0, weight=1)
        
        # Build UI Sections
        self._build_sidebar()
        self._build_preview_area()
        
        # Initialize background items list
        self.refresh_backgrounds()
        
        # Apply initial settings from settings.json
        self.load_app_settings()

    def load_app_settings(self):
        settings_path = self.root_dir / "config" / "settings.json"
        if settings_path.exists():
            try:
                with open(settings_path, 'r') as f:
                    data = json.load(f)
                    self.output_selector.set_path(data.get("export_dir", "./output"))
                    self.gpu_accel = data.get("gpu_acceleration", False)
            except Exception:
                self.output_selector.set_path("./output")
                self.gpu_accel = False
        else:
            self.output_selector.set_path("./output")
            self.gpu_accel = False

    def _build_sidebar(self):
        # Left Sidebar Scrollable Frame (prevents truncation on small viewports)
        self.sidebar = ctk.CTkScrollableFrame(
            self, 
            width=320, 
            fg_color="#0F0F16", 
            border_color="#252538", 
            border_width=1,
            corner_radius=0
        )
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.sidebar.columnconfigure(0, weight=1)
        
        # Load logo image
        self.logo_image = None
        logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "logo.png")
        if os.path.exists(logo_path):
            try:
                from PIL import Image
                pil_logo = Image.open(logo_path).resize((32, 32), Image.Resampling.LANCZOS)
                self.logo_image = ctk.CTkImage(light_image=pil_logo, dark_image=pil_logo, size=(32, 32))
            except Exception as e:
                print(f"Error loading logo image: {e}")
                
        # App Branding Header
        header_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        header_frame.pack(fill="x", padx=10, pady=(15, 10))
        
        if self.logo_image:
            logo_label_img = ctk.CTkLabel(header_frame, image=self.logo_image, text="")
            logo_label_img.pack(side="left", padx=(5, 8))
            
        logo_label = ctk.CTkLabel(
            header_frame, 
            text="ZYRA TIK TOK", 
            font=ctk.CTkFont(family="Inter", size=18, weight="bold"),
            text_color="#FF007F"  # Hot pink logo highlight
        )
        logo_label.pack(side="left", anchor="w")
        
        subtitle_label = ctk.CTkLabel(
            self.sidebar, 
            text="TikTok & Meme Overlay Studio", 
            font=ctk.CTkFont(family="Inter", size=11, slant="italic"),
            text_color="#A0A0B0"
        )
        subtitle_label.pack(anchor="w", padx=10, pady=(0, 15))
        
        # CARD 1: Background Template Selector
        bg_card = CardFrame(self.sidebar, title="Background Template")
        bg_card.pack(fill="x", padx=5, pady=5)
        
        self.bg_combo = ctk.CTkComboBox(
            bg_card, 
            values=["Select Template"], 
            fg_color="#08080C",
            border_color="#25253C",
            button_color="#FF007F",
            button_hover_color="#FF409C",
            command=self.on_bg_selected
        )
        self.bg_combo.pack(fill="x", padx=15, pady=5)
        
        browse_bg_btn = ctk.CTkButton(
            bg_card, 
            text="BROWSE CUSTOM BACKGROUND", 
            fg_color="#25253C", 
            hover_color="#FF007F",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            command=self.import_custom_background
        )
        browse_bg_btn.pack(fill="x", padx=15, pady=(5, 12))
        
        # CARD 2: Video Operations
        vid_card = CardFrame(self.sidebar, title="Video Import")
        vid_card.pack(fill="x", padx=5, pady=5)
        
        self.import_vid_btn = ctk.CTkButton(
            vid_card, 
            text="IMPORT VIDEO FILES", 
            fg_color="#8A2BE2", 
            hover_color="#A040FF",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            height=34,
            command=self.import_videos_flow
        )
        self.import_vid_btn.pack(fill="x", padx=15, pady=(8, 4))
        
        # URL Downloader Input Section
        url_lbl = ctk.CTkLabel(
            vid_card, 
            text="Or Paste Video URL:", 
            font=ctk.CTkFont(family="Inter", size=10),
            text_color="#A0A0B0"
        )
        url_lbl.pack(anchor="w", padx=15, pady=(2, 0))
        
        url_frame = ctk.CTkFrame(vid_card, fg_color="transparent")
        url_frame.pack(fill="x", padx=15, pady=(0, 6))
        url_frame.columnconfigure(0, weight=1)
        url_frame.columnconfigure(1, weight=0)
        
        self.url_entry = ctk.CTkEntry(
            url_frame, 
            placeholder_text="TikTok, FB, Youtube...", 
            height=28,
            fg_color="#0F0F16", 
            border_color="#252538"
        )
        self.url_entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        
        self.download_btn = ctk.CTkButton(
            url_frame, 
            text="DL", 
            width=36,
            height=28,
            fg_color="#00F5FF", 
            hover_color="#50FFFF",
            text_color="#002D33",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            command=self.download_video_flow
        )
        self.download_btn.grid(row=0, column=1, sticky="e")
        
        # Loaded Video Info Label
        self.vid_info_label = ctk.CTkLabel(
            vid_card, 
            text="No Video Loaded (Supports MP4, MOV, AVI)", 
            font=ctk.CTkFont(family="Inter", size=11),
            text_color="#A0A0B0",
            wraplength=260,
            justify="left"
        )
        self.vid_info_label.pack(anchor="w", padx=15, pady=(0, 10))
        
        # CARD 3: Video Adjustments
        adj_card = CardFrame(self.sidebar, title="Video Processing & Controls")
        adj_card.pack(fill="x", padx=5, pady=5)
        
        # Layout Mode OptionMenu
        mode_label = ctk.CTkLabel(
            adj_card, 
            text="Fitting Mode:", 
            font=ctk.CTkFont(family="Inter", size=12),
            text_color="#A0A0B0"
        )
        mode_label.pack(anchor="w", padx=15, pady=(5, 2))
        
        self.mode_menu = ctk.CTkSegmentedButton(
            adj_card, 
            values=["Fit", "Fill", "Stretch"],
            selected_color="#FF007F",
            selected_hover_color="#FF55A0",
            unselected_color="#0F0F16",
            unselected_hover_color="#181824",
            command=self.on_mode_changed
        )
        self.mode_menu.set("Fit")
        self.mode_menu.pack(fill="x", padx=15, pady=(2, 10))
        
        # Audio Keep/Mute Checkbox
        self.audio_switch = ctk.CTkSwitch(
            adj_card, 
            text="Keep Original Audio",
            progress_color="#8A2BE2",
            button_color="#00F5FF",
            button_hover_color="#50FFFF",
            command=self.on_audio_changed
        )
        self.audio_switch.select()
        self.audio_switch.pack(anchor="w", padx=15, pady=(5, 10))
        
        # Brightness & Contrast Sliders
        self.brightness_slider = LabeledSlider(
            adj_card, "Brightness Offset", -100, 100, default_value=0.0, number_format="{:+.0f}",
            command=self.on_brightness_changed
        )
        self.brightness_slider.pack(fill="x", padx=13)
        
        self.contrast_slider = LabeledSlider(
            adj_card, "Contrast Scale", 0.5, 2.0, default_value=1.0, number_format="{:.2f}x",
            command=self.on_contrast_changed
        )
        self.contrast_slider.pack(fill="x", padx=13)
        
        # Trim Sliders (Starts as disabled/empty, set once video loads)
        self.trim_start_slider = LabeledSlider(
            adj_card, "Trim Start", 0.0, 10.0, default_value=0.0, number_format="{:.2f}s",
            command=self.on_trim_changed
        )
        self.trim_start_slider.pack(fill="x", padx=13)
        
        self.trim_end_slider = LabeledSlider(
            adj_card, "Trim End", 0.0, 10.0, default_value=0.0, number_format="{:.2f}s",
            command=self.on_trim_changed
        )
        self.trim_end_slider.pack(fill="x", padx=13)
        
        # Speed Slider
        self.speed_slider = LabeledSlider(
            adj_card, "Playback Speed", 0.25, 4.0, default_value=1.0, number_format="{:.2f}x",
            command=self.on_speed_changed
        )
        self.speed_slider.pack(fill="x", padx=13)
        
        # Orientation & Flips Row
        orient_frame = ctk.CTkFrame(adj_card, fg_color="transparent")
        orient_frame.pack(fill="x", padx=15, pady=(5, 12))
        
        # Rotation
        self.rot_label = ctk.CTkLabel(
            orient_frame, 
            text="Rotate:", 
            font=ctk.CTkFont(family="Inter", size=11),
            text_color="#A0A0B0"
        )
        self.rot_label.grid(row=0, column=0, sticky="w", pady=2)
        
        self.rot_menu = ctk.CTkOptionMenu(
            orient_frame, 
            values=["0°", "90°", "180°", "270°"], 
            width=80,
            height=24,
            fg_color="#25253C",
            button_color="#FF007F",
            button_hover_color="#FF409C",
            dropdown_fg_color="#08080C",
            command=self.on_rotation_changed
        )
        self.rot_menu.grid(row=0, column=1, sticky="w", padx=10, pady=2)
        
        # Flips
        self.flip_h_switch = ctk.CTkCheckBox(
            orient_frame, text="Flip Horizontal", font=ctk.CTkFont(family="Inter", size=11),
            border_color="#25253C", hover_color="#00F5FF", fg_color="#00F5FF",
            command=self.on_flip_changed
        )
        self.flip_h_switch.grid(row=1, column=0, columnspan=2, sticky="w", pady=4)
        
        self.flip_v_switch = ctk.CTkCheckBox(
            orient_frame, text="Flip Vertical", font=ctk.CTkFont(family="Inter", size=11),
            border_color="#25253C", hover_color="#00F5FF", fg_color="#00F5FF",
            command=self.on_flip_changed
        )
        self.flip_v_switch.grid(row=2, column=0, columnspan=2, sticky="w", pady=4)
        
        # CARD 4: Layout Coordinate Overrides
        coords_card = CardFrame(self.sidebar, title="Layer Coordinates & Transform")
        coords_card.pack(fill="x", padx=5, pady=5)
        
        self.x_slider = LabeledSlider(
            coords_card, "Manual X Offset", -1000, 1000, default_value=0.0, number_format="{:+.0f}",
            command=self.on_coordinate_changed
        )
        self.x_slider.pack(fill="x", padx=13)
        
        self.y_slider = LabeledSlider(
            coords_card, "Manual Y Offset", -1000, 1000, default_value=0.0, number_format="{:+.0f}",
            command=self.on_coordinate_changed
        )
        self.y_slider.pack(fill="x", padx=13)
        
        self.scale_slider = LabeledSlider(
            coords_card, "Layer Scale Factor", 0.1, 3.0, default_value=1.0, number_format="{:.2f}x",
            command=self.on_coordinate_changed
        )
        self.scale_slider.pack(fill="x", padx=13)
        
        save_coords_btn = ctk.CTkButton(
            coords_card, 
            text="SAVE CURRENT COORDS AS TEMPLATE", 
            fg_color="#25253C", 
            hover_color="#FF007F",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            command=self.save_custom_coords_to_registry
        )
        save_coords_btn.pack(fill="x", padx=15, pady=(5, 12))

        # CARD 5: Export Configurations
        export_card = CardFrame(self.sidebar, title="Export Settings")
        export_card.pack(fill="x", padx=5, pady=5)
        
        # Resolution Menu
        res_label = ctk.CTkLabel(
            export_card, 
            text="Output Profile Resolution:", 
            font=ctk.CTkFont(family="Inter", size=12),
            text_color="#A0A0B0"
        )
        res_label.pack(anchor="w", padx=15, pady=(5, 2))
        
        self.res_menu = ctk.CTkComboBox(
            export_card, 
            values=["720x1280 (HD)", "1080x1920 (TikTok Default)", "1440x2560 (2K)", "2160x3840 (4K)"],
            fg_color="#08080C", border_color="#25253C", button_color="#FF007F", button_hover_color="#FF409C"
        )
        self.res_menu.set("1080x1920 (TikTok Default)")
        self.res_menu.pack(fill="x", padx=15, pady=(2, 10))
        
        # FPS and Quality
        fps_q_frame = ctk.CTkFrame(export_card, fg_color="transparent")
        fps_q_frame.pack(fill="x", padx=15, pady=2)
        fps_q_frame.columnconfigure(0, weight=1)
        fps_q_frame.columnconfigure(1, weight=1)
        
        fps_lbl = ctk.CTkLabel(
            fps_q_frame, text="FPS Preset:", font=ctk.CTkFont(family="Inter", size=11), text_color="#A0A0C0"
        )
        fps_lbl.grid(row=0, column=0, sticky="w")
        
        self.fps_menu = ctk.CTkOptionMenu(
            fps_q_frame, values=["30", "60"], width=80, height=24,
            fg_color="#25253C", button_color="#FF007F", dropdown_fg_color="#08080C"
        )
        self.fps_menu.set("30")
        self.fps_menu.grid(row=1, column=0, sticky="w", pady=2)
        
        q_lbl = ctk.CTkLabel(
            fps_q_frame, text="Quality Preset:", font=ctk.CTkFont(family="Inter", size=11), text_color="#A0A0C0"
        )
        q_lbl.grid(row=0, column=1, sticky="w")
        
        self.q_menu = ctk.CTkOptionMenu(
            fps_q_frame, values=["Low", "Medium", "High"], width=80, height=24,
            fg_color="#25253C", button_color="#FF007F", dropdown_fg_color="#08080C"
        )
        self.q_menu.set("High")
        self.q_menu.grid(row=1, column=1, sticky="w", pady=2)
        
        # Output Directory FileSelector
        self.output_selector = FileSelector(
            export_card, "Output Destination Folder:", self.browse_output_dir, placeholder="./output"
        )
        self.output_selector.pack(fill="x", padx=15, pady=(10, 15))
        
        # Action Buttons Area
        self.generate_btn = ctk.CTkButton(
            self.sidebar, 
            text="⚡ GENERATE VIDEO", 
            fg_color="#FF007F", # TikTok Pink Accent
            hover_color="#FF409C",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=13, weight="bold"),
            height=42,
            command=self.on_generate_clicked
        )
        self.generate_btn.pack(fill="x", padx=5, pady=(15, 5))
        
        self.settings_btn = ctk.CTkButton(
            self.sidebar, 
            text="⚙ SYSTEM DIAGNOSTICS & SETTINGS", 
            fg_color="#25253C", 
            hover_color="#00F5FF",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            height=30,
            command=self.open_settings_dialog
        )
        self.settings_btn.pack(fill="x", padx=5, pady=(5, 20))

    def _build_preview_area(self):
        # Right Preview Area Container
        self.preview_area = ctk.CTkFrame(self, fg_color="transparent")
        self.preview_area.grid(row=0, column=1, sticky="nsew", padx=15, pady=15)
        
        self.preview_area.rowconfigure(0, weight=1) # Interactive Canvas
        self.preview_area.rowconfigure(1, weight=0) # Snapping & Guides Options Row
        self.preview_area.rowconfigure(2, weight=0) # Batch Files list (shown only when in batch mode)
        self.preview_area.columnconfigure(0, weight=1)
        
        # Preview Widget
        self.preview_widget = VideoPreview(
            self.preview_area, 
            on_layout_changed=self.sync_sliders_from_drag
        )
        self.preview_widget.grid(row=0, column=0, sticky="nsew")
        
        # Alignment guides row
        options_row = ctk.CTkFrame(self.preview_area, fg_color="transparent")
        options_row.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        
        self.snap_switch = ctk.CTkCheckBox(
            options_row, 
            text="Enable Center Snapping Guides (Red Lines)", 
            font=ctk.CTkFont(family="Inter", size=11),
            border_color="#252538",
            hover_color="#00F5FF",
            fg_color="#00F5FF",
            text_color_disabled="#888",
            command=self.on_snap_changed
        )
        self.snap_switch.select()
        self.snap_switch.pack(side="left", padx=5)
        
        # Batch Mode list frame
        self.batch_list_frame = ctk.CTkFrame(
            self.preview_area, 
            fg_color="#14141E", 
            border_color="#252538", 
            border_width=1,
            corner_radius=10
        )
        self.batch_list_frame.grid(row=2, column=0, sticky="ew", pady=(15, 0))
        self.batch_list_frame.grid_remove() # Hide initially
        
        self.batch_title = ctk.CTkLabel(
            self.batch_list_frame, 
            text="BATCH PROCESSING QUEUE:", 
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            text_color="#00F5FF"
        )
        self.batch_title.pack(anchor="w", padx=15, pady=(10, 5))
        
        self.batch_textbox = ctk.CTkTextbox(
            self.batch_list_frame,
            height=80,
            fg_color="#0F0F16",
            border_color="#252538",
            border_width=1,
            font=ctk.CTkFont(family="Inter", size=11),
            text_color="#FFFFFF",
            corner_radius=8
        )
        self.batch_textbox.pack(fill="x", padx=15, pady=(0, 10))
        
        # Clear queue button
        self.clear_queue_btn = ctk.CTkButton(
            self.batch_list_frame,
            text="CLEAR BATCH QUEUE",
            fg_color="#451515",
            hover_color="#7B1A1A",
            text_color="#FF8A8A",
            font=ctk.CTkFont(family="Inter", size=10, weight="bold"),
            height=20,
            width=120,
            command=self.clear_batch_queue
        )
        self.clear_queue_btn.pack(side="right", padx=15, pady=(0, 10))

    # --- Loading backgrounds ---
    
    def refresh_backgrounds(self):
        # Scan background images folder
        self.bg_list = self.bg_loader.scan_backgrounds()
        
        # Populate combobox values
        bg_names = [bg["name"] for bg in self.bg_list]
        if bg_names:
            self.bg_combo.configure(values=bg_names)
            # Default select first background
            self.bg_combo.set(bg_names[0])
            self.on_bg_selected(bg_names[0])
        else:
            self.bg_combo.configure(values=["No templates found"])

    def on_bg_selected(self, bg_name):
        # Find matching background
        bg_item = next((bg for bg in self.bg_list if bg["name"] == bg_name), None)
        if bg_item:
            self.active_bg = bg_item
            
            # Reset manual slider tweaks
            self.x_slider.set(0)
            self.y_slider.set(0)
            self.scale_slider.set(1.0)
            
            # Load coords in preview widget
            self.preview_widget.set_background(bg_item["path"], bg_item["coords"])
            
            # Set mode menu to template default mode
            default_mode = bg_item["coords"].get("mode", "fit").capitalize()
            self.mode_menu.set(default_mode)
            
            # Pass transform params to sync state
            self.preview_widget.set_parameters(
                mode=default_mode.lower(),
                scale=1.0,
                offset_x=0,
                offset_y=0
            )

    def import_custom_background(self):
        # Open file dialog
        path = filedialog.askopenfilename(
            title="Import Background Image Template",
            filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.webp")]
        )
        if path:
            dest_dir = self.root_dir / "bg"
            dest_dir.mkdir(exist_ok=True)
            
            # Copy file to bg/
            dest_path = dest_dir / os.path.basename(path)
            try:
                shutil.copy2(path, dest_path)
                # Rescan and select newly loaded background
                self.refresh_backgrounds()
                new_name = os.path.basename(path).replace("_", " ").split(".")[0].capitalize()
                self.bg_combo.set(new_name)
                self.on_bg_selected(new_name)
            except Exception as e:
                messagebox.showerror("Error", f"Could not import background template: {e}")

    # --- Loading Videos ---
    
    def import_videos_flow(self):
        # User selects one or more files
        paths = filedialog.askopenfilenames(
            title="Import Videos",
            filetypes=[("Video Files", "*.mp4;*.mov;*.avi;*.mkv;*.webp")]
        )
        if not paths:
            return
            
        self.imported_videos = list(paths)
        
        # Check if single or batch
        if len(self.imported_videos) == 1:
            # Single Video Mode
            self.batch_list_frame.grid_remove() # Hide batch panel
            
            path = self.imported_videos[0]
            self.vid_info_label.configure(
                text=f"Loaded: {os.path.basename(path)}\nRetrieving metadata..."
            )
            
            # Load metadata
            try:
                meta = get_video_metadata(path)
                
                # Check for errors in metadata
                if "error" in meta and not meta.get("width"):
                    raise ValueError(meta["error"])
                    
                dur = meta["duration"]
                w, h = meta["width"], meta["height"]
                fps = meta["fps"]
                
                self.vid_info_label.configure(
                    text=f"File: {os.path.basename(path)}\nSize: {w}x{h} | FPS: {fps:.1f}\nDuration: {dur:.2f}s"
                )
                
                # Update Trim Sliders max limits
                self.trim_start_slider.slider.configure(to=dur)
                self.trim_start_slider.set(0.0)
                
                self.trim_end_slider.slider.configure(to=dur)
                self.trim_end_slider.set(dur)
                
                # Pass data to preview
                self.preview_widget.load_video(path)
                
                # Synchronize orientation and variables
                self.preview_widget.set_parameters(
                    trim_start=0.0,
                    trim_end=dur,
                    speed=self.speed_slider.get(),
                    rotate=int(self.rot_menu.get().replace("°", "")),
                    flip_h=self.flip_h_switch.get(),
                    flip_v=self.flip_v_switch.get()
                )
            except Exception as e:
                messagebox.showerror("Error Reading Video", f"Could not load metadata for this video:\n{e}")
                self.imported_videos = []
                self.vid_info_label.configure(text="No Video Loaded (Supports MP4, MOV, AVI)")
        else:
            # Batch Mode
            self.batch_list_frame.grid() # Show batch panel
            
            # Update UI textboxes
            self.batch_textbox.delete("1.0", "end")
            for idx, p in enumerate(self.imported_videos):
                self.batch_textbox.insert("end", f"{idx + 1}. {os.path.basename(p)} ({p})\n")
                
            self.vid_info_label.configure(
                text=f"BATCH MODE ACTIVE\n({len(self.imported_videos)} videos queued)"
            )
            
            # Load the FIRST video in the queue into the preview window as a representative preview
            path = self.imported_videos[0]
            try:
                meta = get_video_metadata(path)
                dur = meta["duration"]
                self.trim_start_slider.slider.configure(to=dur)
                self.trim_start_slider.set(0.0)
                self.trim_end_slider.slider.configure(to=dur)
                self.trim_end_slider.set(dur)
                
                self.preview_widget.load_video(path)
            except Exception:
                pass

    def clear_batch_queue(self):
        self.imported_videos = []
        self.batch_list_frame.grid_remove()
        self.preview_widget.stop()
        if self.preview_widget.video_loader:
            self.preview_widget.video_loader.close()
            self.preview_widget.video_loader = None
        self.vid_info_label.configure(text="No Video Loaded (Supports MP4, MOV, AVI)")
        self.preview_widget.update_preview()

    # --- Synchronizing parameters with preview ---
    
    def sync_sliders_from_drag(self, scale, offset_x, offset_y):
        # Temporarily block callbacks if needed, but since sliders use direct commands 
        # that trigger update_preview, we just set them.
        self.scale_slider.set(scale)
        self.x_slider.set(offset_x)
        self.y_slider.set(offset_y)

    def on_coordinate_changed(self, val):
        self.preview_widget.set_parameters(
            scale=self.scale_slider.get(),
            offset_x=int(self.x_slider.get()),
            offset_y=int(self.y_slider.get())
        )

    def on_mode_changed(self, val):
        self.preview_widget.set_parameters(mode=val.lower())

    def on_audio_changed(self):
        self.preview_widget.keep_audio = bool(self.audio_switch.get())
        if self.preview_widget.is_playing:
            self.preview_widget.pause()
            self.preview_widget.play()

    def on_brightness_changed(self, val):
        # Save brightness value on preview object and redraw
        self.preview_widget.brightness_val = val
        self.preview_widget.update_preview()

    def on_contrast_changed(self, val):
        # Save contrast value on preview object and redraw
        self.preview_widget.contrast_val = val
        self.preview_widget.update_preview()

    def on_trim_changed(self, val):
        self.preview_widget.set_parameters(
            trim_start=self.trim_start_slider.get(),
            trim_end=self.trim_end_slider.get()
        )

    def on_speed_changed(self, val):
        self.preview_widget.set_parameters(speed=val)

    def on_rotation_changed(self, val):
        self.preview_widget.set_parameters(rotate=int(val.replace("°", "")))

    def on_flip_changed(self):
        self.preview_widget.set_parameters(
            flip_h=self.flip_h_switch.get(),
            flip_v=self.flip_v_switch.get()
        )

    def on_snap_changed(self):
        # Just update preview state
        pass

    # --- Saving custom templates ---
    
    def save_custom_coords_to_registry(self):
        if not self.active_bg:
            messagebox.showwarning("Warning", "Please select a background template first.")
            return
            
        # Get coordinates
        # Width/height are computed from current video bounds or scaled predefined bounds
        # We can construct coordinates box based on preview settings
        coords = {
            "name": self.active_bg["name"],
            # Since offsets are relative to template base coordinates, 
            # we write the final coordinates
            "x": self.preview_widget.layout_coords["x"] if self.preview_widget.layout_coords else self.active_bg["coords"]["x"],
            "y": self.preview_widget.layout_coords["y"] if self.preview_widget.layout_coords else self.active_bg["coords"]["y"],
            "width": self.preview_widget.layout_coords["width"] if self.preview_widget.layout_coords else self.active_bg["coords"]["width"],
            "height": self.preview_widget.layout_coords["height"] if self.preview_widget.layout_coords else self.active_bg["coords"]["height"],
            "mode": self.mode_menu.get().lower()
        }
        
        # Save to loader
        self.bg_loader.update_template_coords(self.active_bg["filename"], coords)
        
        # Re-fetch background configs
        self.refresh_backgrounds()
        self.bg_combo.set(coords["name"])
        
        messagebox.showinfo("Success", f"Coordinates saved as default for template: '{coords['name']}'!")

    # --- Render Triggering ---
    
    def browse_output_dir(self):
        path = filedialog.askdirectory(title="Select Output Folder")
        if path:
            self.output_selector.set_path(path)

    def open_settings_dialog(self):
        SettingsDialog(self, on_save_callback=self.load_app_settings)

    def on_generate_clicked(self):
        # 1. Validation
        if not self.imported_videos:
            messagebox.showwarning("Missing Input", "Please import a video first.")
            return
        if not self.active_bg:
            messagebox.showwarning("Missing Background", "Please select a template background.")
            return
            
        # Verify if FFmpeg is installed
        binaries = find_binaries()
        if not binaries.get("ffmpeg") or not binaries.get("ffprobe"):
            ans = messagebox.askyesno(
                "FFmpeg Required", 
                "The FFmpeg video engine is not found on your system.\nWould you like to open Settings to download it?"
            )
            if ans:
                self.open_settings_dialog()
            return
            
        # Parse resolution string (e.g. "1080x1920 (TikTok Default)" -> "1080x1920")
        res_raw = self.res_menu.get()
        resolution_str = res_raw.split()[0]
        
        # Gather exporter params
        export_params = {
            "bg_path": self.active_bg["path"],
            "target_coords": self.active_bg["coords"],
            "mode": self.mode_menu.get().lower(),
            "scale": self.scale_slider.get(),
            "offset_x": int(self.x_slider.get()),
            "offset_y": int(self.y_slider.get()),
            "trim_start": self.trim_start_slider.get(),
            "trim_end": self.trim_end_slider.get(),
            "speed": self.speed_slider.get(),
            "rotate": int(self.rot_menu.get().replace("°", "")),
            "flip_h": self.flip_h_switch.get(),
            "flip_v": self.flip_v_switch.get(),
            "keep_audio": self.audio_switch.get(),
            "resolution_str": resolution_str,
            "fps": int(self.fps_menu.get()),
            "quality": self.q_menu.get(),
            "gpu_accel": self.gpu_accel,
            "output_dir": self.output_selector.get_path()
        }
        
        # Stop preview player before rendering (saves CPU cycles & file locks!)
        self.preview_widget.stop()
        
        if len(self.imported_videos) == 1:
            # Single render
            input_path = self.imported_videos[0]
            video_name = Path(input_path).stem
            output_path = os.path.join(export_params["output_dir"], f"{video_name}_zyra.mp4")
            
            # Deconflict
            counter = 1
            while os.path.exists(output_path):
                output_path = os.path.join(export_params["output_dir"], f"{video_name}_zyra_{counter}.mp4")
                counter += 1
                
            export_params["video_path"] = input_path
            export_params["output_path"] = output_path
            
            # Open export modal
            ExportProgressDialog(self, export_params, is_batch=False)
        else:
            # Batch render
            ExportProgressDialog(self, export_params, is_batch=True, batch_videos=self.imported_videos)

    def download_video_flow(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Empty Link", "Please paste a video URL first.")
            return

        # Disable controls to avoid double downloading
        self.download_btn.configure(state="disabled", text="...")
        self.import_vid_btn.configure(state="disabled")
        self.vid_info_label.configure(text="Connecting to page & parsing info...", text_color="#00F5FF")

        # Run downloader in background thread
        import threading
        from core.downloader import download_social_video

        def run_dl():
            def progress_cb(msg):
                self.after(0, lambda: self.vid_info_label.configure(text=msg))

            try:
                video_path = download_social_video(url, progress_cb)
                self.after(0, lambda: self._on_download_complete(video_path))
            except Exception as e:
                self.after(0, lambda: self._on_download_failed(str(e)))

        t = threading.Thread(target=run_dl, daemon=True)
        t.start()

    def _on_download_complete(self, video_path):
        # Reset buttons
        self.download_btn.configure(state="normal", text="DL")
        self.import_vid_btn.configure(state="normal")
        self.url_entry.delete(0, "end")

        # Load video metadata as single video mode
        self.imported_videos = [video_path]
        self.batch_list_frame.grid_remove() # Hide batch panel

        self.vid_info_label.configure(
            text=f"Loaded: {os.path.basename(video_path)}\nRetrieving metadata...",
            text_color="#FFFFFF"
        )

        try:
            meta = get_video_metadata(video_path)
            if "error" in meta and not meta.get("width"):
                raise ValueError(meta["error"])
                
            dur = meta["duration"]
            w, h = meta["width"], meta["height"]
            fps = meta["fps"]
            
            self.vid_info_label.configure(
                text=f"Downloaded: {os.path.basename(video_path)}\nSize: {w}x{h} | FPS: {fps:.1f}\nDuration: {dur:.2f}s",
                text_color="#00E676" # Green success highlight
            )
            
            # Update Trim Sliders
            self.trim_start_slider.slider.configure(to=dur)
            self.trim_start_slider.set(0.0)
            self.trim_end_slider.slider.configure(to=dur)
            self.trim_end_slider.set(dur)
            
            # Load in preview
            self.preview_widget.load_video(video_path)
            
            # Sync
            self.preview_widget.set_parameters(
                trim_start=0.0,
                trim_end=dur,
                speed=self.speed_slider.get(),
                rotate=int(self.rot_menu.get().replace("°", "")),
                flip_h=self.flip_h_switch.get(),
                flip_v=self.flip_v_switch.get()
            )
        except Exception as e:
            messagebox.showerror("Error Reading Video", f"Could not load metadata for this video:\n{e}")
            self.imported_videos = []
            self.vid_info_label.configure(
                text="No Video Loaded (Supports MP4, MOV, AVI)",
                text_color="#A0A0B0"
            )

    def _on_download_failed(self, err):
        self.download_btn.configure(state="normal", text="DL")
        self.import_vid_btn.configure(state="normal")
        self.vid_info_label.configure(
            text="No Video Loaded (Supports MP4, MOV, AVI)",
            text_color="#FF8A8A"
        )
        messagebox.showerror("Download Failed", f"Failed to download video:\n{err}")
