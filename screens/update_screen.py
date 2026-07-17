"""Software update screen."""

import re
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, DataTable, RichLog
from textual import on
from utils.system_calls import run_command


class UpdateScreen(Screen):
    """Check and install macOS software updates."""

    BINDINGS = [("r", "refresh", "Refresh")]

    def compose(self):
        yield Header()
        yield ScrollableContainer(
            Static("Software Updates", classes="section-title"),
            DataTable(id="update-table"),
            Horizontal(
                Button("Check Again", id="update-check", variant="primary"),
                Button("Install All", id="update-install-all", variant="warning"),
                Button("Install Selected", id="update-install-sel", variant="default"),
                classes="button-row",
            ),
            RichLog(id="update-output", highlight=True, markup=True),
        )
        yield Footer()

    def on_mount(self):
        self._check_updates()

    def _check_updates(self):
        table = self.query_one("#update-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("Name")
        table.add_column("Version")
        table.add_column("Size")

        self._log("Checking for updates...")
        rc, out, err = run_command("softwareupdate -l", timeout=60)
        if rc != 0:
            self._log(f"Check failed: {err or out}")
            return

        found = False
        for line in out.split("\n"):
            m = re.match(r"\s*\*\s*(.*?)\s+\(([^)]+)\)", line)
            if m:
                name = m.group(1).strip()
                version = m.group(2).strip()
                table.add_row(name, version, "")
                found = True
            elif "recommended" in line.lower() or "Label:" in line:
                m2 = re.match(r"\s*Label:\s*(.+?)\s+\(([^)]+)\)", line)
                if m2:
                    table.add_row(m2.group(1).strip(), m2.group(2).strip(), "")
                    found = True

        if not found:
            self._log("No updates available, or check failed to parse results")
            table.add_row("No updates available", "", "")

    def _get_selected_label(self):
        table = self.query_one("#update-table", DataTable)
        if table.cursor_type == "row" and table.cursor_row is not None:
            row = table.get_row_at(table.cursor_row)
            if row:
                return str(row[0])
        return None

    def action_refresh(self):
        self._check_updates()

    def _log(self, msg):
        log = self.query_one("#update-output", RichLog)
        log.write(msg)

    @on(Button.Pressed, "#update-check")
    def _on_check(self):
        self._check_updates()

    @on(Button.Pressed, "#update-install-all")
    def _on_install_all(self):
        self._log("Installing all updates (this may take a while)...")
        rc, out, err = run_command("softwareupdate -i -a", timeout=300)
        if rc == 0:
            self._log("All updates installed successfully")
        else:
            self._log(f"Installation output: {out or err}")

    @on(Button.Pressed, "#update-install-sel")
    def _on_install_selected(self):
        label = self._get_selected_label()
        if not label:
            self._log("No update selected")
            return
        self._log(f"Installing {label}...")
        rc, out, err = run_command(f"softwareupdate -i '{label}'", timeout=300)
        if rc == 0:
            self._log(f"Installed {label}")
        else:
            self._log(f"Install output: {out or err}")
