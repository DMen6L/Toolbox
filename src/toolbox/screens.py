from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input


class NewTaskScreen(ModalScreen[str | None]):
    BINDINGS = [("escape", "cancel", "Cancel")]

    def compose(self) -> ComposeResult:
        with Vertical(id="new-task-dialog"):
            yield Input(placeholder="Task title", id="task-title")
            yield Button("Create task", id="confirm", variant="primary")

    def on_mount(self) -> None:
        self.query_one("#task-title", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.submit_title()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.submit_title()

    def submit_title(self) -> None:
        title = self.query_one("#task-title", Input).value.strip()

        if title:
            self.dismiss(title)

    def action_cancel(self) -> None:
        self.dismiss(None)
