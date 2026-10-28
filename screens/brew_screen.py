"""Homebrew package management panel."""

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.widgets import Button, DataTable, Input, RichLog, Static
from rich.text import Text

from screens.base_panel import BasePanel
from screens.confirm_dialog import ConfirmDialog
from utils.helpers import format_error, reset_table
from utils.parser import parse_brew_list, parse_brew_outdated
from utils.system_calls import run_command


class BrewPanel(BasePanel):
    """Manage Homebrew packages."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._all_packages: list[tuple] = []
        self._outdated_names: set[str] = set()
        self._filter_timer = None

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static("Homebrew Packages", classes="section-title"),
            Static("Loading…", id="panel-status", classes="panel-status"),
            Horizontal(
                Input(placeholder="Filter packages…  (/)", id="brew-search"),
                classes="filter-row",
            ),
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

    def load(self) -> None:
        self.set_busy(True, "Loading Homebrew packages…")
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

        rc, out, err = run_command(["brew", "list", "--cask", "--versions"], timeout=30)
        if rc == 0:
            for pkg in parse_brew_list(out):
                packages.append((pkg["name"], "Cask", " ".join(pkg["versions"])))

        outdated = []
        rc, out, err = run_command(["brew", "outdated"], timeout=30)
        if rc == 0 and out.strip():
            outdated = parse_brew_outdated(out)

        self.app.call_from_thread(self._apply_brew, packages, outdated, None)

    def _apply_brew(self, packages: list[tuple[str, str, str]], outdated: list[dict[str, str]], error: str | None) -> None:
        if error:
            self._all_packages = []
            self._outdated_names = set()
            self._render_table([], error)
            self.set_busy(False)
            self.set_status(error, error=True)
            self._log(f"{error}. Install from https://brew.sh")
            self._loaded_once = True
            return

        self._all_packages = packages or []
        self._outdated_names = {item["name"] for item in (outdated or []) if item.get("name")}

        term = ""
        try:
            term = self.query_one("#brew-search", Input).value.strip()
        except Exception:
            pass
        filtered = self._filter_packages(term)
        self._render_table(filtered, None)

        if outdated:
            self._log("--- Outdated packages ---")
            for item in outdated:
                if item.get("current") and item.get("latest"):
                    self._log(f"{item['name']}: {item['current']} → {item['latest']}")
                else:
                    self._log(item["name"])

        self.set_busy(False)
        total = len(self._all_packages)
        n_out = len(self._outdated_names)
        stamp = str(self.query_one("#panel-status", Static).content)
        base = stamp if stamp.startswith("Updated") else "Ready"
        if term:
            self.set_status(f"{base} · {len(filtered)}/{total} · {n_out} outdated")
        else:
            self.set_status(f"{base} · {total} packages · {n_out} outdated")
        self._loaded_once = True
        self.focus_table("brew-table")

    def _filter_packages(self, term: str) -> list[tuple]:
        if not term:
            return list(self._all_packages)
        needle = term.lower()
        return [
            pkg
            for pkg in self._all_packages
            if needle in pkg[0].lower() or needle in pkg[1].lower()
        ]

    def _render_table(self, packages: list[tuple], error: str | None) -> None:
        table = reset_table(
            self.query_one("#brew-table", DataTable),
            "Name",
            "Type",
            "Version",
            "Status",
            cursor_type="row",
        )
        if error:
            table.add_row("Homebrew is not installed", "", "", "")
        elif not packages:
            table.add_row("No matching packages", "", "", "")
        else:
            for name, kind, version in packages:
                if name in self._outdated_names:
                    status = Text("Outdated", style="yellow")
                else:
                    status = Text("OK", style="green")
                table.add_row(name, kind, version, status)

    def _apply_filter(self) -> None:
        if self._busy:
            return
        term = ""
        try:
            term = self.query_one("#brew-search", Input).value.strip()
        except Exception:
            return
        filtered = self._filter_packages(term)
        self._render_table(filtered, None)
        total = len(self._all_packages)
        n_out = len(self._outdated_names)
        if term:
            self.set_status(f"Filter “{term}” · {len(filtered)}/{total} · {n_out} outdated")
        else:
            self.set_status(f"{total} packages · {n_out} outdated")

    @on(Input.Changed, "#brew-search")
    def _on_search_changed(self) -> None:
        if self._filter_timer is not None:
            self._filter_timer.stop()
        self._filter_timer = self.set_timer(0.15, self._apply_filter)

    @on(Input.Submitted, "#brew-search")
    def _on_search(self) -> None:
        self._apply_filter()

    @on(Button.Pressed, "#brew-refresh")
    def _on_refresh(self) -> None:
        self.load()

    @on(Button.Pressed, "#brew-update")
    def _on_update(self) -> None:
        self.set_busy(True, "Running brew update…")
        self._run_brew_cmd(["brew", "update"], timeout=120, reload=True)

    @on(Button.Pressed, "#brew-upgrade")
    def _on_upgrade(self) -> None:
        def _confirmed(ok: bool) -> None:
            if not ok:
                return
            self.set_busy(True, "Running brew upgrade (this may take a while)…")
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
        self.set_busy(True, "Running brew cleanup…")
        self._run_brew_cmd(["brew", "cleanup"], timeout=120, reload=False)

    @on(Button.Pressed, "#brew-doctor")
    def _on_doctor(self) -> None:
        self.set_busy(True, "Running brew doctor…")
        self._run_brew_cmd(["brew", "doctor"], timeout=60, reload=False)

    @work(thread=True, exclusive=True, group="brew-action")
    def _run_brew_cmd(self, cmd: list[str], timeout: int = 120, reload: bool = False) -> None:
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
