from datetime import datetime

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(unique=True)
    progress: Mapped[int] = mapped_column(default=0)
    goal: Mapped[int] = mapped_column(default=1)
    deadline: Mapped[datetime | None] = mapped_column(nullable=True)
