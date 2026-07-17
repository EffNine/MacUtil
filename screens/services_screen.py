"""Launchd services management screen."""

import re
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, DataTable, RichLog
from textual import on
from utils.system_calls import run_command


class ServicesScreen(Screen):
    """List and manage launchd services."""

    BINDINGS = [("r", "refresh", "Refresh")]

    def compose(self):
        yield Header()
        yield ScrollableContainer(
            Static("Services (launchd)", classes="section-title"),
            DataTable(id="svc-table"),
            Horizontal(
                Button("Start", id="svc-start", variant="default"),
                Button("Stop", id="svc-stop", variant="warning"),
                Button("Refresh", id="svc-refresh", variant="primary"),
                classes="button-row",
            ),
            RichLog(id="svc-output", highlight=True, markup=True),
        )
        yield Footer()

    def on_mount(self):
        self._load_services()

    def _load_services(self):
        table = self.query_one("#svc-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("PID")
        table.add_column("Status")
        table.add_column("Label")

        rc, out, _ = run_command("launchctl list", timeout=10)
        if rc != 0:
            self._log("Failed to list services")
            return

        for line in out.strip().split("\n"):
            parts = line.strip().split()
            if len(parts) >= 3:
                pid = parts[0] if parts[0] != "-" else "—"
                status = parts[1] if parts[1] != "-" else "0"
                label = parts[2]
                status_str = "Running" if pid != "—" else "Stopped"
                table.add_row(pid, status_str, label)

    def _get_selected_label(self):
        table = self.query_one("#svc-table", DataTable)
        if table.cursor_type == "row" and table.cursor_row is not None:
            row = table.get_row_at(table.cursor_row)
            if row:
                return str(row[2])
        return None

    def action_refresh(self):
        self._load_services()

    def _log(self, msg):
        log = self.query_one("#svc-output", RichLog)
        log.write(msg)

    @on(Button.Pressed, "#svc-refresh")
    def _on_refresh(self):
        self._load_services()

    @on(Button.Pressed, "#svc-start")
    def _on_start(self):
        label = self._get_selected_label()
        if not label:
            self._log("No service selected")
            return
        rc, out, err = run_command(f"launchctl start {label}", timeout=10)
        if rc == 0:
            self._log(f"Started {label}")
        else:
            self._log(f"Failed to start {label}: {err or out}")
        self._load_services()

    @on(Button.Pressed, "#svc-stop")
    def _on_stop(self):
        label = self._get_selected_label()
        if not label:
            self._log("No service selected")
            return
        rc, out, err = run_command(f"launchctl stop {label}", timeout=10)
        if rc == 0:
            self._log(f"Stopped {label}")
        else:
            self._log(f"Failed to stop {label}: {err or out}")
        self._load_services()
