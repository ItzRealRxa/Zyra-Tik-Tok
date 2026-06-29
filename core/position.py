class PositionManager:
    @staticmethod
    def calculate_layout(
        video_w, video_h, 
        bg_w, bg_h, 
        target_x, target_y, target_w, target_h, 
        mode, 
        scale=1.0, 
        offset_x=0, 
        offset_y=0, 
        snap=False, 
        snap_threshold=10
    ):
        """
        Calculates the final position, size, and source crop box for the video layer on the background.
        
        Args:
            video_w, video_h: Dimensions of the source video frame.
            bg_w, bg_h: Dimensions of the background image.
            target_x, target_y, target_w, target_h: Coordinates of the template's predefined area.
            mode: "fit", "fill", "stretch".
            scale: Manual scale multiplier.
            offset_x, offset_y: Manual pixel offsets.
            snap: True to enable snapping to background & target centers.
            snap_threshold: Distance in pixels to trigger snapping.
            
        Returns:
            dict containing coordinates, dimensions, crop box, and snap guide statuses.
        """
        if video_w <= 0 or video_h <= 0 or target_w <= 0 or target_h <= 0:
            return {
                "x": target_x, "y": target_y, "width": target_w, "height": target_h,
                "crop_box": None, "snap_x_active": False, "snap_y_active": False
            }

        # 1. Base Dimensions (before manual scale/offset)
        r_video = video_w / video_h
        r_target = target_w / target_h
        
        crop_box = None # Source crop coordinates (x1, y1, x2, y2) in video frame space
        
        if mode == "stretch":
            w_base = target_w
            h_base = target_h
            
        elif mode == "fit":
            if r_video > r_target:
                # Video is wider than target area
                w_base = target_w
                h_base = target_w / r_video
            else:
                # Video is taller than target area
                h_base = target_h
                w_base = target_h * r_video
                
        elif mode == "fill":
            # Scale video to fill the target area, then crop the excess.
            # Thus, the output overlay size on the background is exactly the target box.
            w_base = target_w
            h_base = target_h
            
            # Determine crop dimensions in video space
            if r_video > r_target:
                # Video is wider than target area -> crop left/right sides
                # We match the height
                scale_factor = target_h / video_h
                w_crop = target_w / scale_factor
                h_crop = video_h
                
                cx1 = int((video_w - w_crop) / 2)
                cy1 = 0
                cx2 = int(cx1 + w_crop)
                cy2 = int(video_h)
            else:
                # Video is taller than target area -> crop top/bottom sides
                # We match the width
                scale_factor = target_w / video_w
                w_crop = video_w
                h_crop = target_h / scale_factor
                
                cx1 = 0
                cy1 = int((video_h - h_crop) / 2)
                cx2 = int(video_w)
                cy2 = int(cy1 + h_crop)
                
            crop_box = (cx1, cy1, cx2, cy2)

        # Apply manual scale to the overlay dimensions
        w_final = w_base * scale
        h_final = h_base * scale
        
        # Base centered positions relative to target area
        if mode == "fill":
            x_base = target_x
            y_base = target_y
        else:
            x_base = target_x + (target_w - w_final) / 2
            y_base = target_y + (target_h - h_final) / 2
            
        # Apply manual offsets
        x_final = x_base + offset_x
        y_final = y_base + offset_y
        
        # Snapping Guide calculations
        snap_x_active = False
        snap_y_active = False
        
        if snap:
            # 1. Background centers
            bg_cx = bg_w / 2
            bg_cy = bg_h / 2
            
            # 2. Target area centers
            target_cx = target_x + target_w / 2
            target_cy = target_y + target_h / 2
            
            # Current video centers
            video_cx = x_final + w_final / 2
            video_cy = y_final + h_final / 2
            
            # Snap X (Horizontal snapping to BG center or Target center)
            if abs(video_cx - bg_cx) < snap_threshold:
                x_final = bg_cx - w_final / 2
                snap_x_active = True
            elif abs(video_cx - target_cx) < snap_threshold:
                x_final = target_cx - w_final / 2
                snap_x_active = True
                
            # Snap Y (Vertical snapping to BG center or Target center)
            if abs(video_cy - bg_cy) < snap_threshold:
                y_final = bg_cy - h_final / 2
                snap_y_active = True
            elif abs(video_cy - target_cy) < snap_threshold:
                y_final = target_cy - h_final / 2
                snap_y_active = True

        return {
            "x": int(x_final),
            "y": int(y_final),
            "width": int(w_final),
            "height": int(h_final),
            "crop_box": crop_box,
            "snap_x_active": snap_x_active,
            "snap_y_active": snap_y_active
        }
