"""Software update panel."""

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.widgets import Button, DataTable, RichLog, Static

from screens.base_panel import BasePanel
from screens.confirm_dialog import ConfirmDialog
from utils.helpers import format_error, reset_table, selected_row
from utils.parser import parse_softwareupdate_list
from utils.system_calls import run_command


class UpdatePanel(BasePanel):
    """Check and install macOS software updates."""

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static("Software Updates", classes="section-title"),
            Static("Loading…", id="panel-status", classes="panel-status"),
            DataTable(id="update-table", cursor_type="row"),
            Horizontal(
                Button("Check Again", id="update-check", variant="primary"),
                Button("Install All", id="update-install-all", variant="warning"),
                Button("Install Selected", id="update-install-sel", variant="default"),
                classes="button-row",
            ),
            RichLog(id="update-output", highlight=True, markup=True),
        )

    def load(self) -> None:
        self.set_busy(True, "Checking for updates…")
        self._fetch_updates()

    @work(thread=True, exclusive=True, group="updates")
    def _fetch_updates(self) -> None:
        rc, out, err = run_command(["softwareupdate", "-l"], timeout=60)
        if rc != 0:
            self.app.call_from_thread(self._apply_updates, None, format_error(rc, out, err))
            return
        updates = parse_softwareupdate_list(out)
        self.app.call_from_thread(self._apply_updates, updates, None)

    def _apply_updates(self, updates: list[dict[str, str]], error: str | None) -> None:
        table = reset_table(
            self.query_one("#update-table", DataTable),
            "Name",
            "Version",
            "Size",
            cursor_type="row",
        )
        if error:
            self._log(error)
            table.add_row(error, "", "")
            self.set_busy(False)
            self.set_status(error, error=True)
            if "not found" not in error.lower():
                self.notify_err("Update check failed")
        elif not updates:
            self._log("No updates available")
            table.add_row("No updates available", "", "")
            self.set_busy(False)
            stamp = str(self.query_one("#panel-status", Static).content)
            if stamp.startswith("Updated"):
                self.set_status(f"{stamp} · system up to date")
        else:
            for u in updates:
                table.add_row(u["name"], u["version"], "—")
            self._log(f"Found {len(updates)} update(s)")
            self.set_busy(False)
            stamp = str(self.query_one("#panel-status", Static).content)
            if stamp.startswith("Updated"):
                self.set_status(f"{stamp} · {len(updates)} available")
        self._loaded_once = True
        self.focus_table("update-table")

    def _get_selected_label(self):
        row = selected_row(self.query_one("#update-table", DataTable))
        if not row:
            return None
        name = str(row[0])
        if not name or name in ("No updates available", "—"):
            return None
        if name.startswith("Command not found") or name.startswith("Command timed out"):
            return None
        return name

    @on(Button.Pressed, "#update-check")
    def _on_check(self) -> None:
        self.load()

    @on(Button.Pressed, "#update-install-all")
    def _on_install_all(self) -> None:
        def _confirmed(ok: bool) -> None:
            if not ok:
                return
            self.set_busy(True, "Installing all updates (this may take a while)…")
            self._run_install(["softwareupdate", "-i", "-a"], "All updates installed")

        self.app.push_screen(
            ConfirmDialog(
                "Install all available software updates?",
                title="Install All Updates",
                confirm_label="Install All",
            ),
            _confirmed,
        )

    @on(Button.Pressed, "#update-install-sel")
    def _on_install_selected(self) -> None:
        label = self._get_selected_label()
        if not label:
            self._log("No update selected")
            self.notify_err("Select an update first")
            return

        def _confirmed(ok: bool) -> None:
            if not ok:
                return
            self.set_busy(True, f"Installing {label}…")
            self._run_install(["softwareupdate", "-i", label], f"Installed {label}")

        self.app.push_screen(
            ConfirmDialog(
                f"Install update '{label}'?",
                title="Install Update",
                confirm_label="Install",
            ),
            _confirmed,
        )

    @work(thread=True, exclusive=True, group="update-install")
    def _run_install(self, cmd: list[str], success_msg: str) -> None:
        rc, out, err = run_command(cmd, timeout=300)

        def _done() -> None:
            if rc == 0:
                self._log(success_msg)
                if out.strip():
                    self._log(out.strip())
                self.notify_ok(success_msg)
            else:
                msg = format_error(rc, out, err)
                self._log(f"Installation output: {msg}")
                self.notify_err("Installation failed or incomplete")
            self.set_busy(False)
            self.load()

        self.app.call_from_thread(_done)


# Backward-compatible alias
UpdateScreen = UpdatePanel
