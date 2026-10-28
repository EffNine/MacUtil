"""Security settings panel."""

from textual import on, work
from textual.app import ComposeResult
from textual.containers import ScrollableContainer
from textual.widgets import Button, DataTable, Static
from rich.text import Text

from screens.base_panel import BasePanel
from utils.helpers import format_error, reset_table
from utils.system_calls import run_command


def _status_style(setting: str, status: str) -> Text:
    """Color security values for quick scanning.

    Green  = desired/confirmed good state
    Red    = desired/confirmed bad state
    Yellow = ambiguous (known setting, unknown status)
    Dim    = command failed or not available
    """
    lower = status.lower().strip()
    if "command not found" in lower or "n/a" in lower or "failed" in lower:
        return Text(status, style="dim")

    good_tokens = ("on", "enabled", "filevault is on", "assessments enabled", "enabled.")
    bad_tokens = ("off", "disabled", "filevault is off", "assessments disabled")

    is_good = any(tok in lower for tok in good_tokens) and "disabled" not in lower
    is_bad = any(tok in lower for tok in bad_tokens)

    if setting == "Remote Login":
        # For Remote Login, "off"/"disabled" is the safe/desired state
        if "off" in lower or "disabled" in lower:
            return Text(status, style="green")
        if is_good:
            return Text(status, style="yellow")  # unexpectedly on
        if is_bad:
            return Text(status, style="green")
        return Text(status, style="dim")

    if is_good:
        return Text(status, style="green")
    if is_bad:
        return Text(status, style="red")
    # Unknown/unparsed status — dim rather than mislead
    return Text(status, style="dim")


class SecurityPanel(BasePanel):
    """Display macOS security settings."""

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static("Security Settings", classes="section-title"),
            Static("Loading…", id="panel-status", classes="panel-status"),
            DataTable(id="sec-table", show_cursor=False),
            Button("Refresh", id="sec-refresh", variant="primary"),
        )

    def load(self) -> None:
        self.set_busy(True, "Loading security settings…")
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

    def _apply_security(self, rows: list[tuple[str, str]]) -> None:
        table = reset_table(self.query_one("#sec-table", DataTable), "Setting", "Status")
        for setting, status in rows:
            table.add_row(setting, _status_style(setting, status))
        self.set_busy(False)
        self._loaded_once = True

    @on(Button.Pressed, "#sec-refresh")
    def _on_refresh(self) -> None:
        self.load()


# Backward-compatible alias
SecurityScreen = SecurityPanel
