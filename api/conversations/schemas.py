from datetime import datetime, timezone
from enum import Enum
from sqlmodel import Column, Field, JSON, Relationship, SQLModel
from pydantic import BaseModel, NaiveDatetime
from uuid import uuid4, UUID

from documents.schemas import Document, DocumentPublic

DEFAULT_CONVERSATION_NAME = "Nouvelle conversation"


def _utcnow() -> datetime:
    """Return current UTC time as a naive datetime (SQLite compatibility)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Links messages and their attached documents
class MessageAttachment(SQLModel, table=True):
    message_id: UUID = Field(foreign_key="message.id", primary_key=True, ondelete="CASCADE")
    document_id: UUID = Field(foreign_key="document.id", primary_key=True, ondelete="CASCADE")


# Messages definition
class MessageType(str, Enum):
    sent = "sent"  # Written by the user
    received = "received"  # Answer of the system


class MessageBase(SQLModel):
    type: MessageType
    content: str


class Message(MessageBase, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    conversation_id: UUID = Field(foreign_key="conversation.id", index=True, ondelete="CASCADE")
    timestamp: NaiveDatetime = Field(default_factory=_utcnow, index=True)
    # Search report attached to an answer: {"synthese": str, "entreprises": [...]}
    report: dict | None = Field(default=None, sa_column=Column(JSON))
    conversation: "Conversation" = Relationship(back_populates="messages")
    attachments: list[Document] = Relationship(link_model=MessageAttachment)


class MessagePublic(MessageBase):
    id: UUID
    timestamp: NaiveDatetime
    report: dict | None = None
    attachments: list[DocumentPublic] = []


class MessageCreate(SQLModel):
    content: str = Field(min_length=1, max_length=4000)
    attachments_ids: list[UUID] = []


class MessageExchange(BaseModel):
    """A user message and the answer of the system."""
    sent: MessagePublic
    received: MessagePublic


# Conversations definition
class ConversationBase(SQLModel):
    name: str = Field(default=DEFAULT_CONVERSATION_NAME, min_length=1, max_length=255)


class Conversation(ConversationBase, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    created_at: NaiveDatetime = Field(default_factory=_utcnow)
    updated_at: NaiveDatetime = Field(default_factory=_utcnow)
    messages: list[Message] = Relationship(
        back_populates="conversation",
        cascade_delete=True,
        sa_relationship_kwargs={"order_by": "Message.timestamp"},
    )


class ConversationPublic(ConversationBase):
    id: UUID
    created_at: NaiveDatetime
    updated_at: NaiveDatetime


class ConversationPublicWithMessages(ConversationPublic):
    messages: list[MessagePublic] = []


class ConversationCreate(ConversationBase):
    pass


class ConversationUpdate(SQLModel):
    name: str = Field(min_length=1, max_length=255)
