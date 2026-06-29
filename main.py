import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw

def bootstrap_project():
    """Initializes the required project directories and files."""
    root_dir = Path(__file__).resolve().parent
    
    # Required subdirectories
    dirs = ["assets", "bg", "input", "output", "temp", "ffmpeg", "ui", "core", "config"]
    for d in dirs:
        (root_dir / d).mkdir(exist_ok=True)
        
    # Generate default background templates if folder is empty
    bg_dir = root_dir / "bg"
    generate_default_templates(bg_dir)

def generate_default_templates(bg_dir):
    """Generates default background images matching templates.json configurations."""
    # 1. template1.png (Classic Meme Box)
    t1_path = bg_dir / "template1.png"
    if not t1_path.exists():
        img = Image.new("RGB", (1080, 1920), color="#121218")
        draw = ImageDraw.Draw(img)
        # Draw background shapes
        draw.rectangle([0, 0, 1080, 360], fill="#1C1C28")
        draw.rectangle([0, 1560, 1080, 1920], fill="#1C1C28")
        # Draw video overlay area border (x: 90, y: 360, width: 900, height: 1200)
        draw.rectangle([90, 360, 990, 1560], outline="#8A2BE2", width=6)
        
        # Simple text placeholder
        draw.rectangle([340, 140, 740, 220], fill="#0F0F16", outline="#8A2BE2", width=2)
        draw.rectangle([340, 1700, 740, 1780], fill="#0F0F16", outline="#00F5FF", width=2)
        
        img.save(str(t1_path))

    # 2. meme1.png (Classic Split Screen)
    m1_path = bg_dir / "meme1.png"
    if not m1_path.exists():
        img = Image.new("RGB", (1080, 1920), color="#1A1125")
        draw = ImageDraw.Draw(img)
        # Top Video Box (x: 0, y: 0, width: 1080, height: 960)
        draw.rectangle([0, 0, 1080, 960], outline="#00F5FF", width=8)
        # Bottom half
        draw.rectangle([0, 960, 1080, 1920], fill="#0A0710")
        
        # Grid visual helper at bottom
        for i in range(1, 4):
            draw.line([(0, 960 + i * 240), (1080, 960 + i * 240)], fill="#251838", width=2)
            
        img.save(str(m1_path))

    # 3. custom.png (Full screen template)
    c_path = bg_dir / "custom.png"
    if not c_path.exists():
        img = Image.new("RGB", (1080, 1920), color="#08080C")
        draw = ImageDraw.Draw(img)
        # Frame
        draw.rectangle([0, 0, 1080, 1920], outline="#FF007F", width=12)
        img.save(str(c_path))

if __name__ == "__main__":
    # Bootstrap project directory files
    bootstrap_project()
    
    # Launch main application
    from app import ZyraApp
    app = ZyraApp()
    app.mainloop()
