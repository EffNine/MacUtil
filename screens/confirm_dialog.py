"""Confirmation and simple input modal dialogs."""

from textual.app import ComposeResult
from textual.binding import Binding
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
        border: thick $warning;
        background: $surface;
        padding: 1 2;
    }

    #confirm-title {
        text-style: bold;
        color: $warning;
        text-align: center;
    }

    #confirm-message {
        margin: 1 0;
        text-align: center;
    }

    #confirm-hint {
        color: $text-muted;
        text-align: center;
        text-style: italic;
    }

    #confirm-buttons {
        height: 3;
        align: center middle;
        margin-top: 1;
    }
    """

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=True),
        Binding("y", "confirm", "Confirm", show=False),
        Binding("n", "cancel", "Cancel", show=False),
    ]

    def __init__(self, message: str, *, title: str = "Confirm", confirm_label: str = "Confirm"):
        super().__init__()
        self.message = message
        self.title_text = title
        self.confirm_label = confirm_label

    def compose(self) -> ComposeResult:
        with Vertical(id="confirm-box"):
            yield Static(self.title_text, id="confirm-title")
            yield Static(self.message, id="confirm-message")
            yield Static("Esc / N cancel · Y confirm", id="confirm-hint")
            with Horizontal(id="confirm-buttons"):
                yield Button("Cancel", id="confirm-no", variant="primary")
                yield Button(self.confirm_label, id="confirm-yes", variant="error")

    def on_mount(self) -> None:
        # Default focus on Cancel so Enter is the safe choice.
        self.query_one("#confirm-no", Button).focus()

    def action_cancel(self) -> None:
        self.dismiss(False)

    def action_confirm(self) -> None:
        self.dismiss(True)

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

    #signal-hint {
        color: $text-muted;
        text-style: italic;
        margin-bottom: 1;
    }

    #signal-buttons {
        height: 3;
        align: center middle;
        margin-top: 1;
    }
    """

    BINDINGS = [Binding("escape", "cancel", "Cancel", show=True)]

    def compose(self) -> ComposeResult:
        with Vertical(id="signal-box"):
            yield Static("Send Custom Signal", classes="section-title")
            yield Label("Signal number (e.g. 1=HUP, 2=INT, 9=KILL, 15=TERM):")
            yield Input(placeholder="15", id="signal-input", value="15")
            yield Static("Esc cancel · Enter send", id="signal-hint")
            with Horizontal(id="signal-buttons"):
                yield Button("Cancel", id="signal-no", variant="default")
                yield Button("Send", id="signal-yes", variant="warning")

    def on_mount(self) -> None:
        self.query_one("#signal-input", Input).focus()

    def action_cancel(self) -> None:
        self.dismiss(None)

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
