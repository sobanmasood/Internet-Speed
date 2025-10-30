import psutil
import time
import threading
from pystray import Icon, MenuItem, Menu
from PIL import Image, ImageDraw

class LiveSpeedTray:
    def __init__(self):
        self.icon = Icon("LiveSpeed")
        self.running = True
        self.icon.icon = self.create_icon()
        self.icon.menu = Menu(
            MenuItem("Exit", self.exit_app)
        )

    def create_icon(self):
        img = Image.new("RGB", (64, 64), "white")
        draw = ImageDraw.Draw(img)
        draw.rectangle((16, 16, 48, 48), fill="blue")
        return img

    def update_speed(self):
        old_recv = psutil.net_io_counters().bytes_recv
        old_sent = psutil.net_io_counters().bytes_sent
        while self.running:
            time.sleep(1)
            new_recv = psutil.net_io_counters().bytes_recv
            new_sent = psutil.net_io_counters().bytes_sent

            down_speed = (new_recv - old_recv) * 8 / 1_000_000  # Mbps
            up_speed = (new_sent - old_sent) * 8 / 1_000_000

            self.icon.title = f"↓ {down_speed:.2f} Mbps | ↑ {up_speed:.2f} Mbps"
            old_recv, old_sent = new_recv, new_sent

    def exit_app(self, icon, item):
        self.running = False
        self.icon.stop()

    def run(self):
        threading.Thread(target=self.update_speed, daemon=True).start()
        self.icon.run()

if __name__ == "__main__":
    LiveSpeedTray().run()