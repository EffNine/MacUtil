"""Launchd services management panel."""

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.widgets import Button, DataTable, RichLog, Static
from rich.text import Text

from screens.base_panel import BasePanel
from screens.confirm_dialog import ConfirmDialog
from utils.helpers import format_error, reset_table, selected_row
from utils.system_calls import run_command


class ServicesPanel(BasePanel):
    """List and manage launchd services."""

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static("Services (launchd)", classes="section-title"),
            DataTable(id="svc-table", cursor_type="row"),
            Horizontal(
                Button("Start", id="svc-start", variant="default"),
                Button("Stop", id="svc-stop", variant="warning"),
                Button("Refresh", id="svc-refresh", variant="primary"),
                classes="button-row",
            ),
            RichLog(id="svc-output", highlight=True, markup=True),
        )


    def load(self) -> None:
        self.set_busy(True, "Loading services...")
        self._fetch_services()

    @work(thread=True, exclusive=True, group="services")
    def _fetch_services(self) -> None:
        rc, out, err = run_command(["launchctl", "list"], timeout=10)
        if rc != 0:
            self.app.call_from_thread(self._apply_services, None, format_error(rc, out, err))
            return
        rows = []
        for line in out.strip().split("\n"):
            parts = line.strip().split()
            if len(parts) >= 3 and parts[0] != "PID":
                pid = parts[0] if parts[0] != "-" else "—"
                label = parts[2]
                status_str = "Running" if pid != "—" else "Stopped"
                rows.append((pid, status_str, label))
        self.app.call_from_thread(self._apply_services, rows, None)

    def _apply_services(self, rows, error: str | None) -> None:
        table = reset_table(
            self.query_one("#svc-table", DataTable),
            "PID",
            "Status",
            "Label",
            cursor_type="row",
        )
        if error:
            self._log(error)
            table.add_row("—", "Error", error)
        elif not rows:
            table.add_row("—", "—", "No services found")
        else:
            for pid, status, label in rows:
                style = "green" if status == "Running" else "red"
                table.add_row(pid, Text(status, style=style), label)
        self.set_busy(False)
        self._loaded_once = True

    def _get_selected_label(self):
        row = selected_row(self.query_one("#svc-table", DataTable))
        if not row or len(row) < 3:
            return None
        status = str(row[1])
        label = str(row[2])
        if status in ("Error", "—") or label in ("—", "No services found") or label.startswith("Command not found"):
            return None
        return label

    @on(Button.Pressed, "#svc-refresh")
    def _on_refresh(self) -> None:
        self.load()

    @on(Button.Pressed, "#svc-start")
    def _on_start(self) -> None:
        label = self._get_selected_label()
        if not label:
            self._log("No service selected")
            return
        self.set_busy(True, f"Starting {label}...")
        self._run_svc_action(["launchctl", "start", label], f"Started {label}", "Failed to start")

    @on(Button.Pressed, "#svc-stop")
    def _on_stop(self) -> None:
        label = self._get_selected_label()
        if not label:
            self._log("No service selected")
            return

        def _confirmed(ok: bool) -> None:
            if not ok:
                return
            self.set_busy(True, f"Stopping {label}...")
            self._run_svc_action(
                ["launchctl", "stop", label], f"Stopped {label}", "Failed to stop"
            )

        self.app.push_screen(
            ConfirmDialog(f"Stop service {label}?", title="Stop Service", confirm_label="Stop"),
            _confirmed,
        )

    @work(thread=True, exclusive=True, group="svc-action")
    def _run_svc_action(self, cmd, success_msg, fail_prefix) -> None:
        rc, out, err = run_command(cmd, timeout=10)

        def _done() -> None:
            if rc == 0:
                self._log(success_msg)
                self.notify_ok(success_msg)
            else:
                msg = f"{fail_prefix}: {format_error(rc, out, err)}"
                self._log(msg)
                self.notify_err(fail_prefix)
            self.set_busy(False)
            self.load()

        self.app.call_from_thread(_done)


# Backward-compatible alias
ServicesScreen = ServicesPanel
