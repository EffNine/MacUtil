"""System information panel."""

import platform

from textual import on, work
from textual.app import ComposeResult
from textual.containers import ScrollableContainer
from textual.widgets import Button, DataTable, Static

from screens.base_panel import BasePanel
from utils.helpers import format_error, reset_table
from utils.parser import parse_df_output, parse_vm_stat
from utils.system_calls import run_command


class SystemPanel(BasePanel):
    """Display macOS system information."""

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static("System Information", classes="section-title"),
            Static("Loading…", id="panel-status", classes="panel-status"),
            DataTable(id="sys-info-table", show_cursor=False),
            Static("CPU & Memory", classes="section-title"),
            DataTable(id="cpu-mem-table", show_cursor=False),
            Static("Storage", classes="section-title"),
            DataTable(id="storage-table", show_cursor=False),
            Button("Refresh", id="refresh-sys", variant="primary"),
        )


    def load(self) -> None:
        self.set_busy(True, "Loading system info…")
        self._fetch_system()

    @work(thread=True, exclusive=True, group="system")
    def _fetch_system(self) -> None:
        data = {
            "hostname": platform.node(),
            "mac_ver": "N/A",
            "mac_ver_err": None,
            "hardware": [],
            "hardware_err": None,
            "uptime": None,
            "battery": "N/A (Desktop)",
            "loadavg": None,
            "loadavg_err": None,
            "memory_rows": [],
            "memory_err": None,
            "storage": None,
            "storage_err": None,
        }

        rc, out, err = run_command(["system_profiler", "SPSoftwareDataType"], timeout=10)
        if rc == 0:
            for line in out.split("\n"):
                if "System Version:" in line:
                    data["mac_ver"] = line.split(":", 1)[1].strip()
                    break
        else:
            data["mac_ver_err"] = format_error(rc, out, err)

        rc, out, err = run_command(["system_profiler", "SPHardwareDataType"], timeout=10)
        if rc == 0:
            for line in out.split("\n"):
                for key, label in (
                    ("Model Name:", "Model"),
                    ("Processor Name:", "Processor"),
                    ("Processor Speed:", "Processor Speed"),
                    ("Number of Cores:", "Cores"),
                    ("Memory:", "RAM"),
                    ("Serial Number", "Serial"),
                ):
                    if key in line:
                        data["hardware"].append((label, line.split(":", 1)[1].strip()))
                        break
        else:
            data["hardware_err"] = format_error(rc, out, err)

        rc, out, err = run_command(["uptime"], timeout=5)
        if rc == 0:
            data["uptime"] = out.strip()
        elif err:
            data["uptime"] = format_error(rc, out, err)

        rc, out, err = run_command(["pmset", "-g", "batt"], timeout=5)
        if rc == 0 and "drawing" in out.lower():
            for line in out.split("\n"):
                if "InternalBattery" in line or "drawing" in line.lower():
                    data["battery"] = line.strip()
                    break
        elif rc is None:
            data["battery"] = format_error(rc, out, err)

        rc, out, err = run_command(["sysctl", "-n", "vm.loadavg"], timeout=5)
        if rc == 0:
            data["loadavg"] = out.strip()
        else:
            data["loadavg_err"] = format_error(rc, out, err)

        rc, out, err = run_command(["vm_stat"], timeout=5)
        if rc == 0:
            page_size = 16384
            rc_ps, out_ps, _ = run_command(["sysctl", "-n", "hw.pagesize"], timeout=5)
            if rc_ps == 0:
                try:
                    page_size = int(out_ps.strip())
                except ValueError:
                    pass
            pages = parse_vm_stat(out)
            active = pages.get("Pages active", 0) * page_size
            wired = pages.get("Pages wired down", 0) * page_size
            free = pages.get("Pages free", 0) * page_size
            compressed = pages.get("Pages stored in compressor", 0) * page_size
            inactive = pages.get("Pages inactive", 0) * page_size
            total = active + wired + free + compressed + inactive
            if total > 0:
                data["memory_rows"] = [
                    ("Active Memory", _fmt_bytes(active)),
                    ("Wired Memory", _fmt_bytes(wired)),
                    ("Inactive Memory", _fmt_bytes(inactive)),
                    ("Compressed", _fmt_bytes(compressed)),
                    ("Free Memory", _fmt_bytes(free)),
                    ("Total (approx)", _fmt_bytes(total)),
                ]
        else:
            data["memory_err"] = format_error(rc, out, err)

        rc, out, err = run_command(["df", "-h", "/"], timeout=5)
        if rc == 0:
            rows = parse_df_output(out)
            data["storage"] = rows[0] if rows else None
        else:
            data["storage_err"] = format_error(rc, out, err)

        self.app.call_from_thread(self._apply_system, data)

    def _apply_system(self, data: dict) -> None:
        info = reset_table(self.query_one("#sys-info-table", DataTable), "Property", "Value")
        info.add_row("Hostname", data["hostname"])
        info.add_row("macOS Version", data["mac_ver"])
        if data["mac_ver_err"] and data["mac_ver"] == "N/A":
            info.add_row("Software probe", data["mac_ver_err"])
        for label, value in data["hardware"]:
            info.add_row(label, value)
        if data["hardware_err"] and not data["hardware"]:
            info.add_row("Hardware", data["hardware_err"])
        if data["uptime"]:
            info.add_row("Uptime", data["uptime"])
        info.add_row("Battery", data["battery"])

        cpu = reset_table(self.query_one("#cpu-mem-table", DataTable), "Metric", "Value")
        if data["loadavg"]:
            cpu.add_row("Load Average", data["loadavg"])
        elif data["loadavg_err"]:
            cpu.add_row("Load Average", data["loadavg_err"])
        for label, value in data["memory_rows"]:
            cpu.add_row(label, value)
        if data["memory_err"] and not data["memory_rows"]:
            cpu.add_row("Memory", data["memory_err"])
        if cpu.row_count == 0:
            cpu.add_row("Status", "No CPU/memory data available")

        storage = reset_table(
            self.query_one("#storage-table", DataTable),
            "Filesystem",
            "Size",
            "Used",
            "Avail",
            "Use%",
            "Mounted",
        )
        row = data["storage"]
        if row:
            storage.add_row(
                row["filesystem"],
                row["size"],
                row["used"],
                row["avail"],
                row["use_percent"],
                row["mounted_on"],
            )
        elif data["storage_err"]:
            storage.add_row(data["storage_err"], "", "", "", "", "")
        else:
            storage.add_row("No storage data", "", "", "", "", "")

        self.set_busy(False)
        self._loaded_once = True
        self.focus_table("sys-info-table")

    @on(Button.Pressed, "#refresh-sys")
    def _on_refresh(self) -> None:
        self.load()


def _fmt_bytes(b: float) -> str:
    for unit in ("B", "K", "M", "G", "T"):
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} P"


# Backward-compatible alias
SystemScreen = SystemPanel
