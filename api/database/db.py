# database/db.py
from typing import Annotated
from fastapi import Depends
from sqlmodel import Session, create_engine
from sqlalchemy import event
from config import settings

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

# psycopg 3 is the supported PostgreSQL driver, including plain PostgreSQL URLs.
database_url = settings.DATABASE_URL
if database_url.startswith(("postgresql://", "postgres://")):
    database_url = "postgresql+psycopg://" + database_url.split("://", 1)[1]
engine = create_engine(database_url, connect_args=connect_args)

if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()



def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]