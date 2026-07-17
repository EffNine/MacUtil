"""Confirmation and simple input modal dialogs."""

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Static
from textual import on


class ConfirmDialog(ModalScreen[bool]):
    """Modal yes/no confirmation. Dismisses with True/False."""

    CSS = """
    ConfirmDialog {
        align: center middle;
    }

    #confirm-box {
        width: 60;
        height: auto;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }

    #confirm-message {
        margin: 1 0;
        text-align: center;
    }

    #confirm-buttons {
        height: 3;
        align: center middle;
        margin-top: 1;
    }
    """

    def __init__(self, message: str, *, title: str = "Confirm", confirm_label: str = "Confirm"):
        super().__init__()
        self.message = message
        self.title_text = title
        self.confirm_label = confirm_label

    def compose(self) -> ComposeResult:
        with Vertical(id="confirm-box"):
            yield Static(self.title_text, classes="section-title")
            yield Static(self.message, id="confirm-message")
            with Horizontal(id="confirm-buttons"):
                yield Button(self.confirm_label, id="confirm-yes", variant="error")
                yield Button("Cancel", id="confirm-no", variant="primary")

    @on(Button.Pressed, "#confirm-yes")
    def _yes(self) -> None:
        self.dismiss(True)

    @on(Button.Pressed, "#confirm-no")
    def _no(self) -> None:
        self.dismiss(False)


class SignalDialog(ModalScreen[int | None]):
    """Ask for a POSIX signal number; dismisses with int or None."""

    CSS = """
    SignalDialog {
        align: center middle;
    }

    #signal-box {
        width: 60;
        height: auto;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }

    #signal-buttons {
        height: 3;
        align: center middle;
        margin-top: 1;
    }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="signal-box"):
            yield Static("Send Custom Signal", classes="section-title")
            yield Label("Signal number (e.g. 1=HUP, 2=INT, 9=KILL, 15=TERM):")
            yield Input(placeholder="15", id="signal-input", value="15")
            with Horizontal(id="signal-buttons"):
                yield Button("Send", id="signal-yes", variant="warning")
                yield Button("Cancel", id="signal-no", variant="primary")

    @on(Button.Pressed, "#signal-yes")
    def _yes(self) -> None:
        value = self.query_one("#signal-input", Input).value.strip()
        try:
            self.dismiss(int(value))
        except ValueError:
            self.app.notify("Invalid signal number", severity="error")

    @on(Button.Pressed, "#signal-no")
    def _no(self) -> None:
        self.dismiss(None)

    @on(Input.Submitted, "#signal-input")
    def _submit(self) -> None:
        self._yes()
