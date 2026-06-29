import sys
import customtkinter as ctk
import tkinter as tk
from pathlib import Path
from PIL import Image, ImageTk
from ui.home import ZyraEditorApp

# Force Windows to use the custom icon for the taskbar icon rather than grouping it under generic Python
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("zyra.tiktok.videoeditor.1.0")
    except Exception as e:
        print(f"Failed to set AppUserModelID: {e}")

class ZyraApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Zyra Tik Tok - Pro Video Editor")
        self.geometry("1180x780")
        self.minsize(1050, 720)
        
        # Set window icon (generate ICO from PNG on Windows to replace the default blue icon completely)
        assets_dir = Path(__file__).resolve().parent / "assets"
        png_path = assets_dir / "logo.png"
        ico_path = assets_dir / "logo.ico"
        
        if png_path.exists() and not ico_path.exists():
            try:
                img = Image.open(png_path)
                img.save(ico_path, format="ICO")
            except Exception as e:
                print(f"Failed to generate ICO icon: {e}")
                
        if ico_path.exists():
            try:
                self.iconbitmap(str(ico_path))
            except Exception as e:
                print(f"Failed to set ICO icon: {e}")
        elif png_path.exists():
            try:
                img = Image.open(png_path)
                self.icon_image = ImageTk.PhotoImage(img)
                self.iconphoto(True, self.icon_image)
            except Exception as e:
                print(f"Failed to set PNG icon: {e}")
        
        # Set dark theme styling
        ctk.set_appearance_mode("Dark")
        
        # Main layout frame
        self.editor = ZyraEditorApp(self)
        self.editor.pack(fill="both", expand=True)
        
        # Clean protocol handler
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def on_close(self):
        # Stop playback to free video files
        if hasattr(self.editor, 'preview_widget') and self.editor.preview_widget:
            self.editor.preview_widget.stop()
            if self.editor.preview_widget.video_loader:
                self.editor.preview_widget.video_loader.close()
        self.destroy()

if __name__ == "__main__":
    app = ZyraApp()
    app.mainloop()
