#!/usr/bin/env python3
"""MacUtilTUI — macOS system utility TUI built with Textual."""

import platform
import sys

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Footer, Header, Markdown, TabbedContent, TabPane
from textual import on

from screens.system_screen import SystemPanel
from screens.disk_screen import DiskPanel
from screens.network_screen import NetworkPanel
from screens.process_screen import ProcessPanel
from screens.services_screen import ServicesPanel
from screens.update_screen import UpdatePanel
from screens.security_screen import SecurityPanel
from screens.brew_screen import BrewPanel
from screens.splash_screen import SplashScreen
from screens.base_panel import BasePanel


HELP_TEXT = """\
# MacUtilTUI Help

| Key | Action |
|-----|--------|
| Ctrl+Q | Quit |
| Ctrl+R | Refresh active tab |
| Ctrl+T | Focus tab bar |
| R | Refresh focused panel |
| ? | Show this help |

Select a row in a table before Mount/Unmount, Kill, Start/Stop, or Install.
Destructive actions ask for confirmation.
"""


class HelpScreen(ModalScreen[None]):
    """Keyboard shortcut help overlay."""

    CSS = """
    HelpScreen {
        align: center middle;
    }

    #help-box {
        width: 64;
        height: auto;
        max-height: 20;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
        overflow-y: auto;
    }

    #help-buttons {
        height: 3;
        align: center middle;
        margin-top: 1;
    }
    """

    BINDINGS = [Binding("escape", "dismiss_help", "Close", show=True)]

    def compose(self) -> ComposeResult:
        with Vertical(id="help-box"):
            yield Markdown(HELP_TEXT)
            with Vertical(id="help-buttons"):
                yield Button("Close", id="help-close", variant="primary")

    def action_dismiss_help(self) -> None:
        self.dismiss(None)

    @on(Button.Pressed, "#help-close")
    def _close(self) -> None:
        self.dismiss(None)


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
        max-height: 22;
        margin: 0 1;
    }

    DataTable > .datatable--cursor {
        background: $accent 30%;
    }

    RichLog {
        height: 7;
        max-height: 10;
        border: solid $accent;
        margin: 0 1 1 1;
        background: $boost;
    }

    Input {
        margin: 0 1;
        width: 1fr;
        max-width: 40;
    }

    TabbedContent {
        height: 1fr;
    }

    TabPane {
        padding: 0;
    }

    /* Keep tables usable on small terminals (80x24) */
    #sys-info-table, #cpu-mem-table, #storage-table, #sec-table, #wifi-table, #proxy-table {
        max-height: 10;
    }

    #proc-table, #svc-table, #brew-table, #disk-table, #update-table, #net-table {
        height: 1fr;
        max-height: 16;
        min-height: 6;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit", priority=True),
        Binding("ctrl+r", "refresh_current", "Refresh", priority=False),
        Binding("ctrl+t", "focus_tabs", "Tabs", priority=False),
        Binding("question_mark", "show_help", "Help", priority=False),
    ]

    TITLE = "MacUtilTUI"
    SUB_TITLE = f"macOS — {platform.node()}"
    ENABLE_COMMAND_PALETTE = False

    # Map tab pane ids → panel widget ids
    PANEL_IDS = {
        "tab-system": "panel-system",
        "tab-disks": "panel-disks",
        "tab-network": "panel-network",
        "tab-processes": "panel-processes",
        "tab-services": "panel-services",
        "tab-updates": "panel-updates",
        "tab-security": "panel-security",
        "tab-brew": "panel-brew",
    }

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent(initial="tab-system"):
            with TabPane("System", id="tab-system"):
                yield SystemPanel(id="panel-system")
            with TabPane("Disks", id="tab-disks"):
                yield DiskPanel(id="panel-disks")
            with TabPane("Network", id="tab-network"):
                yield NetworkPanel(id="panel-network")
            with TabPane("Processes", id="tab-processes"):
                yield ProcessPanel(id="panel-processes")
            with TabPane("Services", id="tab-services"):
                yield ServicesPanel(id="panel-services")
            with TabPane("Updates", id="tab-updates"):
                yield UpdatePanel(id="panel-updates")
            with TabPane("Security", id="tab-security"):
                yield SecurityPanel(id="panel-security")
            with TabPane("Brew", id="tab-brew"):
                yield BrewPanel(id="panel-brew")
        yield Footer()

    def on_mount(self) -> None:
        self.push_screen(SplashScreen())
        self.set_timer(1.2, self.dismiss_splash)

    def dismiss_splash(self) -> None:
        try:
            if isinstance(self.screen, SplashScreen):
                self.pop_screen()
        except Exception:
            pass
        # Kick initial load for the first tab after splash
        self.call_later(self._load_active_panel)

    def _active_panel(self) -> BasePanel | None:
        tabs = self.query_one(TabbedContent)
        pane_id = tabs.active
        if not pane_id:
            return None
        panel_id = self.PANEL_IDS.get(pane_id)
        if not panel_id:
            return None
        try:
            return self.query_one(f"#{panel_id}", BasePanel)
        except Exception:
            return None

    def _load_active_panel(self) -> None:
        panel = self._active_panel()
        if panel is not None:
            panel.ensure_loaded()

    def action_refresh_current(self) -> None:
        """Refresh the currently visible panel."""
        panel = self._active_panel()
        if panel is not None:
            panel.load()

    def action_focus_tabs(self) -> None:
        """Focus the tab bar."""
        self.query_one(TabbedContent).focus()

    def action_show_help(self) -> None:
        self.push_screen(HelpScreen())

    def on_tabbed_content_tab_activated(self, event: TabbedContent.TabActivated) -> None:
        """Load data when a tab becomes active."""
        pane_id = event.pane.id if event.pane else None
        panel_id = self.PANEL_IDS.get(pane_id or "")
        if not panel_id:
            return
        try:
            panel = self.query_one(f"#{panel_id}", BasePanel)
        except Exception:
            return
        panel.ensure_loaded()

    def check_macOS(self) -> None:
        """Exit gracefully if not on macOS."""
        if platform.system() != "Darwin":
            print("MacUtilTUI only runs on macOS.", file=sys.stderr)
            sys.exit(1)
