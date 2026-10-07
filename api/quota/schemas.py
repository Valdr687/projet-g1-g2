from datetime import date
from sqlmodel import Field, SQLModel, UniqueConstraint
from uuid import UUID


# Quota of a user on the current period (one row per user, created on first use)
class Quota(SQLModel, table=True):
    user_id: UUID = Field(foreign_key="user.id", primary_key=True, ondelete="CASCADE")
    limit: int = Field(gt=0)
    utilisation: int = Field(default=0, ge=0)
    reset_date: date


# Daily consumption history
class UsagePoint(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("user_id", "date"),)

    id: int | None = Field(default=None, primary_key=True)
    user_id: UUID = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    date: date
    utilisation: int = Field(default=0, ge=0)


class UsagePointPublic(SQLModel):
    date: date
    utilisation: int


class QuotaPublic(SQLModel):
    limit: int
    utilisation: int
    reset_date: date
    history: list[UsagePointPublic] = []


class QuotaUpdate(SQLModel):
    """Admin update schema — changes the limit of a single user."""
    limit: int = Field(gt=0)
