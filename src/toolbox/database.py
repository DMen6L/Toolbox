from sqlalchemy import URL, create_engine

from toolbox.consts import DATABASE_PATH
from toolbox.models import Base

engine = create_engine(URL.create("sqlite", database=str(DATABASE_PATH)))


def initialize_database() -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
