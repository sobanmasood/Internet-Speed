import time
import threading
import tkinter as tk
import sys
import os
from tkinter import Menu

from network_monitor import NetworkMonitor

try:
    import winreg
except ImportError:
    winreg = None # Flag that we are not on Windows

class StartupManager:
    """Manages the application's entry in the Windows startup registry."""
    APP_NAME = "InternetSpeedMonitor"
    REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def __init__(self):
        if not winreg:
            raise NotImplementedError("Startup management is only available on Windows.")

    def _get_command(self):
        """Returns the command that should be used to run the application."""
        # For a script, this is 'python.exe script.py'. For a frozen app (pyinstaller), it's just the exe path.
        if getattr(sys, 'frozen', False):
            return f'"{sys.executable}"'
        else:
            return f'"{sys.executable}" "{os.path.abspath(sys.argv[0])}"'

    def is_enabled(self):
        """Checks if the application is set to run on startup."""
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.REG_PATH, 0, winreg.KEY_READ) as key:
                winreg.QueryValueEx(key, self.APP_NAME)
            return True
        except FileNotFoundError:
            return False

    def set_startup(self, enable: bool):
        """Enables or disables the application from running on startup."""
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self.REG_PATH, 0, winreg.KEY_WRITE) as key:
                if enable:
                    winreg.SetValueEx(key, self.APP_NAME, 0, winreg.REG_SZ, self._get_command())
                    print(f"Added '{self.APP_NAME}' to Windows startup.")
                else:
                    winreg.DeleteValue(key, self.APP_NAME)
                    print(f"Removed '{self.APP_NAME}' from Windows startup.")
        except FileNotFoundError as e:
            print(f"Could not modify startup registry key: {e}")

