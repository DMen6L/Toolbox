from functools import partial

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from textual import work
from textual.app import App, ComposeResult
from textual.widgets import DataTable

from toolbox.consts import APP_CSS_PATH
from toolbox.database import engine, initialize_database
from toolbox.models import Task
from toolbox.screens import TaskFormScreen, TaskFormData


class TaskTable(DataTable[str]):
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
        ("e", "update_task", "Update task data"),
        ("d", "delete_task", "Delete a task"),
    ]
    tasks: dict[str, Task] = {}

    # Helpers
    def get_current_task_id(self) -> int | None:
        table = self.query_one("#tasks", TaskTable)

        if table.row_count == 0:
            return None

        row_key, _ = table.coordinate_to_cell_key(table.cursor_coordinate)
        return int(row_key.value) if row_key.value is not None else None

    # Build the interface and handle startup
    def compose(self) -> ComposeResult:
        yield TaskTable(id="tasks", cursor_type="row", zebra_stripes=True)

    def on_mount(self) -> None:
        table = self.query_one("#tasks", TaskTable)
        table.add_column("Progress", key="progress")
        table.add_column("Title", key="title")
        table.add_column("Deadline", key="deadline")
        self.load_tasks()

    # User actions and dialog callbacks
    def action_add_task(self) -> None:
        self.push_screen(TaskFormScreen(None), self.handle_new_task)

    def handle_new_task(self, new_task: TaskFormData | None) -> None:
        if new_task is not None:
            self.add_task(new_task)

    def action_check_task(self) -> None:
        task_id = self.get_current_task_id()
        if task_id is not None:
            self.check_task(task_id)

    def action_update_task(self) -> None:
        task_id = self.get_current_task_id()
        if task_id is None:
            return

        task = self.tasks.get(str(task_id))

        if task is None:
            return

        self.push_screen(
            TaskFormScreen(
                TaskFormData(
                    title=task.title,
                    progress=task.progress,
                    goal=task.goal,
                    deadline=task.deadline,
                )
            ),
            partial(self.handle_update_task, task_id),
        )

    def handle_update_task(self, task_id: int, data: TaskFormData | None) -> None:
        if data is not None:
            self.update_task(task_id, data)

    def action_delete_task(self) -> None:
        task_id = self.get_current_task_id()
        if task_id is not None:
            self.delete_task(task_id)

    # Background work
    @work(thread=True)
    def load_tasks(self) -> None:
        with Session(engine) as session:
            task_list = list(session.scalars(select(Task).order_by(Task.id)))
            for task in task_list:
                self.tasks[str(task.id)] = task
        self.call_from_thread(self.list_tasks)

    @work(thread=True)
    def add_task(self, new_task: TaskFormData) -> None:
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
    def update_task(self, task_id: int, data: TaskFormData) -> None:
        with Session(engine) as session:
            task = session.get(Task, task_id)

            if task is None:
                return

            task.title = data.title
            task.progress = data.progress
            task.goal = data.goal
            task.deadline = data.deadline
            session.commit()

        self.call_from_thread(self.show_task_updated, task_id, data)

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
        table = self.query_one("#tasks", TaskTable)
        table.clear()

        for _, task in self.tasks.items():
            table.add_row(
                status(task),
                task.title,
                task.deadline.strftime("%Y-%m-%d %H:%M") if task.deadline else "-",
                key=str(task.id),
            )

    async def append_task(self, task: Task) -> None:
        self.tasks[str(task.id)] = task

        table = self.query_one("#tasks", TaskTable)
        table.add_row(
            status(task),
            task.title,
            task.deadline.strftime("%Y-%m-%d %H:%M") if task.deadline else "-",
            key=str(task.id),
        )

    def show_task_completed(self, task_id: int) -> None:
        table = self.query_one("#tasks", TaskTable)
        task = self.tasks[str(task_id)]
        if not completed(task.progress, task.goal):
            task.progress += 1
        table.update_cell(str(task_id), "progress", status(task))

    def show_task_updated(self, task_id: int, data: TaskFormData) -> None:
        table = self.query_one("#tasks", TaskTable)
        task = self.tasks.get(str(task_id))

        if task is None:
            return

        task.title = data.title
        task.progress = data.progress
        task.goal = data.goal
        task.deadline = data.deadline

        deadline = task.deadline
        deadline_text = (
            deadline.strftime("%Y-%m-%d %H:%M") if deadline is not None else "-"
        )

        table.update_cell(str(task_id), "title", task.title)
        table.update_cell(str(task_id), "progress", status(task))
        table.update_cell(str(task_id), "deadline", deadline_text)

    async def show_task_delete(self, task_id: int) -> None:
        table = self.query_one("#tasks", TaskTable)
        table.remove_row(str(task_id))
        self.tasks.pop(str(task_id))


def completed(progress: int, goal: int) -> bool:
    return progress >= goal


def status(task: Task) -> str:
    return (
        r"\[x]"
        if completed(task.progress, task.goal)
        else f"{task.progress}/{task.goal}"
    )


def main() -> None:
    initialize_database()
    ToolboxApp().run()


if __name__ == "__main__":
    main()
