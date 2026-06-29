import cv2
import numpy as np
from PIL import Image

class VideoLoader:
    def __init__(self, video_path):
        self.video_path = video_path
        self.cap = cv2.VideoCapture(video_path)
        
        # Read basic metadata
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.duration = self.total_frames / self.fps if self.fps else 0
        
        # Keep track of current frame
        self.current_frame_idx = 0

    def get_frame(self, frame_index, rotate=0, flip_h=False, flip_v=False, brightness=0.0, contrast=1.0):
        """
        Reads a specific frame index and applies video transformations.
        Returns a PIL Image, or None if reading fails.
        """
        if not self.cap.isOpened():
            # Try to reopen
            self.cap = cv2.VideoCapture(self.video_path)
            if not self.cap.isOpened():
                return None
                
        # Limit frame index
        frame_index = max(0, min(frame_index, self.total_frames - 1))
        
        # Seek if needed (to minimize seeks, check if frame_index is current + 1)
        if frame_index != self.current_frame_idx:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
            self.current_frame_idx = frame_index
            
        ret, frame = self.cap.read()
        if not ret:
            # Try seeking specifically and reading one more time
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
            ret, frame = self.cap.read()
            if not ret:
                return None
                
        self.current_frame_idx += 1
        
        # Apply Brightness & Contrast using OpenCV convertScaleAbs
        # brightness is from -100 to 100, contrast from 0.5 to 2.0
        # Formula: new_image = alpha * image + beta
        # We clamp/offset: alpha=contrast, beta=brightness
        if brightness != 0.0 or contrast != 1.0:
            frame = cv2.convertScaleAbs(frame, alpha=contrast, beta=int(brightness))
            
        # Apply Rotation (rotate can be 0, 90, 180, 270)
        if rotate == 90:
            frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        elif rotate == 180:
            frame = cv2.rotate(frame, cv2.ROTATE_180)
        elif rotate == 270:
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
            
        # Apply Flips
        if flip_h and flip_v:
            frame = cv2.flip(frame, -1) # flip both
        elif flip_h:
            frame = cv2.flip(frame, 1)  # horizontal flip
        elif flip_v:
            frame = cv2.flip(frame, 0)  # vertical flip
            
        # Convert BGR (OpenCV) to RGB (Pillow)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return Image.fromarray(frame_rgb)

    def close(self):
        if self.cap and self.cap.isOpened():
            self.cap.release()
            
    def __del__(self):
        self.close()
