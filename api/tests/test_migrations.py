from pathlib import Path
from datetime import datetime, timedelta

import pytest
from alembic import command
from alembic.config import Config
from sqlmodel import Session, select

from account.schemas import Group, User, UserGroupLink, RefreshToken
from database.db import engine
from database.init_db import create_db_and_tables


@pytest.mark.parametrize("assigned_doctor", [False, True])
def test_existing_data_survives_migration(client, assigned_doctor):
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.downgrade(config, "0001")
    with Session(engine) as session:
        session.add(Group(id=1, name="doctor"))
        user = User(username="legacy", email="legacy@example.org", name="Legacy", surname="User", hashed_password="existing-hash")
        session.add(user)
        session.commit()
        user_id = user.id
        session.add(UserGroupLink(user_id=user_id, group_id=1 if assigned_doctor else 0))
        session.add(RefreshToken(user_id=user_id, token_hash="existing-token", expires_at=datetime.now() + timedelta(days=1)))
        session.commit()
    with pytest.raises(RuntimeError, match="migrations required"):
        create_db_and_tables()
    command.upgrade(config, "head")
    command.check(config)
    with Session(engine) as session:
        assert session.get(User, user_id).hashed_password == "existing-hash"
        assert len(session.exec(select(RefreshToken)).all()) == 1
        assert (session.get(Group, 1) is not None) == assigned_doctor
        # Raw SQL verifies database cascades independently of ORM relationships.
        from sqlalchemy import delete
        session.execute(delete(User).where(User.id == user_id))
        session.commit()
        assert not session.exec(select(RefreshToken)).all()
        assert not session.exec(select(UserGroupLink)).all()
