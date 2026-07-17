"""System information screen."""

import platform
from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, ScrollableContainer
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, DataTable, Label
from textual.reactive import reactive
from utils.system_calls import run_command


class SystemScreen(Screen):
    """Display macOS system information."""

    BINDINGS = [("r", "refresh", "Refresh")]

    def compose(self):
        yield Header()
        yield ScrollableContainer(
            Static("System Information", classes="section-title"),
            DataTable(id="sys-info-table", show_cursor=False),
            Static("CPU & Memory", classes="section-title"),
            DataTable(id="cpu-mem-table", show_cursor=False),
            Static("Storage", classes="section-title"),
            DataTable(id="storage-table", show_cursor=False),
            Button("Refresh", id="refresh-sys", variant="primary"),
        )
        yield Footer()

    def on_mount(self):
        self.load_data()

    def load_data(self):
        self._populate_system_info()
        self._populate_cpu_mem()
        self._populate_storage()

    def _load_data(self):
        self.load_data()

    def _populate_system_info(self):
        table = self.query_one("#sys-info-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("Property")
        table.add_column("Value")

        # macOS version
        rc, out, _ = run_command("system_profiler SPSoftwareDataType", timeout=10)
        mac_ver = "N/A"
        hostname = platform.node()
        if rc == 0:
            for line in out.split("\n"):
                if "System Version:" in line:
                    mac_ver = line.split(":", 1)[1].strip()
                    break

        table.add_row("Hostname", hostname)
        table.add_row("macOS Version", mac_ver)

        # Hardware
        rc2, out2, _ = run_command("system_profiler SPHardwareDataType", timeout=10)
        if rc2 == 0:
            for line in out2.split("\n"):
                if "Model Name:" in line:
                    table.add_row("Model", line.split(":", 1)[1].strip())
                elif "Processor Name:" in line:
                    table.add_row("Processor", line.split(":", 1)[1].strip())
                elif "Processor Speed:" in line:
                    table.add_row("Processor Speed", line.split(":", 1)[1].strip())
                elif "Number of Cores:" in line:
                    table.add_row("Cores", line.split(":", 1)[1].strip())
                elif "Memory:" in line:
                    table.add_row("RAM", line.split(":", 1)[1].strip())
                elif "Serial Number" in line:
                    table.add_row("Serial", line.split(":", 1)[1].strip())

        # Uptime
        rc3, out3, _ = run_command("uptime", timeout=5)
        if rc3 == 0:
            table.add_row("Uptime", out3.strip())

        # Battery
        rc4, out4, _ = run_command("pmset -g batt", timeout=5)
        if rc4 == 0 and "drawing" in out4.lower():
            for line in out4.split("\n"):
                if "InternalBattery" in line or "drawing" in line.lower():
                    table.add_row("Battery", line.strip())
                    break
        else:
            table.add_row("Battery", "N/A (Desktop)")

    def _populate_cpu_mem(self):
        table = self.query_one("#cpu-mem-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("Metric")
        table.add_column("Value")

        # CPU load
        rc, out, _ = run_command("sysctl -n vm.loadavg", timeout=5)
        if rc == 0:
            table.add_row("Load Average", out.strip())

        # Memory via vm_stat
        rc2, out2, _ = run_command("vm_stat", timeout=5)
        if rc2 == 0:
            page_size = 16384  # default Apple Silicon page size
            rc3, out3, _ = run_command("sysctl -n hw.pagesize", timeout=5)
            if rc3 == 0:
                try:
                    page_size = int(out3.strip())
                except ValueError:
                    pass
            pages = {}
            for line in out2.split("\n"):
                if ":" in line:
                    parts = line.split(":", 1)
                    key = parts[0].strip()
                    val = parts[1].strip().rstrip(".")
                    try:
                        pages[key] = int(val)
                    except ValueError:
                        pass
            active = pages.get("Pages active", 0) * page_size
            wired = pages.get("Pages wired down", 0) * page_size
            free = pages.get("Pages free", 0) * page_size
            total = active + wired + free
            if total > 0:
                table.add_row("Active Memory", _fmt_bytes(active))
                table.add_row("Wired Memory", _fmt_bytes(wired))
                table.add_row("Free Memory", _fmt_bytes(free))
                table.add_row("Total (approx)", _fmt_bytes(total))

    def _populate_storage(self):
        table = self.query_one("#storage-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("Filesystem")
        table.add_column("Size")
        table.add_column("Used")
        table.add_column("Avail")
        table.add_column("Use%")
        table.add_column("Mounted")

        rc, out, _ = run_command("df -h /", timeout=5)
        if rc == 0:
            lines = out.strip().split("\n")
            if len(lines) > 1:
                parts = lines[1].split()
                if len(parts) >= 6:
                    table.add_row(parts[0], parts[1], parts[2], parts[3], parts[4], " ".join(parts[5:]))

    def action_refresh(self):
        self.load_data()

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "refresh-sys":
            self.load_data()


def _fmt_bytes(b):
    for unit in ("B", "K", "M", "G", "T"):
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} P"
