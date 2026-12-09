from dataclasses import dataclass
from datetime import datetime

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label


@dataclass
class TaskCreate:
    title: str
    progress: int
    goal: int
    deadline: datetime | None


class NewTaskScreen(ModalScreen[TaskCreate | None]):
    BINDINGS = [("escape", "cancel", "Cancel")]

    def compose(self) -> ComposeResult:
        with Vertical(id="new-task-dialog"):
            yield Input(placeholder="Task title", id="task-title")
            yield Input(placeholder="Task progress", value="0", id="task-progress")
            yield Input(placeholder="Task goal", value="1", id="task-goal")
            yield Label("Deadline — local time, YYYY-MM-DD HH:MM")
            yield Input(
                placeholder="Leave blank for no deadline",
                id="task-deadline",
            )
            yield Button("Create task", id="confirm", variant="primary")

    def on_mount(self) -> None:
        self.query_one("#task-title", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.submit()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.submit()

    def submit(self) -> None:
        raw_deadline = self.query_one("#task-deadline", Input).value.strip()

        try:
            deadline = (
                datetime.strptime(raw_deadline, "%Y-%m-%d %H:%M")
                if raw_deadline
                else None
            )
        except ValueError:
            self.notify(
                "Enter a valid deadline, for example 2026-12-15 18:30",
                severity="error",
            )
            self.query_one("#task-deadline", Input).focus()
            return

        title = self.query_one("#task-title", Input).value.strip()
        progress = int(self.query_one("#task-progress", Input).value.strip())
        goal = int(self.query_one("#task-goal", Input).value.strip())

        if title:
            self.dismiss(
                TaskCreate(
                    title,
                    progress,
                    goal,
                    deadline,
                )
            )

    def action_cancel(self) -> None:
        self.dismiss(None)
