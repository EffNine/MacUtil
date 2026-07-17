"""Security settings screen."""

from textual.app import ComposeResult
from textual.containers import ScrollableContainer
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, DataTable
from textual import on
from utils.system_calls import run_command


class SecurityScreen(Screen):
    """Display macOS security settings."""

    BINDINGS = [("r", "refresh", "Refresh")]

    def compose(self):
        yield Header()
        yield ScrollableContainer(
            Static("Security Settings", classes="section-title"),
            DataTable(id="sec-table", show_cursor=False),
            Button("Refresh", id="sec-refresh", variant="primary"),
        )
        yield Footer()

    def on_mount(self):
        self._load_security()

    def _load_security(self):
        table = self.query_one("#sec-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("Setting")
        table.add_column("Status")

        # FileVault
        rc, out, _ = run_command("fdesetup status", timeout=10)
        if rc == 0:
            table.add_row("FileVault", out.strip())
        else:
            table.add_row("FileVault", "N/A (requires admin)")

        # Firewall
        rc, out, _ = run_command(
            "defaults read /Library/Preferences/com.apple.alf globalstate",
            timeout=5,
        )
        if rc == 0:
            state = out.strip()
            if state == "1":
                table.add_row("Firewall", "Enabled")
            elif state == "0":
                table.add_row("Firewall", "Disabled")
            else:
                table.add_row("Firewall", state)
        else:
            table.add_row("Firewall", "N/A")

        # Gatekeeper
        rc, out, _ = run_command("spctl --status", timeout=5)
        if rc == 0:
            table.add_row("Gatekeeper", out.strip())
        else:
            table.add_row("Gatekeeper", "N/A")

        # SIP
        rc, out, _ = run_command("csrutil status", timeout=10)
        if rc == 0:
            table.add_row("SIP (System Integrity)", out.strip())
        else:
            table.add_row("SIP (System Integrity)", "N/A")

        # SSH / Remote Login
        rc, out, _ = run_command("systemsetup -getremotelogin", timeout=10)
        if rc == 0:
            table.add_row("Remote Login", out.strip())
        else:
            table.add_row("Remote Login", "N/A")

    def action_refresh(self):
        self._load_security()

    @on(Button.Pressed, "#sec-refresh")
    def _on_refresh(self):
        self._load_security()
