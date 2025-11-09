from pystray import Icon, Menu, MenuItem
from PIL import Image, ImageDraw, ImageFont

class SpeedTrayIcon:
    """Manages the system tray icon for the speed monitor."""

    def __init__(self, name, menu):
        self._icon = Icon(name, icon=self._create_icon())
        self._icon.menu = menu
        self._font = self._load_font()

    def _load_font(self):
        """Loads a suitable font for the icon text."""
        try:
            return ImageFont.truetype("segoeui.ttf", 30)
        except IOError:
            # Fallback to Arial or default if Segoe UI is not available
            return ImageFont.truetype("arial.ttf", 30) if "arial.ttf" else ImageFont.load_default()

    def _create_icon(self):
        """Creates a placeholder icon image."""
        img = Image.new("RGB", (64, 64), "white")
        draw = ImageDraw.Draw(img)
        draw.rectangle((16, 16, 48, 48), fill="blue")
        return img

    def _create_text_icon(self, down_str, up_str):
        """Creates a dynamic icon with speed text."""
        width, height = 64, 64
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Text for two lines
        down_text = f"↓{down_str.split(' ')[0]}"
        up_text = f"↑{up_str.split(' ')[0]}"

        # Position and draw text
        # Using textbbox to center the text
        down_bbox = draw.textbbox((0, 0), down_text, font=self._font)
        up_bbox = draw.textbbox((0, 0), up_text, font=self._font)
        draw.text(((width - down_bbox[2]) / 2, 0), down_text, font=self._font, fill="white")
        draw.text(((width - up_bbox[2]) / 2, height / 2), up_text, font=self._font, fill="white")
        return image

    def _format_speed(self, speed_bytes_per_sec):
        """Formats speed in bytes/sec to a readable string in Mbps or Kbps."""
        if speed_bytes_per_sec * 8 >= 1_000_000:
            speed = speed_bytes_per_sec * 8 / 1_000_000
            return f"{speed:.2f} Mbps"
        else:
            speed = speed_bytes_per_sec * 8 / 1_000
            return f"{speed:.1f} Kbps"

    def update_display(self, down_speed, up_speed):
        """Updates the icon image and title with formatted speeds."""
        down_str = self._format_speed(down_speed)
        up_str = self._format_speed(up_speed)

        # Update the icon with the new text image
        self._icon.icon = self._create_text_icon(down_str, up_str)
        # Also update the hover title as a fallback
        self._icon.title = f"↓ {down_str} | ↑ {up_str}"

    def update_menu(self, menu):
        """Updates the icon's menu."""
        self._icon.menu = menu

    def run(self):
        self._icon.run()

    def stop(self):
        self._icon.stop()