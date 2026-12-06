from sqlalchemy import create_engine

from toolbox.models import Base

engine = create_engine("sqlite:///tasks.db")


def initialize_database() -> None:
    Base.metadata.create_all(engine)
