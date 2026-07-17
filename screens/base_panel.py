"""Shared base class for tab panels."""

from textual.widget import Widget
from textual.widgets import Button, RichLog


class BasePanel(Widget):
    """Tab body widget with a unified load()/refresh API."""

    BINDINGS = [("r", "refresh", "Refresh")]

    DEFAULT_CSS = """
    BasePanel {
        height: 1fr;
        width: 1fr;
    }
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._busy = False
        self._loaded_once = False

    def load(self) -> None:
        """Load or reload panel data. Subclasses must override."""
        raise NotImplementedError

    def action_refresh(self) -> None:
        self.load()

    def ensure_loaded(self) -> None:
        """Load once when the tab first becomes active."""
        if not self._loaded_once:
            self._loaded_once = True
            self.load()

    def _log(self, msg: str) -> None:
        try:
            log = self.query_one(RichLog)
            log.write(msg)
        except Exception:
            pass

    def set_busy(self, busy: bool, message: str | None = None) -> None:
        """Disable action buttons while a long operation runs."""
        self._busy = busy
        for button in self.query(Button):
            button.disabled = busy
        if message:
            self._log(message)

    def notify_ok(self, message: str) -> None:
        self.app.notify(message, severity="information")

    def notify_err(self, message: str) -> None:
        self.app.notify(message, severity="error")
