# database/init_db.py
from sqlmodel import Session, SQLModel
from database.db import engine

# Import all models so SQLModel registers their tables before creating them
from account.schemas import User, Group, UserGroupLink, RefreshToken
from documents.schemas import Document
from conversations.schemas import Conversation, Message, MessageAttachment
from quota.schemas import Quota, QuotaPlan, UsagePoint
from admin.schemas import InstanceConfig


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

    default_groups = [
        Group(name="user", id=0),
        Group(name="doctor", id=1),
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
