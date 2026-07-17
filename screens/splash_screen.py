"""Splash/loading screen shown at startup."""

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Static, Label
from textual.containers import Center, Middle


class SplashScreen(Screen):
    """Simple splash screen shown while app initializes."""

    CSS = """
    SplashScreen {
        align: center middle;
        background: $surface;
    }

    #splash-title {
        text-style: bold;
        color: $accent;
        text-align: center;
        padding: 1;
    }

    #splash-subtitle {
        text-style: italic;
        color: $text-muted;
        text-align: center;
    }

    #splash-loading {
        text-style: bold;
        color: $secondary;
        text-align: center;
        padding: 1;
    }
    """

    def compose(self):
        with Center():
            with Middle():
                yield Static("MacUtilTUI", id="splash-title")
                yield Static("macOS System Utility", id="splash-subtitle")
                yield Static("Loading...", id="splash-loading")

    def on_mount(self):
        self.set_interval(0.5, self._animate)

    def _animate(self):
        dots = self.query_one("#splash-loading", Static)
        current = dots.renderable
        if current == "Loading...":
            dots.update("Loading.")
        elif current == "Loading.":
            dots.update("Loading..")
        elif current == "Loading..":
            dots.update("Loading...")
        else:
            dots.update("Loading...")
