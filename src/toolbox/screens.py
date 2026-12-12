from dataclasses import dataclass
from datetime import datetime

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label


@dataclass
class TaskFormData:
    title: str
    progress: int
    goal: int
    deadline: datetime | None


class TaskFormScreen(ModalScreen[TaskFormData | None]):
    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, initial: TaskFormData | None) -> None:
        super().__init__()
        self.initial = initial
        self.is_editing = initial is not None

    def compose(self) -> ComposeResult:
        data = self.initial
        deadline_text = (
            data.deadline.strftime("%Y-%m-%d %H:%M") if data and data.deadline else ""
        )
        with Vertical(id="new-task-dialog"):
            yield Input(
                placeholder="Task title",
                value=data.title if data else "",
                id="task-title",
            )
            yield Input(
                placeholder="Task progress",
                value=str(data.progress) if data else "0",
                id="task-progress",
            )
            yield Input(
                placeholder="Task goal",
                value=str(data.goal) if data else "1",
                id="task-goal",
            )
            yield Label("Deadline — local time, YYYY-MM-DD HH:MM")
            yield Input(
                placeholder="Leave blank for no deadline",
                value=deadline_text,
                id="task-deadline",
            )
            yield Button(
                "Save changes" if self.is_editing else "Create task",
                id="confirm",
                variant="primary",
            )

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
                TaskFormData(
                    title,
                    progress,
                    goal,
                    deadline,
                )
            )

    def action_cancel(self) -> None:
        self.dismiss(None)
