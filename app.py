#!/usr/bin/env python3
"""MacUtilTUI — macOS system utility TUI built with Textual."""

import platform
import sys

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Header, Footer, TabbedContent, TabPane, Label

from screens.system_screen import SystemScreen
from screens.disk_screen import DiskScreen
from screens.network_screen import NetworkScreen
from screens.process_screen import ProcessScreen
from screens.services_screen import ServicesScreen
from screens.update_screen import UpdateScreen
from screens.security_screen import SecurityScreen
from screens.brew_screen import BrewScreen
from screens.splash_screen import SplashScreen


class MacUtilApp(App):
    """Main MacUtilTUI application."""

    CSS = """
    Screen {
        background: $surface;
    }

    .section-title {
        text-style: bold;
        color: $accent;
        padding: 1 0 0 1;
    }

    .button-row {
        height: 3;
        align: center middle;
        margin: 1 0;
    }

    Button {
        margin: 0 1;
    }

    DataTable {
        height: auto;
        max-height: 20;
        margin: 0 1;
    }

    RichLog {
        height: 10;
        border: solid $accent;
        margin: 0 1;
    }

    Input {
        margin: 0 1;
    }

    TabbedContent {
        height: 1fr;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit", priority=True),
        Binding("ctrl+r", "refresh_current", "Refresh", priority=False),
        Binding("ctrl+t", "focus_tabs", "Tabs", priority=False),
    ]

    TITLE = "MacUtilTUI"
    SUB_TITLE = f"macOS — {platform.node()}"

    def compose(self):
        yield Header(show_clock=True)
        with TabbedContent(initial="tab-system"):
            with TabPane("System", id="tab-system"):
                yield SystemScreen()
            with TabPane("Disks", id="tab-disks"):
                yield DiskScreen()
            with TabPane("Network", id="tab-network"):
                yield NetworkScreen()
            with TabPane("Processes", id="tab-processes"):
                yield ProcessScreen()
            with TabPane("Services", id="tab-services"):
                yield ServicesScreen()
            with TabPane("Updates", id="tab-updates"):
                yield UpdateScreen()
            with TabPane("Security", id="tab-security"):
                yield SecurityScreen()
            with TabPane("Brew", id="tab-brew"):
                yield BrewScreen()
        yield Footer()

    def on_mount(self):
        self.push_screen(SplashScreen())
        self.set_timer(1.5, self.dismiss_splash)

    def dismiss_splash(self):
        try:
            self.pop_screen()
        except Exception:
            pass

    def action_refresh_current(self):
        """Refresh the currently visible screen."""
        tabs = self.query_one(TabbedContent)
        active = tabs.active
        if active:
            screen = self.screen
            if hasattr(screen, "action_refresh"):
                screen.action_refresh()

    def action_focus_tabs(self):
        """Focus the tab bar."""
        self.query_one(TabbedContent).focus()

    def on_tabbed_content_tab_activated(self, event: TabbedContent.TabActivated):
        """Load data when a tab becomes active (on_mount doesn't fire for inactive tabs)."""
        pane_id = event.pane.id if event.pane else None
        screen_map = {
            "tab-system": SystemScreen,
            "tab-disks": DiskScreen,
            "tab-network": NetworkScreen,
            "tab-processes": ProcessScreen,
            "tab-services": ServicesScreen,
            "tab-updates": UpdateScreen,
            "tab-security": SecurityScreen,
            "tab-brew": BrewScreen,
        }
        cls = screen_map.get(pane_id)
        if cls:
            screen = self.query(cls).first()
            if hasattr(screen, "_load_data"):
                screen._load_data()
            elif hasattr(screen, "_load_all"):
                screen._load_all()
            elif hasattr(screen, "_load_processes"):
                screen._load_processes()
            elif hasattr(screen, "_load_services"):
                screen._load_services()
            elif hasattr(screen, "_check_updates"):
                screen._check_updates()
            elif hasattr(screen, "_load_security"):
                screen._load_security()
            elif hasattr(screen, "_check_brew"):
                screen._check_brew()

    def check_macOS(self):
        """Exit gracefully if not on macOS."""
        if platform.system() != "Darwin":
            self.notify(
                "MacUtilTUI only runs on macOS.",
                severity="error",
                timeout=10,
            )
            sys.exit(1)