class Application:
    def __init__(self):
        self._root = tk.Tk()
        self._running = True
        self.update_interval = tk.DoubleVar(value=1.0)
        self.network_interface = tk.StringVar()
        self.start_with_windows = tk.BooleanVar()
        self.display_mode = tk.StringVar(value="Vertical")

        available_interfaces = NetworkMonitor.list_interfaces()
        if not available_interfaces:
            raise IOError("No active network interfaces found.")

        self._monitor = NetworkMonitor(interface=available_interfaces[0])
        self.network_interface.set(self._monitor.interface)

        try:
            self.startup_manager = StartupManager() if winreg else None
            if self.startup_manager:
                self.start_with_windows.set(self.startup_manager.is_enabled())
        except NotImplementedError:
            self.startup_manager = None

        self._setup_window()
        self._update_thread = threading.Thread(target=self._update_loop, daemon=True)

    def _setup_window(self):
        """Configures the main tkinter window to act like a widget."""
        self._root.title("Speed Monitor")
        self._root.geometry("100x55+100+100")  # WidthxHeight+X+Y
        self._root.overrideredirect(True)  # Makes it borderless
        self._root.attributes("-topmost", True)  # Always on top
        self._root.configure(bg="black")
        self._configure_display() # Setup labels based on display mode

        # Right-click menu
        menu = Menu(self._root, tearoff=0)

        # --- Interface Submenu ---
        interface_menu = Menu(menu, tearoff=0)
        for iface in NetworkMonitor.list_interfaces():
            interface_menu.add_radiobutton(
                label=iface, variable=self.network_interface, value=iface
            )
        menu.add_cascade(label="Network Interface", menu=interface_menu)
        # Add a trace to the variable to call a function when it's changed
        self.network_interface.trace_add("write", self._on_interface_change)

        # --- Display Mode Submenu ---
        display_menu = Menu(menu, tearoff=0)
        modes = ["Vertical", "Horizontal", "Download Only", "Upload Only"]
        for mode in modes:
            display_menu.add_radiobutton(
                label=mode, variable=self.display_mode, value=mode
            )
        menu.add_cascade(label="Display Mode", menu=display_menu)
        self.display_mode.trace_add("write", self._on_display_mode_change)

        # --- Interval Submenu ---
        interval_menu = Menu(menu, tearoff=0)
        for interval in [0.5, 1, 2, 5]:
            interval_menu.add_radiobutton(
                label=f"{interval}s", variable=self.update_interval, value=interval
            )
        menu.add_cascade(label="Update Interval", menu=interval_menu)

        # --- Startup Option ---
        if self.startup_manager:
            menu.add_separator()
            menu.add_checkbutton(
                label="Start with Windows",
                variable=self.start_with_windows,
                command=self._on_toggle_startup
            )

        # --- Exit command ---
        menu.add_separator()
        menu.add_command(label="Exit", command=self.exit_app)
        self._root.bind("<Button-3>", lambda e: menu.post(e.x_root, e.y_root))

    def _configure_display(self, *args):
        """Destroys and recreates labels based on the current display mode."""
        for widget in self._root.winfo_children():
            widget.destroy()

        mode = self.display_mode.get()
        font_settings = ("Segoe UI", 10, "bold")
        label_settings = {"fg": "white", "bg": "black", "font": font_settings}

        if mode == "Vertical":
            self._root.geometry("100x55")
            self.down_label = tk.Label(self._root, text="↓--.-- Mbps", **label_settings)
            self.down_label.pack(pady=(5, 0))
            self.up_label = tk.Label(self._root, text="↑--.-- Mbps", **label_settings)
            self.up_label.pack()
        elif mode == "Horizontal":
            self._root.geometry("180x30")
            self.speed_label = tk.Label(self._root, text="↓--.-- Mbps | ↑--.-- Mbps", **label_settings)
            self.speed_label.pack(pady=5)
        elif mode == "Download Only":
            self._root.geometry("110x30")
            self.speed_label = tk.Label(self._root, text="↓--.-- Mbps", **label_settings)
            self.speed_label.pack(pady=5)
        elif mode == "Upload Only":
            self._root.geometry("110x30")
            self.speed_label = tk.Label(self._root, text="↑--.-- Mbps", **label_settings)
            self.speed_label.pack(pady=5)

        # Re-bind dragging to the root window and all new labels
        self._root.bind("<ButtonPress-1>", self._start_move)
        self._root.bind("<ButtonRelease-1>", self._stop_move)
        self._root.bind("<B1-Motion>", self._do_move)
        for child in self._root.winfo_children():
            child.bind("<ButtonPress-1>", self._start_move)
            child.bind("<ButtonRelease-1>", self._stop_move)
            child.bind("<B1-Motion>", self._do_move)

    # --- Window Dragging Methods ---
    def _start_move(self, event):
        self._root.x = event.x
        self._root.y = event.y

    def _stop_move(self, event):
        self._root.x = None
        self._root.y = None

    def _do_move(self, event):
        deltax = event.x - self._root.x
        deltay = event.y - self._root.y
        x = self._root.winfo_x() + deltax
        y = self._root.winfo_y() + deltay
        self._root.geometry(f"+{x}+{y}")

    def _on_interface_change(self, *args):
        """Callback for when the network interface selection changes."""
        try:
            self._monitor.set_interface(self.network_interface.get())
        except (ValueError, IOError) as e:
            print(f"Error switching interface: {e}")

    def _on_display_mode_change(self, *args):
        """Callback for when the display mode changes."""
        self._configure_display()

    def _on_toggle_startup(self):
        """Callback for when the 'Start with Windows' option is toggled."""
        if self.startup_manager:
            self.startup_manager.set_startup(self.start_with_windows.get())

    def _format_speed(self, speed_bytes_per_sec):
        """Formats speed in bytes/sec to a readable string in Mbps or Kbps."""
        if speed_bytes_per_sec * 8 >= 1_000_000:
            speed = speed_bytes_per_sec * 8 / 1_000_000
            return f"{speed:.1f} Mbps"
        else:
            speed = speed_bytes_per_sec * 8 / 1_000
            return f"{speed:.1f} Kbps"

    def _update_loop(self):
        """Periodically updates the speed in the tray icon."""
        while self._running:
            try:
                down_speed, up_speed = self._monitor.get_speed()
                down_str = self._format_speed(down_speed)
                up_str = self._format_speed(up_speed)
                
                mode = self.display_mode.get()
                if mode == "Vertical":
                    self.down_label.config(text=f"↓{down_str}")
                    self.up_label.config(text=f"↑{up_str}")
                elif mode == "Horizontal":
                    self.speed_label.config(text=f"↓{down_str} | ↑{up_str}")
                elif mode == "Download Only":
                    self.speed_label.config(text=f"↓{down_str}")
                elif mode == "Upload Only":
                    self.speed_label.config(text=f"↑{up_str}")
            except Exception as e:
                print(f"Error in update loop: {e}") # Log errors without crashing
            
            time.sleep(self.update_interval.get())

    def exit_app(self):
        """Stops the update loop and the tray icon."""
        self._running = False
        self._root.destroy()

    def run(self):
        """Starts the application."""
        self._update_thread.start()
        self._root.mainloop()

if __name__ == "__main__":
    try:
        app = Application()
        app.run()
    except (IOError, RuntimeError) as e:
        # If tkinter fails or network monitor fails, we can show an error.
        # For a GUI app, a message box would be better, but print is simple.
        print(f"Error starting application: {e}")
    except tk.TclError as e:
        print(f"Could not start GUI. Is a display available? Error: {e}")