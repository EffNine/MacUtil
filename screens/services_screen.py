"""Launchd services management panel."""

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.widgets import Button, DataTable, Input, RichLog, Static
from rich.text import Text

from screens.base_panel import BasePanel
from screens.confirm_dialog import ConfirmDialog
from utils.helpers import format_error, reset_table, selected_row
from utils.system_calls import run_command


class ServicesPanel(BasePanel):
    """List and manage launchd services."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._all_rows: list[tuple] = []
        self._filter_timer = None

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static("Services (launchd)", classes="section-title"),
            Static("Loading…", id="panel-status", classes="panel-status"),
            Horizontal(
                Input(placeholder="Filter by label or PID…  (/)", id="svc-search"),
                classes="filter-row",
            ),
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
        self.set_busy(True, "Loading services…")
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
        if error:
            self._all_rows = []
            self._render_table([], error)
            self.set_busy(False)
            self.set_status(error, error=True)
            self._loaded_once = True
            return

        self._all_rows = rows or []
        term = ""
        try:
            term = self.query_one("#svc-search", Input).value.strip()
        except Exception:
            pass
        filtered = self._filter_rows(term)
        self._render_table(filtered, None)
        self.set_busy(False)
        total = len(self._all_rows)
        running = sum(1 for r in self._all_rows if r[1] == "Running")
        if term:
            self.set_status(f"Filter “{term}” · {len(filtered)}/{total} · {running} running")
        else:
            stamp = str(self.query_one("#panel-status", Static).content)
            if stamp.startswith("Updated"):
                self.set_status(f"{stamp} · {total} services · {running} running")
        self._loaded_once = True
        self.focus_table("svc-table")

    def _filter_rows(self, term: str) -> list[tuple]:
        if not term:
            return list(self._all_rows)
        needle = term.lower()
        return [
            row
            for row in self._all_rows
            if needle in str(row[2]).lower() or needle in str(row[0]).lower()
        ]

    def _render_table(self, rows: list[tuple], error: str | None) -> None:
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
            table.add_row("—", "—", "No matching services")
        else:
            for pid, status, label in rows:
                style = "green" if status == "Running" else "dim"
                table.add_row(pid, Text(status, style=style), label)

    def _apply_filter(self) -> None:
        if self._busy:
            return
        term = ""
        try:
            term = self.query_one("#svc-search", Input).value.strip()
        except Exception:
            return
        filtered = self._filter_rows(term)
        self._render_table(filtered, None)
        total = len(self._all_rows)
        if term:
            self.set_status(f"Filter “{term}” · {len(filtered)}/{total}")
        else:
            running = sum(1 for r in self._all_rows if r[1] == "Running")
            self.set_status(f"{total} services · {running} running")

    def _get_selected_label(self):
        row = selected_row(self.query_one("#svc-table", DataTable))
        if not row or len(row) < 3:
            return None
        status = str(row[1])
        label = str(row[2])
        if status in ("Error", "—") or label in ("—", "No matching services", "No services found"):
            return None
        if label.startswith("Command not found"):
            return None
        return label

    @on(Input.Changed, "#svc-search")
    def _on_search_changed(self) -> None:
        if self._filter_timer is not None:
            self._filter_timer.stop()
        self._filter_timer = self.set_timer(0.15, self._apply_filter)

    @on(Input.Submitted, "#svc-search")
    def _on_search(self) -> None:
        self._apply_filter()

    @on(Button.Pressed, "#svc-refresh")
    def _on_refresh(self) -> None:
        self.load()

    @on(Button.Pressed, "#svc-start")
    def _on_start(self) -> None:
        label = self._get_selected_label()
        if not label:
            self._log("No service selected")
            self.notify_err("Select a service first")
            return
        self.set_busy(True, f"Starting {label}…")
        self._run_svc_action(["launchctl", "start", label], f"Started {label}", "Failed to start")

    @on(Button.Pressed, "#svc-stop")
    def _on_stop(self) -> None:
        label = self._get_selected_label()
        if not label:
            self._log("No service selected")
            self.notify_err("Select a service first")
            return

        def _confirmed(ok: bool) -> None:
            if not ok:
                return
            self.set_busy(True, f"Stopping {label}…")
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
