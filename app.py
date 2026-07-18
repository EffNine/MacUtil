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
| 1–8 | Jump to tab |
| R | Refresh focused panel |
| / | Focus search (when available) |
| ? | Show this help |
| Esc | Close dialog / help |

Select a row in a table before Mount/Unmount, Kill, Start/Stop, or Install.
Destructive actions ask for confirmation (**Y** / **N** or Esc).
"""


class HelpScreen(ModalScreen[None]):
    """Keyboard shortcut help overlay."""

    CSS = """
    HelpScreen {
        align: center middle;
    }

    #help-box {
        width: 66;
        height: auto;
        max-height: 24;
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

    def on_mount(self) -> None:
        self.query_one("#help-close", Button).focus()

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
        height: auto;
        min-height: 3;
        align: left middle;
        margin: 1 0;
        padding: 0 1;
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
        border: solid $primary-background;
        margin: 0 1 1 1;
        background: $boost;
        scrollbar-size-vertical: 1;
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
        padding: 0 0 1 0;
        height: 1fr;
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

    Toast {
        padding: 0 1;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit", priority=True),
        Binding("ctrl+r", "refresh_current", "Refresh", priority=False),
        Binding("ctrl+t", "focus_tabs", "Tabs", priority=False),
        Binding("question_mark", "show_help", "Help", priority=False),
        Binding("slash", "focus_search", "Search", show=False),
        Binding("1", "goto_tab('tab-system')", "System", show=False),
        Binding("2", "goto_tab('tab-disks')", "Disks", show=False),
        Binding("3", "goto_tab('tab-network')", "Network", show=False),
        Binding("4", "goto_tab('tab-processes')", "Processes", show=False),
        Binding("5", "goto_tab('tab-services')", "Services", show=False),
        Binding("6", "goto_tab('tab-updates')", "Updates", show=False),
        Binding("7", "goto_tab('tab-security')", "Security", show=False),
        Binding("8", "goto_tab('tab-brew')", "Brew", show=False),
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

    TAB_LABELS = {
        "tab-system": "System",
        "tab-disks": "Disks",
        "tab-network": "Network",
        "tab-processes": "Processes",
        "tab-services": "Services",
        "tab-updates": "Updates",
        "tab-security": "Security",
        "tab-brew": "Brew",
    }

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent(initial="tab-system"):
            with TabPane("1 System", id="tab-system"):
                yield SystemPanel(id="panel-system")
            with TabPane("2 Disks", id="tab-disks"):
                yield DiskPanel(id="panel-disks")
            with TabPane("3 Network", id="tab-network"):
                yield NetworkPanel(id="panel-network")
            with TabPane("4 Processes", id="tab-processes"):
                yield ProcessPanel(id="panel-processes")
            with TabPane("5 Services", id="tab-services"):
                yield ServicesPanel(id="panel-services")
            with TabPane("6 Updates", id="tab-updates"):
                yield UpdatePanel(id="panel-updates")
            with TabPane("7 Security", id="tab-security"):
                yield SecurityPanel(id="panel-security")
            with TabPane("8 Brew", id="tab-brew"):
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

    def action_goto_tab(self, tab_id: str) -> None:
        """Jump directly to a numbered tab."""
        tabs = self.query_one(TabbedContent)
        tabs.active = tab_id
        label = self.TAB_LABELS.get(tab_id, tab_id)
        self.sub_title = f"macOS — {platform.node()} · {label}"

    def action_focus_search(self) -> None:
        """Focus the active panel's search/filter input, if any."""
        panel = self._active_panel()
        if panel is None:
            return
        for selector in ("#proc-search", "#svc-search", "#brew-search"):
            try:
                panel.query_one(selector).focus()
                return
            except Exception:
                continue

    def on_tabbed_content_tab_activated(self, event: TabbedContent.TabActivated) -> None:
        """Load data when a tab becomes active."""
        pane_id = event.pane.id if event.pane else None
        panel_id = self.PANEL_IDS.get(pane_id or "")
        if pane_id:
            label = self.TAB_LABELS.get(pane_id, pane_id)
            self.sub_title = f"macOS — {platform.node()} · {label}"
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
