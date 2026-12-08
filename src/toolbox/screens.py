from dataclasses import dataclass

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input


@dataclass
class TaskCreate:
    title: str
    progress: int
    goal: int


class NewTaskScreen(ModalScreen[TaskCreate | None]):
    BINDINGS = [("escape", "cancel", "Cancel")]

    def compose(self) -> ComposeResult:
        with Vertical(id="new-task-dialog"):
            yield Input(placeholder="Task title", id="task-title")
            yield Input(placeholder="Task progress", value="0", id="task-progress")
            yield Input(placeholder="Task goal", value="1", id="task-goal")
            yield Button("Create task", id="confirm", variant="primary")

    def on_mount(self) -> None:
        self.query_one("#task-title", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.submit()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.submit()

    def submit(self) -> None:
        title = self.query_one("#task-title", Input).value.strip()
        progress = int(self.query_one("#task-progress", Input).value.strip())
        goal = int(self.query_one("#task-goal", Input).value.strip())

        if title:
            self.dismiss(TaskCreate(title, progress, goal))

    def action_cancel(self) -> None:
        self.dismiss(None)
