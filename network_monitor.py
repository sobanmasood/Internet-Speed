import psutil
import time

class NetworkMonitor:
    """Monitors network download and upload speed."""

    def __init__(self, interface=None):
        self.interface = interface or self._find_main_interface()
        if not self.interface:
            raise IOError("No active network interface found.")
        
        print(f"Monitoring network interface: {self.interface}")
        
        stats = psutil.net_io_counters(pernic=True).get(self.interface)
        if not stats:
            raise IOError(f"Could not get stats for interface {self.interface}")

        self._last_recv = stats.bytes_recv
        self._last_sent = stats.bytes_sent
        self._last_time = time.time()

    @staticmethod
    def list_interfaces():
        """Lists all non-loopback, active network interfaces."""
        interfaces = []
        stats = psutil.net_if_stats()
        for iface, addrs in psutil.net_if_addrs().items():
            if stats[iface].isup and iface != 'lo' and 'Loopback' not in iface:
                interfaces.append(iface)
        return interfaces

    def set_interface(self, interface):
        """Changes the monitored network interface and resets stats."""
        all_stats = psutil.net_io_counters(pernic=True)
        if interface not in all_stats:
            raise ValueError(f"Interface {interface} not found.")
        
        print(f"Switching to monitor network interface: {interface}")
        self.interface = interface
        self._reset_stats()

    def _find_main_interface(self):
        """Finds the primary non-loopback, active network interface."""
        stats = psutil.net_if_stats()
        for iface, addrs in psutil.net_if_addrs().items():
            if stats[iface].isup and iface != 'lo' and 'Loopback' not in iface:
                return iface
        return None

    def _reset_stats(self):
        """Resets the byte counters and timestamp."""
        stats = psutil.net_io_counters(pernic=True).get(self.interface)
        self._last_recv = stats.bytes_recv if stats else 0
        self._last_sent = stats.bytes_sent if stats else 0
        self._last_time = time.time()

    def get_speed(self):
        """
        Calculates and returns the current download and upload speed in bytes per second.
        """
        stats = psutil.net_io_counters(pernic=True).get(self.interface)
        if not stats:
            return 0, 0 # Return 0 if interface is suddenly unavailable

        current_recv = stats.bytes_recv
        current_sent = stats.bytes_sent
        current_time = time.time()

        time_delta = current_time - self._last_time
        down_speed = (current_recv - self._last_recv) / time_delta if time_delta > 0 else 0
        up_speed = (current_sent - self._last_sent) / time_delta if time_delta > 0 else 0

        self._last_recv, self._last_sent, self._last_time = current_recv, current_sent, current_time
        return down_speed, up_speed