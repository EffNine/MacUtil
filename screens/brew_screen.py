"""Homebrew package management panel."""

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.widgets import Button, DataTable, RichLog, Static

from screens.base_panel import BasePanel
from screens.confirm_dialog import ConfirmDialog
from utils.helpers import format_error, reset_table
from utils.parser import parse_brew_list, parse_brew_outdated
from utils.system_calls import run_command


class BrewPanel(BasePanel):
    """Manage Homebrew packages."""

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static("Homebrew Packages", classes="section-title"),
            DataTable(id="brew-table", cursor_type="row"),
            Horizontal(
                Button("Update", id="brew-update", variant="default"),
                Button("Upgrade All", id="brew-upgrade", variant="warning"),
                Button("Cleanup", id="brew-cleanup", variant="default"),
                Button("Doctor", id="brew-doctor", variant="primary"),
                Button("Refresh", id="brew-refresh", variant="primary"),
                classes="button-row",
            ),
            RichLog(id="brew-output", highlight=True, markup=True),
        )

    def on_mount(self) -> None:
        self.ensure_loaded()

    def load(self) -> None:
        self.set_busy(True, "Loading Homebrew packages...")
        self._fetch_brew()

    @work(thread=True, exclusive=True, group="brew")
    def _fetch_brew(self) -> None:
        rc, out, err = run_command(["which", "brew"], timeout=5)
        if rc != 0:
            self.app.call_from_thread(
                self._apply_brew,
                None,
                None,
                format_error(rc, out, err) or "Homebrew not found",
            )
            return

        packages = []
        rc, out, err = run_command(["brew", "list", "--formula", "--versions"], timeout=30)
        if rc == 0:
            for pkg in parse_brew_list(out):
                packages.append((pkg["name"], "Formula", " ".join(pkg["versions"])))
        elif rc is not None:
            pass

        rc, out, err = run_command(["brew", "list", "--cask", "--versions"], timeout=30)
        if rc == 0:
            for pkg in parse_brew_list(out):
                packages.append((pkg["name"], "Cask", " ".join(pkg["versions"])))

        outdated = []
        rc, out, err = run_command(["brew", "outdated"], timeout=30)
        if rc == 0 and out.strip():
            outdated = parse_brew_outdated(out)

        self.app.call_from_thread(self._apply_brew, packages, outdated, None)

    def _apply_brew(self, packages, outdated, error: str | None) -> None:
        table = reset_table(
            self.query_one("#brew-table", DataTable),
            "Name",
            "Type",
            "Version",
            cursor_type="row",
        )
        if error:
            self._log(f"{error}. Install from https://brew.sh")
            table.add_row("Homebrew is not installed", "", "")
        elif not packages:
            table.add_row("No packages installed", "", "")
        else:
            for name, kind, version in packages:
                table.add_row(name, kind, version)
        if outdated:
            self._log("--- Outdated packages ---")
            for item in outdated:
                if item.get("current") and item.get("latest"):
                    self._log(f"{item['name']}: {item['current']} -> {item['latest']}")
                else:
                    self._log(item["name"])
        self.set_busy(False)
        self._loaded_once = True

    @on(Button.Pressed, "#brew-refresh")
    def _on_refresh(self) -> None:
        self.load()

    @on(Button.Pressed, "#brew-update")
    def _on_update(self) -> None:
        self.set_busy(True, "Running brew update...")
        self._run_brew_cmd(["brew", "update"], timeout=120, reload=True)

    @on(Button.Pressed, "#brew-upgrade")
    def _on_upgrade(self) -> None:
        def _confirmed(ok: bool) -> None:
            if not ok:
                return
            self.set_busy(True, "Running brew upgrade (this may take a while)...")
            self._run_brew_cmd(["brew", "upgrade"], timeout=300, reload=True)

        self.app.push_screen(
            ConfirmDialog(
                "Upgrade all outdated Homebrew packages?",
                title="Brew Upgrade",
                confirm_label="Upgrade All",
            ),
            _confirmed,
        )

    @on(Button.Pressed, "#brew-cleanup")
    def _on_cleanup(self) -> None:
        self.set_busy(True, "Running brew cleanup...")
        self._run_brew_cmd(["brew", "cleanup"], timeout=120, reload=False)

    @on(Button.Pressed, "#brew-doctor")
    def _on_doctor(self) -> None:
        self.set_busy(True, "Running brew doctor...")
        self._run_brew_cmd(["brew", "doctor"], timeout=60, reload=False)

    @work(thread=True, exclusive=True, group="brew-action")
    def _run_brew_cmd(self, cmd, timeout=120, reload=False) -> None:
        rc, out, err = run_command(cmd, timeout=timeout)

        def _done() -> None:
            text = (out or err or "").strip()
            if text:
                for line in text.split("\n"):
                    self._log(line)
            elif rc == 0:
                self._log("Done.")
            else:
                self._log(format_error(rc, out, err))
            if rc == 0:
                self.notify_ok(" ".join(cmd) + " finished")
            else:
                self.notify_err(" ".join(cmd) + " failed")
            self.set_busy(False)
            if reload:
                self.load()

        self.app.call_from_thread(_done)


# Backward-compatible alias
BrewScreen = BrewPanel
