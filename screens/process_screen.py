"""Process list and management panel."""

import os
import signal

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, DataTable, Input, RichLog, Static

from screens.base_panel import BasePanel
from screens.confirm_dialog import ConfirmDialog, SignalDialog
from utils.helpers import format_error, reset_table, selected_row
from utils.parser import parse_ps_output
from utils.system_calls import run_command


class ProcessPanel(BasePanel):
    """List, search, and manage processes."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._all_records: list[dict] = []
        self._filter_timer = None

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Static("Processes", classes="section-title")
            yield Static("Loading…", id="panel-status", classes="panel-status")
            yield Horizontal(
                Input(placeholder="Filter by name, user, or PID…  (/)", id="proc-search"),
                classes="filter-row",
            )
            yield Horizontal(
                Button("Kill (TERM)", id="proc-kill", variant="warning"),
                Button("Force Kill (KILL)", id="proc-forcekill", variant="error"),
                Button("Custom Signal", id="proc-signal", variant="default"),
                Button("Refresh", id="proc-refresh", variant="primary"),
                classes="button-row",
            )
            yield DataTable(id="proc-table", cursor_type="row")
            yield RichLog(id="proc-output", highlight=True, markup=True)

    def load(self) -> None:
        self.set_busy(True, "Loading processes…")
        self._fetch_processes()

    @work(thread=True, exclusive=True, group="process")
    def _fetch_processes(self) -> None:
        try:
            # Use -axo (not -eo/-r): on BSD personalities -e means "show environment"
            # and pollutes the command column / collapses the process list.
            rc, out, err = run_command(
                ["ps", "-axo", "pid,user,%cpu,%mem,comm"], timeout=10
            )
            if rc != 0:
                self.app.call_from_thread(
                    self._apply_processes, None, format_error(rc, out, err)
                )
                return
            records = parse_ps_output(out)

            def _cpu(rec):
                try:
                    return float(rec.get("%CPU", 0))
                except ValueError:
                    return 0.0

            records.sort(key=_cpu, reverse=True)
            self.app.call_from_thread(self._apply_processes, records, None)
        except Exception as exc:
            self.app.call_from_thread(self._apply_processes, None, str(exc))

    def _apply_processes(self, records, error: str | None) -> None:
        if error:
            self._all_records = []
            self._render_table([], error)
            self.set_busy(False)
            self.set_status(error, error=True)
            self._loaded_once = True
            return

        self._all_records = records or []
        term = ""
        try:
            term = self.query_one("#proc-search", Input).value.strip()
        except Exception:
            pass
        filtered = self._filter_records(term)
        self._render_table(filtered, None)
        count = len(filtered)
        total = len(self._all_records)
        suffix = f" · showing {count}/{total}" if term else f" · {total} processes"
        self.set_busy(False)
        stamp = self.query_one("#panel-status", Static)
        # set_busy already set "Updated HH:MM:SS"; enrich it
        current = str(stamp.content)
        if current.startswith("Updated"):
            self.set_status(f"{current}{suffix}")
        self._loaded_once = True
        self.focus_table("proc-table")

    def _filter_records(self, term: str) -> list[dict]:
        if not term:
            return list(self._all_records)
        needle = term.lower()
        return [
            r
            for r in self._all_records
            if needle in r["COMMAND"].lower()
            or needle in r["PID"]
            or needle in r["USER"].lower()
        ]

    def _render_table(self, records: list[dict], error: str | None) -> None:
        table = reset_table(
            self.query_one("#proc-table", DataTable),
            ("PID", {"width": 8}),
            ("User", {"width": 12}),
            ("CPU%", {"width": 8}),
            ("MEM%", {"width": 8}),
            "Command",
            cursor_type="row",
        )
        if error:
            self._log(error)
            table.add_row("—", "—", "—", "—", error)
        elif not records:
            table.add_row("—", "—", "—", "—", "No matching processes")
        else:
            for r in records:
                table.add_row(r["PID"], r["USER"], r["%CPU"], r["%MEM"], r["COMMAND"])

    def _get_selected_pid(self):
        row = selected_row(self.query_one("#proc-table", DataTable))
        if not row:
            return None
        try:
            return int(str(row[0]))
        except ValueError:
            return None

    def _send_signal(self, pid: int, sig: int, label: str) -> None:
        try:
            os.kill(pid, sig)
            msg = f"Sent {label} to PID {pid}"
            self._log(msg)
            self.notify_ok(msg)
            self.load()
        except ProcessLookupError:
            self._log(f"PID {pid} not found")
            self.notify_err(f"PID {pid} not found")
        except PermissionError:
            self._log(f"Permission denied to signal PID {pid}")
            self.notify_err("Permission denied")

    def _apply_filter(self) -> None:
        if self._busy:
            return
        term = ""
        try:
            term = self.query_one("#proc-search", Input).value.strip()
        except Exception:
            return
        filtered = self._filter_records(term)
        self._render_table(filtered, None)
        total = len(self._all_records)
        if term:
            self.set_status(f"Filter “{term}” · {len(filtered)}/{total}")
        else:
            self.set_status(f"{total} processes")

    @on(Input.Changed, "#proc-search")
    def _on_search_changed(self) -> None:
        if self._filter_timer is not None:
            self._filter_timer.stop()
        self._filter_timer = self.set_timer(0.15, self._apply_filter)

    @on(Input.Submitted, "#proc-search")
    def _on_search(self) -> None:
        self._apply_filter()

    @on(Button.Pressed, "#proc-refresh")
    def _on_refresh(self) -> None:
        self.load()

    @on(Button.Pressed, "#proc-kill")
    def _on_kill(self) -> None:
        pid = self._get_selected_pid()
        if pid is None:
            self._log("No process selected")
            self.notify_err("Select a process first")
            return

        def _confirmed(ok: bool) -> None:
            if ok:
                self._send_signal(pid, signal.SIGTERM, "SIGTERM")

        self.app.push_screen(
            ConfirmDialog(
                f"Send SIGTERM to PID {pid}?",
                title="Kill Process",
                confirm_label="Send TERM",
            ),
            _confirmed,
        )

    @on(Button.Pressed, "#proc-forcekill")
    def _on_forcekill(self) -> None:
        pid = self._get_selected_pid()
        if pid is None:
            self._log("No process selected")
            self.notify_err("Select a process first")
            return

        def _confirmed(ok: bool) -> None:
            if ok:
                self._send_signal(pid, signal.SIGKILL, "SIGKILL")

        self.app.push_screen(
            ConfirmDialog(
                f"Force kill PID {pid} with SIGKILL?",
                title="Force Kill",
                confirm_label="Force Kill",
            ),
            _confirmed,
        )

    @on(Button.Pressed, "#proc-signal")
    def _on_signal(self) -> None:
        pid = self._get_selected_pid()
        if pid is None:
            self._log("No process selected")
            self.notify_err("Select a process first")
            return

        def _picked(sig: int | None) -> None:
            if sig is None:
                return
            self._send_signal(pid, sig, f"signal {sig}")

        self.app.push_screen(SignalDialog(), _picked)


# Backward-compatible alias
ProcessScreen = ProcessPanel
