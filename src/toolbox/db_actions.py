from sqlalchemy.orm import Session

from toolbox.database import engine
from toolbox.models import Task
from toolbox.screens import TaskFormData


def add_task(data: TaskFormData) -> Task:
    with Session(engine, expire_on_commit=False) as session:
        task = Task(
            title=data.title,
            progress=data.progress,
            goal=data.goal,
            deadline=data.deadline,
        )
        session.add(task)
        session.commit()
    return task


def check_task(id: int) -> bool:
    with Session(engine) as session:
        task = session.get(Task, id)

        if task is None or task.progress >= task.goal:
            return False

        task.progress += 1
        session.commit()
    return True


def update_task(data: TaskFormData, id: int) -> bool:
    with Session(engine) as session:
        task = session.get(Task, id)

        if task is None:
            return False

        task.title = data.title
        task.progress = data.progress
        task.goal = data.goal
        task.deadline = data.deadline
        session.commit()
    return True


def delete_task(id: int) -> bool:
    with Session(engine) as session:
        task = session.get(Task, id)

        if task is None:
            return False

        session.delete(task)
        session.commit()
    return True
