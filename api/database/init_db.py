# database/init_db.py
from pathlib import Path
from sqlalchemy import text
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlmodel import Session
from database.db import engine

# Import all models so Alembic can compare the complete schema
from account.schemas import User, Group, UserGroupLink, RefreshToken
from documents.schemas import Document
from conversations.schemas import Conversation, Message, MessageAttachment
from quota.schemas import Quota, QuotaPlan, UsagePoint
from admin.schemas import InstanceConfig


def create_db_and_tables():
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    head = ScriptDirectory.from_config(config).get_current_head()
    with engine.connect() as connection:
        current = MigrationContext.configure(connection).get_current_revision()
    if current != head:
        raise RuntimeError("Database migrations required: run `uv run alembic upgrade head` (see api/README.md for existing databases)")

    default_groups = [
        Group(name="user", id=0),
        Group(name="admin", id=2),
    ]

    with Session(engine) as session:
        for group in default_groups:
            # Check if group exists to prevent duplicate insertion errors on subsequent runs
            existing_group = session.get(Group, group.id)
            if not existing_group:
                session.add(group)
                session.commit()
                session.refresh(group)

        if engine.dialect.name == "postgresql":
            # Explicit reserved IDs must not collide with subsequent generated IDs.
            session.execute(text("SELECT setval(pg_get_serial_sequence('\"group\"', 'id'), (SELECT GREATEST(MAX(id), 1) FROM \"group\"))"))
            session.commit()
