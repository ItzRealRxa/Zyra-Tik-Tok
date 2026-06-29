import os
import json
from pathlib import Path
from PIL import Image

class BackgroundLoader:
    def __init__(self):
        self.root_dir = Path(__file__).resolve().parent.parent
        self.bg_dir = self.root_dir / "bg"
        self.config_path = self.root_dir / "config" / "templates.json"
        
        # Ensure bg folder exists
        self.bg_dir.mkdir(exist_ok=True)
        
        # Templates registry loaded from json
        self.templates = {}
        self.load_templates_config()

    def load_templates_config(self):
        """Loads configuration from templates.json."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    self.templates = json.load(f)
            except Exception:
                self.templates = {}
        else:
            self.templates = {}

    def save_templates_config(self):
        """Saves current templates registry back to templates.json."""
        self.config_path.parent.mkdir(exist_ok=True)
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.templates, f, indent=2)
        except Exception as e:
            print(f"Error saving templates config: {e}")

    def scan_backgrounds(self):
        """
        Scans the bg/ folder for images.
        Returns a list of dicts: [
           {"filename": "template1.png", "path": "...", "name": "Classic Meme Box", "coords": {...}}
        ]
        """
        self.load_templates_config()
        bg_files = []
        valid_exts = {".png", ".jpg", ".jpeg", ".webp"}
        
        if self.bg_dir.exists():
            for entry in os.scandir(self.bg_dir):
                if entry.is_file() and Path(entry.name).suffix.lower() in valid_exts:
                    filename = entry.name
                    path = entry.path
                    
                    # Look up in templates configuration
                    coords = self.templates.get(filename)
                    if not coords:
                        # Auto-detect image size
                        try:
                            with Image.open(path) as img:
                                img_w, img_h = img.size
                        except Exception:
                            img_w, img_h = 1080, 1920
                        # Auto-create a default full-screen overlay if missing
                        coords = {
                            "name": filename.replace("_", " ").split(".")[0].capitalize(),
                            "x": 0,
                            "y": 0,
                            "width": img_w,
                            "height": img_h,
                            "mode": "stretch"
                        }
                        self.templates[filename] = coords
                        self.save_templates_config()
                        
                    bg_files.append({
                        "filename": filename,
                        "path": path,
                        "name": coords.get("name", filename),
                        "coords": coords
                    })
                    
        return bg_files

    def update_template_coords(self, filename, coords):
        """Updates coordinates for a template and saves config."""
        self.templates[filename] = coords
        self.save_templates_config()
