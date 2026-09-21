from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4
from pydantic import BaseModel, Field

from documents.schemas import File


# Rôle / Type du message (envoyé par l'utilisateur ou reçu du système)
class TypeMessage(str, Enum):
    sent = "sent"
    received = "received"


# Propriétés de base d'un message partagées avec la base de données
class MessageBase(BaseModel):
    type: TypeMessage
    content: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# Schéma complet d'un message utilisé dans l'API (avec ses pièces jointes résolues)
class Message(MessageBase):
    id: UUID = Field(default_factory=uuid4)
    attachments: list[File] = Field(default_factory=list)


# Propriétés de base d'une conversation partagées avec la base de données
class ConversationBase(BaseModel):
    name: str = Field(default="Nouvelle conversation")


# Schéma complet d'une conversation utilisé dans l'API (avec historique des messages)
class Conversation(ConversationBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    messages: list[Message] = Field(default_factory=list)


# Schémas pour les requêtes de l'API (création)
class MessageCreate(BaseModel):
    content: str
    attachments_ids: list[UUID] = Field(default_factory=list)


class ConversationCreate(ConversationBase):
    pass