from datetime import date
from sqlmodel import Field, SQLModel, UniqueConstraint
from uuid import UUID


# Quota plan shared by all users (single row, created on first use from the settings)
class QuotaPlanBase(SQLModel):
    limit: int = Field(gt=0)  # Searches allowed per period
    reset_days: int = Field(gt=0)  # Length of a period


class QuotaPlan(QuotaPlanBase, table=True):
    id: int | None = Field(default=1, primary_key=True)


class QuotaPlanPublic(QuotaPlanBase):
    pass


class QuotaPlanUpdate(SQLModel):
    limit: int | None = Field(default=None, gt=0)
    reset_days: int | None = Field(default=None, gt=0)


# Consumption of a user on the current period (one row per user, created on first use)
class Quota(SQLModel, table=True):
    user_id: UUID = Field(foreign_key="user.id", primary_key=True, ondelete="CASCADE")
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
