import os
import json
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
from core.ffmpeg_utils import find_binaries, download_ffmpeg_binaries, get_root_dir

class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, master, on_save_callback=None, **kwargs):
        super().__init__(master, **kwargs)
        
        self.on_save_callback = on_save_callback
        
        self.title("Zyra Configuration & Diagnostics")
        self.geometry("520x480")
        self.resizable(False, False)
        self.configure(fg_color="#08080C")
        
        # Modal
        self.transient(master)
        self.grab_set()
        
        self.root_dir = get_root_dir()
        self.settings_path = self.root_dir / "config" / "settings.json"
        
        self.config_data = {}
        self.load_settings()
        
        self._build_ui()
        self.check_ffmpeg_status()

    def load_settings(self):
        if self.settings_path.exists():
            try:
                with open(self.settings_path, 'r') as f:
                    self.config_data = json.load(f)
            except Exception:
                self.config_data = {}
        else:
            self.config_data = {}
            
        # Defaults
        self.config_data.setdefault("ffmpeg_path", "")
        self.config_data.setdefault("ffprobe_path", "")
        self.config_data.setdefault("gpu_acceleration", False)
        self.config_data.setdefault("export_dir", "./output")

    def save_settings(self):
        # Update settings dict from entries
        self.config_data["ffmpeg_path"] = self.ffmpeg_entry.get()
        self.config_data["ffprobe_path"] = self.ffprobe_entry.get()
        self.config_data["gpu_acceleration"] = self.gpu_switch.get()
        self.config_data["export_dir"] = self.export_entry.get()
        
        try:
            self.settings_path.parent.mkdir(exist_ok=True)
            with open(self.settings_path, 'w') as f:
                json.dump(self.config_data, f, indent=2)
            
            if self.on_save_callback:
                self.on_save_callback()
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Could not save settings: {e}")

    def _build_ui(self):
        # Header Title
        title_label = ctk.CTkLabel(
            self, 
            text="Application Settings".upper(), 
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            text_color="#FF007F"  # Neon pink highlight
        )
        title_label.pack(anchor="w", padx=25, pady=(20, 10))
        
        # 1. FFmpeg Diagnostic Section
        diag_frame = ctk.CTkFrame(self, fg_color="#14141D", border_color="#25253C", border_width=1.5, corner_radius=12)
        diag_frame.pack(fill="x", padx=25, pady=5)
        
        self.status_title = ctk.CTkLabel(
            diag_frame, 
            text="FFmpeg Engine Status:", 
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            text_color="#FFFFFF"
        )
        self.status_title.grid(row=0, column=0, sticky="w", padx=15, pady=(10, 5))
        
        self.status_val = ctk.CTkLabel(
            diag_frame, 
            text="Checking...", 
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            text_color="#A0A0C0"
        )
        self.status_val.grid(row=0, column=1, sticky="e", padx=15, pady=(10, 5))
        diag_frame.columnconfigure(1, weight=1)
        
        self.download_btn = ctk.CTkButton(
            diag_frame, 
            text="DOWNLOAD FFmpeg BINARIES", 
            fg_color="#FF007F",
            hover_color="#FF409C",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            height=28,
            command=self.trigger_ffmpeg_download
        )
        self.download_btn.grid(row=1, column=0, columnspan=2, sticky="ew", padx=15, pady=5)
        
        self.download_progress = ctk.CTkLabel(
            diag_frame, 
            text="", 
            font=ctk.CTkFont(family="Inter", size=11),
            text_color="#00F5FF"
        )
        self.download_progress.grid(row=2, column=0, columnspan=2, sticky="w", padx=15, pady=(0, 10))
        self.download_progress.grid_remove() # hide initially
        
        # 2. Config Entries
        form_frame = ctk.CTkFrame(self, fg_color="transparent")
        form_frame.pack(fill="both", expand=True, padx=25, pady=10)
        form_frame.columnconfigure(0, weight=1)
        form_frame.columnconfigure(1, weight=0)
        
        # FFmpeg Binary Path
        self.ffmpeg_label = ctk.CTkLabel(
            form_frame, 
            text="Custom FFmpeg Executable Path:", 
            font=ctk.CTkFont(family="Inter", size=12),
            text_color="#A0A0C0"
        )
        self.ffmpeg_label.grid(row=0, column=0, columnspan=2, sticky="w", pady=(5, 2))
        
        self.ffmpeg_entry = ctk.CTkEntry(form_frame, fg_color="#08080C", border_color="#25253C")
        self.ffmpeg_entry.insert(0, self.config_data.get("ffmpeg_path", ""))
        self.ffmpeg_entry.grid(row=1, column=0, sticky="ew", padx=(0, 10), pady=(0, 10))
        
        self.ffmpeg_browse = ctk.CTkButton(
            form_frame, text="Browse", width=60, fg_color="#25253C", hover_color="#FF007F",
            command=lambda: self.browse_file(self.ffmpeg_entry, "Select FFmpeg.exe", [("FFmpeg Executable", "ffmpeg.exe;*.exe")])
        )
        self.ffmpeg_browse.grid(row=1, column=1, sticky="e", pady=(0, 10))
        
        # FFprobe Binary Path
        self.ffprobe_label = ctk.CTkLabel(
            form_frame, 
            text="Custom FFprobe Executable Path:", 
            font=ctk.CTkFont(family="Inter", size=12),
            text_color="#A0A0C0"
        )
        self.ffprobe_label.grid(row=2, column=0, columnspan=2, sticky="w", pady=(5, 2))
        
        self.ffprobe_entry = ctk.CTkEntry(form_frame, fg_color="#08080C", border_color="#25253C")
        self.ffprobe_entry.insert(0, self.config_data.get("ffprobe_path", ""))
        self.ffprobe_entry.grid(row=3, column=0, sticky="ew", padx=(0, 10), pady=(0, 10))
        
        self.ffprobe_browse = ctk.CTkButton(
            form_frame, text="Browse", width=60, fg_color="#25253C", hover_color="#FF007F",
            command=lambda: self.browse_file(self.ffprobe_entry, "Select FFprobe.exe", [("FFprobe Executable", "ffprobe.exe;*.exe")])
        )
        self.ffprobe_browse.grid(row=3, column=1, sticky="e", pady=(0, 10))
        
        # Default Export Folder
        self.export_label = ctk.CTkLabel(
            form_frame, 
            text="Default Output Export Folder:", 
            font=ctk.CTkFont(family="Inter", size=12),
            text_color="#A0A0C0"
        )
        self.export_label.grid(row=4, column=0, columnspan=2, sticky="w", pady=(5, 2))
        
        self.export_entry = ctk.CTkEntry(form_frame, fg_color="#08080C", border_color="#25253C")
        self.export_entry.insert(0, self.config_data.get("export_dir", "./output"))
        self.export_entry.grid(row=5, column=0, sticky="ew", padx=(0, 10), pady=(0, 10))
        
        self.export_browse = ctk.CTkButton(
            form_frame, text="Browse", width=60, fg_color="#25253C", hover_color="#FF007F",
            command=self.browse_dir
        )
        self.export_browse.grid(row=5, column=1, sticky="e", pady=(0, 10))
        
        # GPU Encoding Option
        self.gpu_label = ctk.CTkLabel(
            form_frame, 
            text="Hardware GPU Acceleration:", 
            font=ctk.CTkFont(family="Inter", size=12),
            text_color="#A0A0C0"
        )
        self.gpu_label.grid(row=6, column=0, sticky="w", pady=(10, 5))
        
        self.gpu_switch = ctk.CTkSwitch(
            form_frame, 
            text="NVIDIA NVENC (H.264)", 
            progress_color="#FF007F",
            button_color="#00F5FF",
            button_hover_color="#50FFFF"
        )
        if self.config_data.get("gpu_acceleration", False):
            self.gpu_switch.select()
        else:
            self.gpu_switch.deselect()
        self.gpu_switch.grid(row=6, column=1, sticky="e", pady=(10, 5))
        
        # 3. Actions Row
        actions_frame = ctk.CTkFrame(self, fg_color="transparent")
        actions_frame.pack(fill="x", padx=25, pady=(5, 25))
        
        save_btn = ctk.CTkButton(
            actions_frame, 
            text="SAVE SETTINGS", 
            fg_color="#00E676",
            hover_color="#00C853",
            text_color="#002D04",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            command=self.save_settings
        )
        save_btn.pack(side="right")
        
        cancel_btn = ctk.CTkButton(
            actions_frame, 
            text="CANCEL", 
            fg_color="#25253C",
            hover_color="#FF007F",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            command=self.destroy
        )
        cancel_btn.pack(side="right", padx=(0, 10))

    def browse_file(self, entry, title, filetypes):
        path = filedialog.askopenfilename(title=title, filetypes=filetypes)
        if path:
            entry.delete(0, "end")
            entry.insert(0, path)

    def browse_dir(self):
        path = filedialog.askdirectory(title="Select Output Folder")
        if path:
            self.export_entry.delete(0, "end")
            self.export_entry.insert(0, path)

    def check_ffmpeg_status(self):
        binaries = find_binaries()
        if binaries.get("ffmpeg") and binaries.get("ffprobe"):
            self.status_val.configure(text="ENGINE READY (Local/System)", text_color="#00E676")
            self.download_btn.configure(text="REDOWNLOAD FFmpeg")
        else:
            self.status_val.configure(text="ENGINE MISSING", text_color="#FF8A8A")
            self.download_btn.configure(text="INSTALL FFmpeg ENGINE")

    def trigger_ffmpeg_download(self):
        self.download_btn.configure(state="disabled")
        self.download_progress.grid()
        self.download_progress.configure(text="Connecting to server...", text_color="#00F5FF")
        
        def run_dl():
            def cb(val):
                if isinstance(val, float):
                    self.download_progress.configure(
                        text=f"Downloading: {int(val * 100)}% completed...",
                        text_color="#00F5FF"
                    )
                else:
                    self.download_progress.configure(text=str(val), text_color="#00E676")
                    
            success = download_ffmpeg_binaries(progress_callback=cb)
            
            # Reset UI state
            self.download_btn.configure(state="normal")
            self.check_ffmpeg_status()
            
        t = threading.Thread(target=run_dl, daemon=True)
        t.start()
