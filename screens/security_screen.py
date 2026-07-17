"""Security settings panel."""

from textual import on, work
from textual.app import ComposeResult
from textual.containers import ScrollableContainer
from textual.widgets import Button, DataTable, Static

from screens.base_panel import BasePanel
from utils.helpers import format_error, reset_table
from utils.system_calls import run_command


class SecurityPanel(BasePanel):
    """Display macOS security settings."""

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static("Security Settings", classes="section-title"),
            DataTable(id="sec-table", show_cursor=False),
            Button("Refresh", id="sec-refresh", variant="primary"),
        )

    def on_mount(self) -> None:
        self.ensure_loaded()

    def load(self) -> None:
        self.set_busy(True)
        self._fetch_security()

    @work(thread=True, exclusive=True, group="security")
    def _fetch_security(self) -> None:
        rows = []

        rc, out, err = run_command(["fdesetup", "status"], timeout=10)
        rows.append(("FileVault", out.strip() if rc == 0 else format_error(rc, out, err) or "N/A"))

        rc, out, err = run_command(
            ["defaults", "read", "/Library/Preferences/com.apple.alf", "globalstate"],
            timeout=5,
        )
        if rc == 0:
            state = out.strip()
            if state == "1":
                rows.append(("Firewall", "Enabled"))
            elif state == "0":
                rows.append(("Firewall", "Disabled"))
            else:
                rows.append(("Firewall", state))
        else:
            rows.append(("Firewall", format_error(rc, out, err) or "N/A"))

        rc, out, err = run_command(["spctl", "--status"], timeout=5)
        rows.append(("Gatekeeper", out.strip() if rc == 0 else format_error(rc, out, err) or "N/A"))

        rc, out, err = run_command(["csrutil", "status"], timeout=10)
        rows.append(
            ("SIP (System Integrity)", out.strip() if rc == 0 else format_error(rc, out, err) or "N/A")
        )

        rc, out, err = run_command(["systemsetup", "-getremotelogin"], timeout=10)
        rows.append(
            ("Remote Login", out.strip() if rc == 0 else format_error(rc, out, err) or "N/A")
        )

        self.app.call_from_thread(self._apply_security, rows)

    def _apply_security(self, rows) -> None:
        table = reset_table(self.query_one("#sec-table", DataTable), "Setting", "Status")
        for setting, status in rows:
            table.add_row(setting, status)
        self.set_busy(False)
        self._loaded_once = True

    @on(Button.Pressed, "#sec-refresh")
    def _on_refresh(self) -> None:
        self.load()


# Backward-compatible alias
SecurityScreen = SecurityPanel
