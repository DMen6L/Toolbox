import asyncio
from functools import partial
from typing import override

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from textual import work
from textual.app import App, ComposeResult
from textual.widgets import DataTable

from toolbox import db_actions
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
        table: TaskTable = self.query_one("#tasks", TaskTable)

        if table.row_count == 0:
            return None

        row_key, _ = table.coordinate_to_cell_key(table.cursor_coordinate)
        return int(row_key.value) if row_key.value is not None else None

    # Build the interface and handle startup
    @override
    def compose(self) -> ComposeResult:
        yield TaskTable(id="tasks", cursor_type="row", zebra_stripes=True)

    def on_mount(self) -> None:
        table = self.query_one("#tasks", TaskTable)
        _ = table.add_column("Progress", key="progress")
        _ = table.add_column("Title", key="title")
        _ = table.add_column("Deadline", key="deadline")
        _ = self.load_tasks()

    # User actions and dialog callbacks
    @work
    async def action_add_task(self) -> None:
        # Get the task creation window reply
        data = await self.push_screen_wait(TaskFormScreen(None))
        if data is None:
            return

        # Actually load task into the database
        try:
            new_task = await asyncio.to_thread(db_actions.add_task, data)
        except SQLAlchemyError as error:
            self.log.error(f"Task creation failed: {error}")
            return

        # Get the key and load the new task if needed
        key = str(new_task.id)
        # Reading deadline as a string
        deadline = new_task.deadline
        deadline_text = deadline.strftime("%Y-%m-%d %H:%M") if deadline else "-"

        if key not in self.tasks:
            self.tasks[key] = new_task
            _ = self.query_one("#tasks", TaskTable).add_row(
                status(new_task),
                new_task.title,
                deadline_text,
                key=key,
            )

    @work
    async def action_check_task(self) -> None:
        task_id = self.get_current_task_id()
        if task_id is None:
            return

        try:
            checked = await asyncio.to_thread(db_actions.check_task, task_id)
        except SQLAlchemyError as error:
            self.log.error(f"Task update failed: {error}")
            return

        key = str(task_id)
        if key in self.tasks and checked:
            self.tasks[key].progress += 1
            _ = self.query_one("#tasks", TaskTable).update_cell(
                key,
                "progress",
                status(
                    self.tasks[key],
                ),
            )

    @work
    async def action_update_task(self) -> None:
        task_id = self.get_current_task_id()
        if task_id is None:
            return

        task = self.tasks.get(str(task_id))

        if task is None:
            return

        data = await self.push_screen_wait(
            TaskFormScreen(
                TaskFormData(
                    title=task.title,
                    progress=task.progress,
                    goal=task.goal,
                    deadline=task.deadline,
                )
            )
        )

        if data is None:
            return

        try:
            updated = await asyncio.to_thread(db_actions.update_task, data, task_id)
        except SQLAlchemyError as error:
            self.log.error(f"Task update failed: {error}")
            return

        key = str(task_id)

        if key in self.tasks and updated:
            task.title = data.title
            task.progress = data.progress
            task.goal = data.goal
            task.deadline = data.deadline

            deadline = task.deadline
            deadline_text = deadline.strftime("%Y-%m-%d %H:%M") if deadline else "-"

            table = self.query_one("#tasks", TaskTable)

            table.update_cell(key, "title", task.title)
            table.update_cell(key, "progress", status(task))
            table.update_cell(key, "deadline", deadline_text)

    @work
    async def action_delete_task(self) -> None:
        task_id = self.get_current_task_id()
        if task_id is None:
            return

        try:
            deleted = await asyncio.to_thread(db_actions.delete_task, task_id)
        except SQLAlchemyError as error:
            self.log.error(f"Task deletion failed: {error}")
            return

        key = str(task_id)

        if key in self.tasks and deleted:
            self.tasks.pop(key)
            self.query_one("#tasks", TaskTable).remove_row(key)

    # Background work
    @work(thread=True)
    def load_tasks(self) -> None:
        with Session(engine) as session:
            task_list: list[Task] = list(
                session.scalars(select(Task).order_by(Task.id))
            )
            for task in task_list:
                self.tasks[str(task.id)] = task
        self.call_from_thread(self.list_tasks)

    # Update the interface
    async def list_tasks(self) -> None:
        table = self.query_one("#tasks", TaskTable)
        _ = table.clear()

        for task in self.tasks.values():
            _ = table.add_row(
                status(task),
                task.title,
                task.deadline.strftime("%Y-%m-%d %H:%M") if task.deadline else "-",
                key=str(task.id),
            )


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
