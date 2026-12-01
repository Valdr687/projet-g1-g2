import os
from pathlib import Path
import tempfile

# Never point tests at an application database.
TEST_ROOT = Path(tempfile.mkdtemp(prefix="vauban-tests-"))
os.environ["SECRET_KEY"] = "test-key-for-vauban-only-32-characters"
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{TEST_ROOT / 'test.db'}")
os.environ["UPLOAD_DIR"] = str(TEST_ROOT / "uploads")
os.environ["ACCOUNT_VALIDATION"] = "true"
os.environ["DEMO_STEP_DELAY"] = "0"

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from config import limiter
from database.db import engine
from database.init_db import create_db_and_tables
from main import app


@pytest.fixture
def client():
    SQLModel.metadata.drop_all(engine)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS alembic_version"))
    command.upgrade(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")), "head")
    create_db_and_tables()
    limiter.enabled = False
    with TestClient(app) as client:
        yield client
    SQLModel.metadata.drop_all(engine)


@pytest.fixture
def session(client):
    with Session(engine) as session:
        yield session
