from datetime import datetime, timezone
from sqlmodel import Field, Relationship, SQLModel
from pydantic import BaseModel, EmailStr, NaiveDatetime
from uuid import uuid4, UUID


# Links groups and users
class UserGroupLink(SQLModel, table=True):
    user_id: UUID | None = Field(default=None, foreign_key="user.id", ondelete="CASCADE", primary_key=True)
    group_id: int = Field(default=0, foreign_key="group.id", ondelete="CASCADE", primary_key=True)


# Manage groups
class GroupBase(SQLModel):
    name: str = Field(index=True, unique=True)


class Group(GroupBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    users: list["User"] = Relationship(back_populates="groups", link_model=UserGroupLink)


class GroupPublic(GroupBase):
    id: int


class GroupCreate(GroupBase):
    pass


# Users definition
class UserBase(SQLModel):
    username: str = Field(index=True, unique=True, min_length=3, max_length=32)
    email: EmailStr = Field(index=True, unique=True)
    name: str = Field(min_length=1, max_length=100)  # First name
    surname: str = Field(min_length=1, max_length=100)


class User(UserBase, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    hashed_password: str
    disabled: bool = False
    # False while the account waits for an admin's validation (see ACCOUNT_VALIDATION)
    validated: bool = True
    groups: list[Group] = Relationship(back_populates="users", link_model=UserGroupLink)


class UserPublic(UserBase):
    id: UUID
    disabled: bool
    validated: bool
    groups: list[GroupPublic] = []


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserUpdate(SQLModel):
    """Admin update schema — can modify profile fields and disabled status.
    Password changes are handled by the dedicated /account/change-password endpoint."""
    username: str | None = Field(default=None, min_length=3, max_length=32)
    email: EmailStr | None = None
    name: str | None = Field(default=None, min_length=1, max_length=100)
    surname: str | None = Field(default=None, min_length=1, max_length=100)
    disabled: bool | None = None


class PasswordChange(BaseModel):
    """Authenticated user changes their own password."""
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


# Refresh token storage
class RefreshToken(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    token_hash: str = Field(index=True, unique=True)
    user_id: UUID = Field(foreign_key="user.id", ondelete="CASCADE")
    expires_at: NaiveDatetime
    revoked: bool = False
    created_at: NaiveDatetime = Field(
        default_factory=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )
