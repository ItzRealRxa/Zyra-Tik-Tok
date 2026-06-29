import customtkinter as ctk

class CardFrame(ctk.CTkFrame):
    """
    A card component with deep slate background, subtle border,
    and an optional header title. Used to group UI controls.
    """
    def __init__(self, master, title="", **kwargs):
        super().__init__(
            master, 
            fg_color="#14141D", 
            corner_radius=14, 
            border_width=1.5, 
            border_color="#25253C", 
            **kwargs
        )
        self.title = title
        
        if title:
            self.header_label = ctk.CTkLabel(
                self, 
                text=title.upper(), 
                font=ctk.CTkFont(family="Inter", size=10, weight="bold"),
                text_color="#FF007F"  # Hot pink theme color for sections
            )
            self.header_label.pack(anchor="w", padx=15, pady=(12, 6))

class LabeledSlider(ctk.CTkFrame):
    """
    A slider widget combined with a title label and a dynamic value callout.
    """
    def __init__(
        self, 
        master, 
        label_text, 
        from_, 
        to, 
        default_value=0.0, 
        number_format="{:.2f}", 
        command=None, 
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.number_format = number_format
        self.command = command
        
        # Grid layout
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)
        
        # Labels
        self.name_label = ctk.CTkLabel(
            self, 
            text=label_text, 
            font=ctk.CTkFont(family="Inter", size=11),
            text_color="#A0A0C0"
        )
        self.name_label.grid(row=0, column=0, sticky="w", padx=2, pady=0)
        
        self.val_label = ctk.CTkLabel(
            self, 
            text=self.number_format.format(default_value), 
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            text_color="#00F5FF"  # Cyan text for highlighting settings
        )
        self.val_label.grid(row=0, column=1, sticky="e", padx=2, pady=0)
        
        # Slider with Cyber Neon aesthetic
        self.slider = ctk.CTkSlider(
            self, 
            from_=from_, 
            to=to, 
            number_of_steps=100 if "int" not in number_format else (to - from_),
            button_color="#00F5FF",
            button_hover_color="#50FFFF",
            progress_color="#FF007F",
            command=self._on_value_changed
        )
        self.slider.set(default_value)
        self.slider.grid(row=1, column=0, columnspan=2, sticky="ew", padx=2, pady=(4, 8))

    def _on_value_changed(self, val):
        # Format the label
        formatted_val = self.number_format.format(val)
        self.val_label.configure(text=formatted_val)
        
        # Fire callback
        if self.command:
            # If format indicates integer, pass integer
            if "d" in self.number_format:
                self.command(int(val))
            else:
                self.command(float(val))

    def get(self):
        val = self.slider.get()
        if "d" in self.number_format:
            return int(val)
        return float(val)

    def set(self, val):
        self.slider.set(val)
        self.val_label.configure(text=self.number_format.format(val))


class FileSelector(ctk.CTkFrame):
    """
    A path selector panel with an edit entry field and a search button.
    """
    def __init__(self, master, label_text, browse_command, placeholder="", **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)
        
        # Label
        self.label = ctk.CTkLabel(
            self, 
            text=label_text, 
            font=ctk.CTkFont(family="Inter", size=11),
            text_color="#A0A0C0"
        )
        self.label.grid(row=0, column=0, columnspan=2, sticky="w", padx=2, pady=2)
        
        # Entry
        self.entry = ctk.CTkEntry(
            self, 
            placeholder_text=placeholder,
            fg_color="#08080C",
            border_color="#25253C",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=11)
        )
        self.entry.grid(row=1, column=0, sticky="ew", padx=(2, 6), pady=2)
        
        # Button
        self.button = ctk.CTkButton(
            self, 
            text="...", 
            width=36,
            fg_color="#25253C",
            hover_color="#FF007F",  # Glowing hover reaction
            text_color="#FFFFFF",
            command=browse_command
        )
        self.button.grid(row=1, column=1, sticky="e", padx=2, pady=2)

    def get_path(self):
        return self.entry.get()

    def set_path(self, path):
        self.entry.delete(0, "end")
        self.entry.insert(0, path)
