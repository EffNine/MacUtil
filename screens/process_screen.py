"""Process list and management screen."""

import os
import signal
import re
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, ScrollableContainer
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, DataTable, Input, RichLog, Label
from textual import on
from utils.system_calls import run_command


class ProcessScreen(Screen):
    """List, search, and manage processes."""

    BINDINGS = [("r", "refresh", "Refresh")]

    def compose(self):
        yield Header()
        yield ScrollableContainer(
            Static("Processes", classes="section-title"),
            Horizontal(
                Input(placeholder="Search by name or PID...", id="proc-search"),
                Button("Kill (TERM)", id="proc-kill", variant="warning"),
                Button("Force Kill (KILL)", id="proc-forcekill", variant="error"),
                Button("Custom Signal", id="proc-signal", variant="default"),
                Button("Refresh", id="proc-refresh", variant="primary"),
                classes="button-row",
            ),
            DataTable(id="proc-table"),
            RichLog(id="proc-output", highlight=True, markup=True),
        )
        yield Footer()

    def on_mount(self):
        self._load_processes()

    def _load_processes(self, search_term=None):
        table = self.query_one("#proc-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("PID", width=8)
        table.add_column("User", width=12)
        table.add_column("CPU%", width=8)
        table.add_column("MEM%", width=8)
        table.add_column("Command")

        rc, out, _ = run_command("ps -eo pid,user,%cpu,%mem,comm -r", timeout=10)
        if rc != 0:
            self._log("Failed to list processes")
            return

        lines = out.strip().split("\n")
        for line in lines[1:]:  # skip header
            parts = line.strip().split(maxsplit=4)
            if len(parts) < 5:
                continue
            pid, user, cpu, mem, cmd = parts
            if search_term:
                if search_term not in cmd and search_term not in pid and search_term.lower() not in user.lower():
                    continue
            table.add_row(pid, user, cpu, mem, cmd)

    def _get_selected_pid(self):
        table = self.query_one("#proc-table", DataTable)
        if table.cursor_type == "row" and table.cursor_row is not None:
            row = table.get_row_at(table.cursor_row)
            if row:
                try:
                    return int(row[0])
                except ValueError:
                    pass
        return None

    def action_refresh(self):
        self._load_processes()

    def _log(self, msg):
        log = self.query_one("#proc-output", RichLog)
        log.write(msg)

    @on(Input.Submitted, "#proc-search")
    def _on_search(self, event):
        self._load_processes(search_term=event.value.strip())

    @on(Button.Pressed, "#proc-refresh")
    def _on_refresh(self):
        search = self.query_one("#proc-search", Input)
        self._load_processes(search_term=search.value.strip() or None)

    @on(Button.Pressed, "#proc-kill")
    def _on_kill(self):
        pid = self._get_selected_pid()
        if pid is None:
            self._log("No process selected")
            return
        try:
            os.kill(pid, signal.SIGTERM)
            self._log(f"Sent SIGTERM to PID {pid}")
        except ProcessLookupError:
            self._log(f"PID {pid} not found")
        except PermissionError:
            self._log(f"Permission denied to kill PID {pid}")

    @on(Button.Pressed, "#proc-forcekill")
    def _on_forcekill(self):
        pid = self._get_selected_pid()
        if pid is None:
            self._log("No process selected")
            return
        try:
            os.kill(pid, signal.SIGKILL)
            self._log(f"Sent SIGKILL to PID {pid}")
        except ProcessLookupError:
            self._log(f"PID {pid} not found")
        except PermissionError:
            self._log(f"Permission denied to kill PID {pid}")

    @on(Button.Pressed, "#proc-signal")
    def _on_signal(self):
        pid = self._get_selected_pid()
        if pid is None:
            self._log("No process selected")
            return
        # For simplicity, prompt via log — in real app use a modal
        self._log(f"Available signals: 1(HUP), 2(INT), 3(QUIT), 9(KILL), 15(TERM), 19(STOP), 18(CONT)")
        self._log("Use os.kill(pid, sig) — custom signal input not implemented in TUI; using SIGTERM")
        try:
            os.kill(pid, signal.SIGTERM)
            self._log(f"Sent SIGTERM to PID {pid}")
        except ProcessLookupError:
            self._log(f"PID {pid} not found")
        except PermissionError:
            self._log(f"Permission denied")
