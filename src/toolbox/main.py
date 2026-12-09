from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from textual import work
from textual.app import App, ComposeResult
from textual.widgets import Label, ListItem, ListView

from toolbox.consts import APP_CSS_PATH
from toolbox.database import engine, initialize_database
from toolbox.models import Task
from toolbox.screens import NewTaskScreen, TaskCreate


class TaskList(ListView):
    BINDINGS = [
        ("j", "cursor_down", "Next task"),
        ("k", "cursor_up", "Previous task"),
    ]


class ToolboxApp(App[None]):
    # Configuration
    TITLE = "Toolbox"
    CSS_PATH = str(APP_CSS_PATH)
    BINDINGS = [
        ("q", "quit", "Quit"),
        ("a", "add_task", "Add New task"),
        ("x", "check_task", "Check task as done"),
        ("d", "delete_task", "Delete a task"),
    ]
    tasks: list[Task] = []

    # Build the interface and handle startup
    def compose(self) -> ComposeResult:
        yield TaskList(
            ListItem(Label("No tasks yet.")),
            id="tasks",
        )

    def on_mount(self) -> None:
        self.load_tasks()

    # User actions and dialog callbacks
    def action_add_task(self) -> None:
        self.push_screen(NewTaskScreen(), self.handle_new_task)

    def handle_new_task(self, new_task: TaskCreate | None) -> None:
        if new_task is not None:
            self.add_task(new_task)

    def action_check_task(self) -> None:
        task_list = self.query_one("#tasks", TaskList)
        index = task_list.index

        if index is None:
            return

        task_id = self.tasks[index].id

        self.check_task(task_id)

    def action_delete_task(self) -> None:
        task_list = self.query_one("#tasks", TaskList)
        index = task_list.index

        if index is None:
            return

        task_id = self.tasks[index].id

        self.delete_task(task_id)

    # Background work
    @work(thread=True)
    def load_tasks(self) -> None:
        with Session(engine) as session:
            self.tasks = list(session.scalars(select(Task).order_by(Task.id)))
        self.call_from_thread(self.list_tasks)

    @work(thread=True)
    def add_task(self, new_task: TaskCreate) -> None:
        try:
            with Session(engine, expire_on_commit=False) as session:
                task = Task(
                    title=new_task.title,
                    progress=new_task.progress,
                    goal=new_task.goal,
                    deadline=new_task.deadline,
                )
                session.add(task)
                session.commit()
        except SQLAlchemyError as error:
            self.log.error(f"Task creation failed: {error}")
            return

        self.call_from_thread(self.append_task, task)

    @work(thread=True)
    def check_task(self, task_id: int) -> None:
        try:
            with Session(engine) as session:
                task = session.get(Task, task_id)

                if task is None:
                    return

                if task.progress >= task.goal:
                    return

                task.progress += 1
                session.commit()
        except SQLAlchemyError as error:
            self.log.error(f"Task update failed: {error}")
            return

        self.call_from_thread(self.show_task_completed, task_id)

    @work(thread=True)
    def delete_task(self, task_id: int) -> None:
        try:
            with Session(engine) as session:
                task = session.get(Task, task_id)

                if task is None:
                    return

                session.delete(task)
                session.commit()
        except SQLAlchemyError as error:
            self.log.error(f"Task deletion failed: {error}")
            return

        self.call_from_thread(self.show_task_delete, task_id)

    # Update the interface
    async def list_tasks(self) -> None:
        task_list = self.query_one("#tasks", TaskList)

        await task_list.clear()
        await task_list.extend(
            ListItem(
                Label(
                    task_str(task),
                    markup=False,
                )
            )
            for task in self.tasks
        )

        if self.tasks:
            task_list.index = 0

    async def append_task(self, task: Task) -> None:
        self.tasks.append(task)

        task_list = self.query_one("#tasks", TaskList)
        await task_list.append(
            ListItem(
                Label(
                    task_str(task),
                    markup=False,
                )
            )
        )

        if task_list.index is None:
            task_list.index = 0

    def show_task_completed(self, task_id: int) -> None:
        task_list = self.query_one("#tasks", TaskList)

        for index, task in enumerate(self.tasks):
            if task.id == task_id:
                if task.progress >= task.goal:
                    return

                task.progress += 1

                item = task_list.children[index]
                item.query_one(Label).update(task_str(task))
                return

    async def show_task_delete(self, task_id: int) -> None:
        task_list = self.query_one("#tasks", TaskList)

        for index, task in enumerate(self.tasks):
            if task.id == task_id:
                self.tasks.pop(index)
                await task_list.pop(index)
                return


def completed(progress: int, goal: int) -> bool:
    return progress >= goal


def task_str(task: Task) -> str:
    status = (
        "[x]" if completed(task.progress, task.goal) else f"{task.progress}/{task.goal}"
    )
    return f"{status} {task.title} {task.deadline}"


if __name__ == "__main__":
    initialize_database()
    ToolboxApp().run()
