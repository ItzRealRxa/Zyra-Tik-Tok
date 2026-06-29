from PIL import Image, ImageDraw, ImageOps
from core.position import PositionManager

class Compositor:
    @staticmethod
    def compose(
        bg_image, 
        video_frame, 
        target_coords, 
        mode="fit", 
        scale=1.0, 
        offset_x=0, 
        offset_y=0, 
        snap=False,
        draw_guides=False,
        selected=False
    ):
        """
        Composites a video frame onto a background image using PIL.
        
        Args:
            bg_image: PIL Image of the background template.
            video_frame: PIL Image of the transformed video frame.
            target_coords: dict with x, y, width, height from template.
            mode: "fit", "fill", "stretch".
            scale: Manual scale multiplier.
            offset_x, offset_y: Manual pixel offsets.
            snap: True to enable snapping.
            draw_guides: True to draw borders, handles, and snapping lines (for preview).
            selected: True if the video layer is selected/active.
            
        Returns:
            A new PIL Image containing the composited frame.
        """
        if bg_image is None:
            return video_frame
            
        bg_w, bg_h = bg_image.size
        
        # If no video is imported yet, return the background as-is
        if video_frame is None:
            if draw_guides:
                # Just draw the target bounding box on the background
                canvas_img = bg_image.copy()
                draw = ImageDraw.Draw(canvas_img)
                tx, ty, tw, th = target_coords["x"], target_coords["y"], target_coords["width"], target_coords["height"]
                draw.rectangle([tx, ty, tx+tw, ty+th], outline="#00F5FF", width=3)
                # Draw a placeholder text
                draw.text((tx + 10, ty + 10), "Import Video...", fill="#00F5FF")
                return canvas_img
            return bg_image

        video_w, video_h = video_frame.size
        
        # Extract target boundaries
        tx = target_coords.get("x", 0)
        ty = target_coords.get("y", 0)
        tw = target_coords.get("width", bg_w)
        th = target_coords.get("height", bg_h)
        
        # Calculate final layout using PositionManager
        layout = PositionManager.calculate_layout(
            video_w, video_h,
            bg_w, bg_h,
            tx, ty, tw, th,
            mode, scale, offset_x, offset_y,
            snap=snap
        )
        
        vx, vy, vw, vh = layout["x"], layout["y"], layout["width"], layout["height"]
        crop_box = layout["crop_box"]
        
        # Create a copy of background to overlay video onto
        canvas_img = bg_image.copy()
        
        # Process video frame (crop and resize)
        processed_frame = video_frame
        if mode == "fill" and crop_box:
            processed_frame = video_frame.crop(crop_box)
            
        # Resize to final dimensions
        if vw > 0 and vh > 0:
            processed_frame = processed_frame.resize((vw, vh), Image.Resampling.LANCZOS)
            
        # Paste video onto background
        # We handle boundary pasting (Pillow paste handles negative coordinates natively)
        canvas_img.paste(processed_frame, (vx, vy))
        
        # Draw editor guides for Live Preview
        if draw_guides:
            draw = ImageDraw.Draw(canvas_img)
            
            # 1. Predefined Template Box (dashed/dotted purple line)
            draw.rectangle([tx, ty, tx+tw, ty+th], outline="#8A2BE2", width=2)
            
            # 2. Snapping Guides
            if layout["snap_x_active"]:
                # Draw vertical center line
                draw.line([(bg_w // 2, 0), (bg_w // 2, bg_h)], fill="#FF007F", width=2)
            if layout["snap_y_active"]:
                # Draw horizontal center line
                draw.line([(0, bg_h // 2), (bg_w, bg_h // 2)], fill="#FF007F", width=2)
                
            # 3. Video Layer Border & Handles (only if selected or hovering)
            if selected:
                # Draw cyan border around video frame
                draw.rectangle([vx, vy, vx+vw, vy+vh], outline="#00F5FF", width=3)
                
                # Draw 8 resize handles
                handle_size = 14
                half = handle_size // 2
                handles = [
                    (vx, vy),                   # Top-Left
                    (vx + vw // 2, vy),          # Top-Middle
                    (vx + vw, vy),              # Top-Right
                    (vx, vy + vh // 2),          # Middle-Left
                    (vx + vw, vy + vh // 2),      # Middle-Right
                    (vx, vy + vh),              # Bottom-Left
                    (vx + vw // 2, vy + vh),      # Bottom-Middle
                    (vx + vw, vy + vh)           # Bottom-Right
                ]
                
                for hx, hy in handles:
                    # Draw white square with cyan border
                    draw.rectangle(
                        [hx - half, hy - half, hx + half, hy + half], 
                        fill="#FFFFFF", 
                        outline="#00F5FF", 
                        width=2
                    )
                    
        return canvas_img
