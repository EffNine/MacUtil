"""Splash/loading screen shown at startup."""

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Static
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

    #splash-hint {
        color: $text-muted;
        text-align: center;
        text-style: italic;
        padding-top: 1;
    }

    #splash-loading {
        text-style: bold;
        color: $secondary;
        text-align: center;
        padding: 1;
    }
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._anim_timer = None

    def compose(self) -> ComposeResult:
        with Center():
            with Middle():
                yield Static("MacUtilTUI", id="splash-title")
                yield Static("macOS System Utility", id="splash-subtitle")
                yield Static("Press ? anytime for shortcuts", id="splash-hint")
                yield Static("Loading…", id="splash-loading")

    def on_mount(self) -> None:
        self._anim_timer = self.set_interval(0.5, self._animate)

    def on_unmount(self) -> None:
        self._stop_animation()

    def _stop_animation(self) -> None:
        if self._anim_timer is not None:
            self._anim_timer.stop()
            self._anim_timer = None

    def _animate(self) -> None:
        try:
            dots = self.query_one("#splash-loading", Static)
        except Exception:
            self._stop_animation()
            return
        current = str(dots.content)
        if current == "Loading…":
            dots.update("Loading.")
        elif current == "Loading.":
            dots.update("Loading..")
        elif current == "Loading..":
            dots.update("Loading…")
        else:
            dots.update("Loading…")
