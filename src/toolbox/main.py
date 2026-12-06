from sqlalchemy import select
from sqlalchemy.orm import Session
from textual import work
from textual.app import App, ComposeResult
from textual.widgets import Button, Label

from toolbox.consts import APP_CSS_PATH
from toolbox.database import engine, initialize_database
from toolbox.models import Task


class ToolboxApp(App[None]):
    TITLE = "Toolbox"
    CSS_PATH = str(APP_CSS_PATH)

    def compose(self) -> ComposeResult:
        yield Label("Hello to my app", id="status")
        yield Button("Load Tasks", id="add_button")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.load_tasks()

    @work(thread=True)
    def add_task(self) -> None:
        with Session(engine) as session:
            task = Task(title="New Task")
            session.add(task)
            session.commit()

    @work(thread=True)
    def load_tasks(self) -> None:
        with Session(engine) as session:
            titles = list(session.scalars(select(Task.title).order_by(Task.id)))
        self.call_from_thread(self.list_tasks, titles)

    def list_tasks(self, titles: list[str]) -> None:
        text = "\n".join(titles) if titles else "No tasks yet."
        self.query_one("#status", Label).update(text)


if __name__ == "__main__":
    initialize_database()
    ToolboxApp().run()
