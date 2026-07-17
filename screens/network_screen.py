"""Network interfaces and status screen."""

import re
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, DataTable, RichLog
from textual import on
from utils.system_calls import run_command


class NetworkScreen(Screen):
    """Display network interfaces, Wi-Fi, and proxy settings."""

    BINDINGS = [("r", "refresh", "Refresh")]

    def compose(self):
        yield Header()
        yield ScrollableContainer(
            Static("Network Interfaces", classes="section-title"),
            DataTable(id="net-table"),
            Static("Wi-Fi Details", classes="section-title"),
            DataTable(id="wifi-table", show_cursor=False),
            Static("Proxy Settings", classes="section-title"),
            DataTable(id="proxy-table", show_cursor=False),
            Horizontal(
                Button("Refresh", id="net-refresh", variant="primary"),
                classes="button-row",
            ),
            RichLog(id="net-output", highlight=True, markup=True),
        )
        yield Footer()

    def on_mount(self):
        self._load_all()

    def _load_all(self):
        self._load_interfaces()
        self._load_wifi()
        self._load_proxies()

    def _load_interfaces(self):
        table = self.query_one("#net-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("Interface")
        table.add_column("Hardware Port")
        table.add_column("IP Address")
        table.add_column("Status")

        # Get hardware ports
        rc, out, _ = run_command("networksetup -listallhardwareports", timeout=10)
        if rc != 0:
            self._log("Failed to list network hardware")
            return

        ports = []
        current_port = None
        current_device = None
        for line in out.split("\n"):
            if line.startswith("Hardware Port:"):
                current_port = line.split(":", 1)[1].strip()
            elif line.startswith("Device:"):
                current_device = line.split(":", 1)[1].strip()
                if current_port and current_device:
                    ports.append((current_port, current_device))
                    current_port = None
                    current_device = None

        for port, device in ports:
            ip = self._get_ip(device)
            status = self._get_iface_status(device)
            table.add_row(device, port, ip, status)

    def _get_ip(self, iface):
        rc, out, _ = run_command(f"ifconfig {iface}", timeout=5)
        if rc == 0:
            m = re.search(r"inet (\S+)", out)
            if m:
                return m.group(1)
        return "N/A"

    def _get_iface_status(self, iface):
        rc, out, _ = run_command(f"ifconfig {iface}", timeout=5)
        if rc == 0:
            if "status: active" in out:
                return "Active"
            elif "status: inactive" in out:
                return "Inactive"
        return "Unknown"

    def _load_wifi(self):
        table = self.query_one("#wifi-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("Property")
        table.add_column("Value")

        # Find Wi-Fi interface
        rc, out, _ = run_command("networksetup -listallhardwareports", timeout=10)
        wifi_iface = None
        if rc == 0:
            lines = out.split("\n")
            for i, line in enumerate(lines):
                if "Wi-Fi" in line or "AirPort" in line:
                    for j in range(i, min(i + 3, len(lines))):
                        if lines[j].startswith("Device:"):
                            wifi_iface = lines[j].split(":", 1)[1].strip()
                            break

        if wifi_iface:
            rc2, out2, _ = run_command(f"networksetup -getairportnetwork {wifi_iface}", timeout=5)
            if rc2 == 0:
                m = re.search(r"Current Wi-Fi Network: (.+)", out2)
                if m:
                    table.add_row("SSID", m.group(1).strip())
                else:
                    table.add_row("SSID", out2.strip())
            else:
                table.add_row("Wi-Fi", "Not connected or unavailable")
        else:
            table.add_row("Wi-Fi", "No Wi-Fi hardware found")

    def _load_proxies(self):
        table = self.query_one("#proxy-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("Service")
        table.add_column("HTTP Proxy")
        table.add_column("HTTPS Proxy")
        table.add_column("SOCKS")

        rc, out, _ = run_command("networksetup -listallnetworkservices", timeout=10)
        if rc != 0:
            return
        services = [s.strip() for s in out.split("\n") if s.strip() and not s.startswith("An asterisk")]
        for svc in services[:5]:  # limit to 5 services
            http = self._get_proxy_for(svc, "webproxy")
            https = self._get_proxy_for(svc, "securewebproxy")
            socks = self._get_proxy_for(svc, "socksfirewallproxy")
            table.add_row(svc, http, https, socks)

    def _get_proxy_for(self, service, proxy_type):
        rc, out, _ = run_command(f"networksetup -get{proxy_type} '{service}'", timeout=5)
        if rc == 0 and "Enabled: Yes" in out:
            m = re.search(r"Server:\s*(\S+)", out)
            port = re.search(r"Port:\s*(\d+)", out)
            if m:
                return f"{m.group(1)}:{port.group(1) if port else '80'}"
        return "Disabled"

    def action_refresh(self):
        self._load_all()

    def _log(self, msg):
        log = self.query_one("#net-output", RichLog)
        log.write(msg)

    @on(Button.Pressed, "#net-refresh")
    def _on_refresh(self):
        self._load_all()
