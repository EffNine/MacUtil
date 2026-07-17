"""Homebrew package management screen."""

import re
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer
from textual.screen import Screen
from textual.widgets import Header, Footer, Static, Button, DataTable, RichLog
from textual import on
from utils.system_calls import run_command


class BrewScreen(Screen):
    """Manage Homebrew packages."""

    BINDINGS = [("r", "refresh", "Refresh")]

    def compose(self):
        yield Header()
        yield ScrollableContainer(
            Static("Homebrew Packages", classes="section-title"),
            DataTable(id="brew-table"),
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
        yield Footer()

    def on_mount(self):
        self._check_brew()

    def _check_brew(self):
        rc, out, _ = run_command("which brew", timeout=5)
        if rc != 0:
            self._log("Homebrew not found. Install from https://brew.sh")
            table = self.query_one("#brew-table", DataTable)
            table.clear()
            table.columns.clear()
            table.add_column("Status")
            table.add_row("Homebrew is not installed")
            return
        self._load_brew_data()

    def _load_brew_data(self):
        table = self.query_one("#brew-table", DataTable)
        table.clear()
        table.columns.clear()
        table.add_column("Name")
        table.add_column("Type")
        table.add_column("Version")

        # Formulae
        rc, out, _ = run_command("brew list --formula --versions", timeout=30)
        if rc == 0:
            for line in out.strip().split("\n"):
                parts = line.split()
                if parts:
                    table.add_row(parts[0], "Formula", " ".join(parts[1:]))

        # Casks
        rc, out, _ = run_command("brew list --cask --versions", timeout=30)
        if rc == 0:
            for line in out.strip().split("\n"):
                parts = line.split()
                if parts:
                    table.add_row(parts[0], "Cask", " ".join(parts[1:]))

        # Outdated
        rc, out, _ = run_command("brew outdated", timeout=30)
        if rc == 0 and out.strip():
            self._log("--- Outdated packages ---")
            for line in out.strip().split("\n"):
                self._log(line)

    def action_refresh(self):
        self._check_brew()

    def _log(self, msg):
        log = self.query_one("#brew-output", RichLog)
        log.write(msg)

    @on(Button.Pressed, "#brew-refresh")
    def _on_refresh(self):
        self._check_brew()

    @on(Button.Pressed, "#brew-update")
    def _on_update(self):
        self._log("Running brew update...")
        rc, out, err = run_command("brew update", timeout=120)
        self._log(out or err)

    @on(Button.Pressed, "#brew-upgrade")
    def _on_upgrade(self):
        self._log("Running brew upgrade (this may take a while)...")
        rc, out, err = run_command("brew upgrade", timeout=300)
        self._log(out or err)

    @on(Button.Pressed, "#brew-cleanup")
    def _on_cleanup(self):
        self._log("Running brew cleanup...")
        rc, out, err = run_command("brew cleanup", timeout=120)
        self._log(out or err)

    @on(Button.Pressed, "#brew-doctor")
    def _on_doctor(self):
        self._log("Running brew doctor...")
        rc, out, err = run_command("brew doctor", timeout=60)
        self._log(out or err)
