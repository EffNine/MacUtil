"""Network interfaces and status panel."""

import re

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.widgets import Button, DataTable, RichLog, Static
from rich.text import Text

from screens.base_panel import BasePanel
from utils.helpers import format_error, reset_table
from utils.system_calls import run_command


class NetworkPanel(BasePanel):
    """Display network interfaces, Wi-Fi, and proxy settings."""

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static("Network Interfaces", classes="section-title"),
            Static("Loading…", id="panel-status", classes="panel-status"),
            DataTable(id="net-table", cursor_type="row"),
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

    def load(self) -> None:
        self.set_busy(True, "Loading network info…")
        self._fetch_network()

    @work(thread=True, exclusive=True, group="network")
    def _fetch_network(self) -> None:
        data = {"interfaces": [], "iface_err": None, "wifi": [], "proxies": [], "proxy_err": None}

        rc, out, err = run_command(["networksetup", "-listallhardwareports"], timeout=10)
        ports = []
        if rc != 0:
            data["iface_err"] = format_error(rc, out, err)
        else:
            current_port = None
            for line in out.split("\n"):
                if line.startswith("Hardware Port:"):
                    current_port = line.split(":", 1)[1].strip()
                elif line.startswith("Device:") and current_port:
                    device = line.split(":", 1)[1].strip()
                    ports.append((current_port, device))
                    current_port = None

            wifi_iface = None
            for port, device in ports:
                ip, status = self._probe_iface(device)
                data["interfaces"].append((device, port, ip, status))
                if "Wi-Fi" in port or "AirPort" in port:
                    wifi_iface = device

            if wifi_iface:
                rc2, out2, err2 = run_command(
                    ["networksetup", "-getairportnetwork", wifi_iface], timeout=5
                )
                if rc2 == 0:
                    m = re.search(r"Current Wi-Fi Network: (.+)", out2)
                    data["wifi"].append(("SSID", m.group(1).strip() if m else out2.strip()))
                else:
                    data["wifi"].append(("Wi-Fi", format_error(rc2, out2, err2)))
            else:
                data["wifi"].append(("Wi-Fi", "No Wi-Fi hardware found"))

        rc, out, err = run_command(["networksetup", "-listallnetworkservices"], timeout=10)
        if rc != 0:
            data["proxy_err"] = format_error(rc, out, err)
        else:
            services = [
                s.strip()
                for s in out.split("\n")
                if s.strip() and not s.startswith("An asterisk")
            ]
            for svc in services[:5]:
                http = self._get_proxy_for(svc, "webproxy")
                https = self._get_proxy_for(svc, "securewebproxy")
                socks = self._get_proxy_for(svc, "socksfirewallproxy")
                data["proxies"].append((svc, http, https, socks))

        self.app.call_from_thread(self._apply_network, data)

    def _probe_iface(self, iface: str):
        rc, out, _ = run_command(["ifconfig", iface], timeout=5)
        ip = "N/A"
        status = "Unknown"
        if rc == 0:
            m = re.search(r"inet (\S+)", out)
            if m:
                ip = m.group(1)
            if "status: active" in out:
                status = "Active"
            elif "status: inactive" in out:
                status = "Inactive"
        return ip, status

    def _get_proxy_for(self, service: str, proxy_type: str) -> str:
        rc, out, _ = run_command(["networksetup", f"-get{proxy_type}", service], timeout=5)
        if rc == 0 and "Enabled: Yes" in out:
            m = re.search(r"Server:\s*(\S+)", out)
            port = re.search(r"Port:\s*(\d+)", out)
            if m:
                return f"{m.group(1)}:{port.group(1) if port else '80'}"
        return "Disabled"

    def _apply_network(self, data: dict) -> None:
        net = reset_table(
            self.query_one("#net-table", DataTable),
            "Interface",
            "Hardware Port",
            "IP Address",
            "Status",
            cursor_type="row",
        )
        if data["iface_err"]:
            self._log(data["iface_err"])
            net.add_row("—", data["iface_err"], "N/A", "—")
        elif not data["interfaces"]:
            net.add_row("—", "No interfaces found", "N/A", "—")
        else:
            for device, port, ip, status in data["interfaces"]:
                if status == "Active":
                    status_cell = Text(status, style="green")
                elif status == "Inactive":
                    status_cell = Text(status, style="dim")
                else:
                    status_cell = Text(status)
                net.add_row(device, port, ip, status_cell)

        wifi = reset_table(self.query_one("#wifi-table", DataTable), "Property", "Value")
        for prop, value in data["wifi"]:
            wifi.add_row(prop, value)
        if wifi.row_count == 0:
            wifi.add_row("Wi-Fi", "Unavailable")

        proxy = reset_table(
            self.query_one("#proxy-table", DataTable),
            "Service",
            "HTTP Proxy",
            "HTTPS Proxy",
            "SOCKS",
        )
        if data["proxy_err"]:
            proxy.add_row(data["proxy_err"], "", "", "")
        elif not data["proxies"]:
            proxy.add_row("No network services", "", "", "")
        else:
            for row in data["proxies"]:
                proxy.add_row(*row)

        self.set_busy(False)
        active = sum(1 for *_, status in data["interfaces"] if status == "Active")
        stamp = str(self.query_one("#panel-status", Static).content)
        if stamp.startswith("Updated"):
            self.set_status(
                f"{stamp} · {len(data['interfaces'])} interfaces · {active} active"
            )
        self._loaded_once = True
        self.focus_table("net-table")

    @on(Button.Pressed, "#net-refresh")
    def _on_refresh(self) -> None:
        self.load()


# Backward-compatible alias
NetworkScreen = NetworkPanel
