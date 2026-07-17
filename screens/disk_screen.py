"""Disk and volume management screen."""

import re
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, DataTable, RichLog
from textual import on
from utils.system_calls import run_command


class DiskScreen(Screen):
    """List and manage disks/volumes."""

    BINDINGS = [("r", "refresh", "Refresh")]

    def compose(self):
        yield Header()
        yield ScrollableContainer(
            Static("Disks & Volumes", classes="section-title"),
            DataTable(id="disk-table"),
            Horizontal(
                Button("Mount", id="disk-mount", variant="default"),
                Button("Unmount", id="disk-unmount", variant="warning"),
                Button("Verify", id="disk-verify", variant="default"),
                Button("Get Info", id="disk-info", variant="primary"),
                Button("Refresh", id="disk-refresh", variant="primary"),
                classes="button-row",
            ),
            RichLog(id="disk-output", highlight=True, markup=True),
        )
        yield Footer()

    def on_mount(self):
        # on_mount may not fire for inactive tabs; _load_disks is also
        # triggered by TabActivated in the parent app.
        self._load_disks()

    def _load_disks(self):
        table = self.query_one("#disk-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("Identifier")
        table.add_column("Type")
        table.add_column("Name")
        table.add_column("Size")

        rc, out, _ = run_command("diskutil list", timeout=10)
        if rc != 0:
            self._log("Failed to list disks")
            return

        for line in out.split("\n"):
            # Format: "   N:  TYPE  NAME...  SIZE  IDENTIFIER"
            m = re.match(r"^\s+\d+:\s+(\S+)\s+(.*)$", line)
            if not m:
                continue
            dtype = m.group(1)
            rest = m.group(2).strip()
            # rest = "NAME...  SIZE  IDENTIFIER" — split on last 2 whitespace tokens
            parts = rest.rsplit(maxsplit=2)
            if len(parts) < 3:
                continue
            name = parts[0]
            size = parts[1]
            ident = parts[2]
            table.add_row(ident, dtype, name, size)

    def _get_disk_name(self, identifier):
        rc, out, _ = run_command(f"diskutil info {identifier}", timeout=5)
        if rc == 0:
            for line in out.split("\n"):
                if "Device / Media Name:" in line:
                    return line.split(":", 1)[1].strip()
        return identifier

    def _get_selected_identifier(self):
        table = self.query_one("#disk-table", DataTable)
        if table.cursor_type == "row" and table.cursor_row is not None:
            row = table.get_row_at(table.cursor_row)
            if row:
                return str(row[0])
        return None

    def _load_data(self):
        self._load_disks()

    def action_refresh(self):
        self._load_disks()

    def _log(self, msg):
        log = self.query_one("#disk-output", RichLog)
        log.write(msg)

    @on(Button.Pressed, "#disk-refresh")
    def _on_refresh(self):
        self._load_disks()

    @on(Button.Pressed, "#disk-mount")
    def _on_mount(self):
        ident = self._get_selected_identifier()
        if not ident:
            self._log("No disk selected")
            return
        rc, out, err = run_command(f"diskutil mount {ident}", timeout=10)
        if rc == 0:
            self._log(f"Mounted {ident}")
        else:
            self._log(f"Mount failed: {err or out}")
        self._load_disks()

    @on(Button.Pressed, "#disk-unmount")
    def _on_unmount(self):
        ident = self._get_selected_identifier()
        if not ident:
            self._log("No disk selected")
            return
        rc, out, err = run_command(f"diskutil unmount {ident}", timeout=10)
        if rc == 0:
            self._log(f"Unmounted {ident}")
        else:
            self._log(f"Unmount failed: {err or out}")
        self._load_disks()

    @on(Button.Pressed, "#disk-verify")
    def _on_verify(self):
        ident = self._get_selected_identifier()
        if not ident:
            self._log("No disk selected")
            return
        self._log(f"Verifying {ident}...")
        rc, out, err = run_command(f"diskutil verifyVolume {ident}", timeout=60)
        if rc == 0:
            self._log(f"Verify OK: {out.strip()}")
        else:
            self._log(f"Verify issues: {err or out}")

    @on(Button.Pressed, "#disk-info")
    def _on_info(self):
        ident = self._get_selected_identifier()
        if not ident:
            self._log("No disk selected")
            return
        rc, out, err = run_command(f"diskutil info {ident}", timeout=10)
        if rc == 0:
            self._log(f"--- Info for {ident} ---")
            for line in out.split("\n"):
                self._log(line)
        else:
            self._log(f"Info failed: {err or out}")
