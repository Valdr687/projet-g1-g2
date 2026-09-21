from datetime import date, datetime, timezone
from typing import Optional
from uuid import UUID, uuid4
from sqlmodel import Field, Relationship, SQLModel, create_engine

# Importation directe des schémas Pydantic pour hériter sans duplication
from account.schemas import UsagePoint, UserBase
from conversations.schemas import ConversationBase, MessageBase
from documents.schemas import FileBase

# -------------------------------------------------------------
# 1. Table d'association Plusieurs-à-Plusieurs Message <-> File
# -------------------------------------------------------------
class MessageAttachment(SQLModel, table=True):
    __tablename__ = "message_attachments"

    message_id: UUID = Field(
        foreign_key="messages.id", primary_key=True, ondelete="CASCADE"
    )
    document_id: UUID = Field(
        foreign_key="documents.id", primary_key=True, ondelete="CASCADE"
    )


# -------------------------------------------------------------
# 2. Table Utilisateurs (hérite des champs de UserBase)
# -------------------------------------------------------------
class UserRecord(UserBase, SQLModel, table=True):
    __tablename__ = "users"

    # Clé primaire et données propres à la persistance
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    quota_limit: int = Field(default=100)
    quota_utilisation: int = Field(default=0)
    quota_reset_date: Optional[date] = Field(default=None)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    # Relations ORM
    conversations: list["ConversationRecord"] = Relationship(back_populates="user")
    documents: list["FileRecord"] = Relationship(back_populates="owner_user")
    usage_history: list["UsageHistoryRecord"] = Relationship(back_populates="user")


# -------------------------------------------------------------
# 3. Table Historique de consommation (hérite de UsagePoint)
# -------------------------------------------------------------
class UsageHistoryRecord(UsagePoint, SQLModel, table=True):
    __tablename__ = "usage_history"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: UUID = Field(
        foreign_key="users.id", ondelete="CASCADE", index=True
    )

    user: Optional[UserRecord] = Relationship(back_populates="usage_history")


# -------------------------------------------------------------
# 4. Table Documents (hérite des champs de FileBase)
# -------------------------------------------------------------
class FileRecord(FileBase, SQLModel, table=True):
    __tablename__ = "documents"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    owner: Optional[UUID] = Field(
        default=None, foreign_key="users.id", ondelete="SET NULL", index=True
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    owner_user: Optional[UserRecord] = Relationship(back_populates="documents")


# -------------------------------------------------------------
# 5. Table Conversations (hérite des champs de ConversationBase)
# -------------------------------------------------------------
class ConversationRecord(ConversationBase, SQLModel, table=True):
    __tablename__ = "conversations"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: Optional[UUID] = Field(
        default=None, foreign_key="users.id", ondelete="CASCADE", index=True
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    user: Optional[UserRecord] = Relationship(back_populates="conversations")
    messages: list["MessageRecord"] = Relationship(back_populates="conversation")


# -------------------------------------------------------------
# 6. Table Messages (hérite des champs de MessageBase)
# -------------------------------------------------------------
class MessageRecord(MessageBase, SQLModel, table=True):
    __tablename__ = "messages"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    conversation_id: UUID = Field(
        foreign_key="conversations.id", ondelete="CASCADE", index=True
    )

    conversation: Optional[ConversationRecord] = Relationship(
        back_populates="messages"
    )
    attachments: list[FileRecord] = Relationship(link_model=MessageAttachment)


# -------------------------------------------------------------
# Configuration Moteur de BD PostgreSQL (avec fallback SQLite si pas de driver)
# -------------------------------------------------------------
import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://vauban_user:secretpassword@localhost:5432/vauban_db",
)

try:
    engine = create_engine(DATABASE_URL, echo=False)
except Exception:
    # Fallback pour le développement local si le driver PostgreSQL n'est pas installé
    engine = create_engine("sqlite:///vauban.db", echo=False)


def create_db_and_tables():
    """Initialise les tables dans la base de données si elles n'existent pas."""
    SQLModel.metadata.create_all(engine)
