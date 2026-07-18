"""Shared base class for tab panels."""

from datetime import datetime

from textual.widget import Widget
from textual.widgets import Button, RichLog, Static


class BasePanel(Widget):
    """Tab body widget with a unified load()/refresh API."""

    BINDINGS = [("r", "refresh", "Refresh")]

    DEFAULT_CSS = """
    BasePanel {
        height: 1fr;
        width: 1fr;
        layout: vertical;
    }

    .panel-status {
        height: 1;
        color: $text-muted;
        padding: 0 1;
        text-style: italic;
    }

    .panel-status.-busy {
        color: $secondary;
        text-style: bold italic;
    }

    .panel-status.-error {
        color: $error;
        text-style: none;
    }

    .filter-row {
        height: 3;
        align: left middle;
        margin: 0 1;
    }

    .filter-row Input {
        width: 1fr;
        max-width: 48;
        margin: 0;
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

    def _status_widget(self) -> Static | None:
        try:
            return self.query_one("#panel-status", Static)
        except Exception:
            return None

    def set_status(self, message: str, *, busy: bool = False, error: bool = False) -> None:
        """Update the optional #panel-status line."""
        status = self._status_widget()
        if status is None:
            return
        status.update(message)
        status.set_class(busy, "-busy")
        status.set_class(error, "-error")

    def set_busy(self, busy: bool, message: str | None = None) -> None:
        """Disable action buttons while a long operation runs."""
        self._busy = busy
        for button in self.query(Button):
            button.disabled = busy
        if busy:
            self.set_status(message or "Working…", busy=True)
        elif message:
            self.set_status(message, busy=False)
        else:
            stamp = datetime.now().strftime("%H:%M:%S")
            self.set_status(f"Updated {stamp}", busy=False)
        if message:
            self._log(message)

    def notify_ok(self, message: str) -> None:
        self.app.notify(message, severity="information")

    def notify_err(self, message: str) -> None:
        self.app.notify(message, severity="error")
        self.set_status(message, error=True)

    def focus_table(self, table_id: str) -> None:
        """Focus a DataTable after data loads (best-effort)."""
        try:
            self.query_one(f"#{table_id}").focus()
        except Exception:
            pass
