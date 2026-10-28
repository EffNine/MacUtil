"""Disk and volume management panel."""

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.widgets import Button, DataTable, RichLog, Static

from screens.base_panel import BasePanel
from screens.confirm_dialog import ConfirmDialog
from utils.helpers import format_error, reset_table, selected_row
from utils.parser import parse_diskutil_list
from utils.system_calls import run_command


class DiskPanel(BasePanel):
    """List and manage disks/volumes."""

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static("Disks & Volumes", classes="section-title"),
            Static("Loading…", id="panel-status", classes="panel-status"),
            DataTable(id="disk-table", cursor_type="row"),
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

    def load(self) -> None:
        self.set_busy(True, "Loading disks…")
        self._fetch_disks()

    @work(thread=True, exclusive=True, group="disk")
    def _fetch_disks(self) -> None:
        rc, out, err = run_command(["diskutil", "list"], timeout=10)
        if rc != 0:
            self.app.call_from_thread(self._apply_disks, None, format_error(rc, out, err))
            return
        devices = parse_diskutil_list(out)
        self.app.call_from_thread(self._apply_disks, devices, None)

    def _apply_disks(self, devices: list[dict[str, str]], error: str | None) -> None:
        table = reset_table(
            self.query_one("#disk-table", DataTable),
            "Identifier",
            "Type",
            "Name",
            "Size",
            cursor_type="row",
        )
        if error:
            self._log(error)
            table.add_row("—", "—", error, "—")
            self.set_busy(False)
            self.set_status(error, error=True)
        elif not devices:
            table.add_row("—", "—", "No disks found", "—")
            self.set_busy(False)
        else:
            for d in devices:
                table.add_row(d["identifier"], d["type"], d["name"], d["size"])
            self.set_busy(False)
            stamp = str(self.query_one("#panel-status", Static).content)
            if stamp.startswith("Updated"):
                self.set_status(f"{stamp} · {len(devices)} volumes")
        self._loaded_once = True
        self.focus_table("disk-table")

    def _get_selected_identifier(self):
        row = selected_row(self.query_one("#disk-table", DataTable))
        if row and str(row[0]) not in ("—", ""):
            return str(row[0])
        return None

    @on(Button.Pressed, "#disk-refresh")
    def _on_refresh(self) -> None:
        self.load()

    @on(Button.Pressed, "#disk-mount")
    def _on_mount(self) -> None:
        ident = self._get_selected_identifier()
        if not ident:
            self._log("No disk selected")
            self.notify_err("Select a disk first")
            return
        self.set_busy(True, f"Mounting {ident}…")
        self._run_disk_action(["diskutil", "mount", ident], f"Mounted {ident}", "Mount failed")

    @on(Button.Pressed, "#disk-unmount")
    def _on_unmount(self) -> None:
        ident = self._get_selected_identifier()
        if not ident:
            self._log("No disk selected")
            self.notify_err("Select a disk first")
            return

        def _confirmed(ok: bool) -> None:
            if not ok:
                return
            self.set_busy(True, f"Unmounting {ident}…")
            self._run_disk_action(
                ["diskutil", "unmount", ident],
                f"Unmounted {ident}",
                "Unmount failed",
            )

        self.app.push_screen(
            ConfirmDialog(f"Unmount {ident}?", title="Unmount Volume", confirm_label="Unmount"),
            _confirmed,
        )

    @on(Button.Pressed, "#disk-verify")
    def _on_verify(self) -> None:
        ident = self._get_selected_identifier()
        if not ident:
            self._log("No disk selected")
            self.notify_err("Select a disk first")
            return
        self.set_busy(True, f"Verifying {ident}…")
        self._run_disk_action(
            ["diskutil", "verifyVolume", ident],
            None,
            "Verify issues",
            timeout=60,
            reload=False,
            show_stdout=True,
        )

    @on(Button.Pressed, "#disk-info")
    def _on_info(self) -> None:
        ident = self._get_selected_identifier()
        if not ident:
            self._log("No disk selected")
            self.notify_err("Select a disk first")
            return
        self.set_busy(True, f"Fetching info for {ident}…")
        self._run_disk_action(
            ["diskutil", "info", ident],
            None,
            "Info failed",
            reload=False,
            show_stdout=True,
            header=f"--- Info for {ident} ---",
        )

    @work(thread=True, exclusive=True, group="disk-action")
    def _run_disk_action(
        self,
        cmd,
        success_msg,
        fail_prefix,
        timeout=10,
        reload=True,
        show_stdout=False,
        header=None,
    ) -> None:
        rc, out, err = run_command(cmd, timeout=timeout)

        def _done() -> None:
            if header:
                self._log(header)
            if rc == 0:
                if success_msg:
                    self._log(success_msg)
                    self.notify_ok(success_msg)
                if show_stdout and out:
                    for line in out.split("\n"):
                        self._log(line)
            else:
                msg = f"{fail_prefix}: {format_error(rc, out, err)}"
                self._log(msg)
                self.notify_err(fail_prefix)
            self.set_busy(False)
            if reload:
                self.load()

        self.app.call_from_thread(_done)


# Backward-compatible alias
DiskScreen = DiskPanel
