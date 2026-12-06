from sqlalchemy import select
from sqlalchemy.orm import Session
from textual import work
from textual.app import App, ComposeResult
from textual.widgets import Label, ListItem, ListView

from toolbox.consts import APP_CSS_PATH
from toolbox.database import engine, initialize_database
from toolbox.models import Task


class TaskList(ListView):
    BINDINGS = [
        ("j", "cursor_down", "Next task"),
        ("k", "cursor_up", "Previous task"),
    ]


class ToolboxApp(App[None]):
    TITLE = "Toolbox"
    CSS_PATH = str(APP_CSS_PATH)
    BINDINGS = [
        ("q", "quit", "Quit"),
    ]

    def compose(self) -> ComposeResult:
        yield TaskList(
            ListItem(Label("No tasks yet.")),
            id="tasks",
        )

    def on_mount(self) -> None:
        self.load_tasks()

    @work(thread=True)
    def load_tasks(self) -> None:
        with Session(engine) as session:
            titles = list(session.scalars(select(Task.title).order_by(Task.id)))
        self.call_from_thread(self.list_tasks, titles)

    async def list_tasks(self, titles: list[str]) -> None:
        task_list = self.query_one("#tasks", TaskList)

        await task_list.clear()
        await task_list.extend(ListItem(Label(title, markup=False)) for title in titles)

        if titles:
            task_list.index = 0


if __name__ == "__main__":
    initialize_database()
    ToolboxApp().run()
