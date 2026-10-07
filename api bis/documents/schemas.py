from datetime import datetime, timezone
from sqlmodel import Field, SQLModel
from pydantic import NaiveDatetime
from uuid import uuid4, UUID


# Documents definition
class DocumentBase(SQLModel):
    name: str = Field(min_length=1, max_length=255)
    size: int = Field(default=0, ge=0)  # Size in bytes
    icon: str = Field(default="document", max_length=100)


class Document(DocumentBase, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    owner_id: UUID = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    # True when produced by the system (e.g. an exported report), False when added by the user
    generated: bool = False
    created_at: NaiveDatetime = Field(
        default_factory=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )


class DocumentPublic(DocumentBase):
    id: UUID
    generated: bool
    created_at: NaiveDatetime


class DocumentCreate(DocumentBase):
    pass
