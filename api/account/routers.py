from typing import Annotated
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlmodel import select
from uuid import UUID

# Import the required schemas
from .schemas import (
    User,
    UserPublic,
    UserCreate,
    UserUpdate,
    Group,
    GroupPublic,
    GroupCreate,
)
from config import settings
from database.db import SessionDep
from documents.storage import remove_user_files

# Security
from service.security import get_password_hash, revoke_user_refresh_tokens, CurrentUser, AdminUser

router = APIRouter()


# --- Public Endpoints ---

@router.post("/users/create", response_model=UserPublic)
def create_user(user: UserCreate, session: SessionDep):
    """Public registration endpoint. Creates a user with default settings.

    When ACCOUNT_VALIDATION is on, the account cannot be used until an admin validates it."""
    hashed_password = get_password_hash(user.password)
    extra_data = {
        "hashed_password": hashed_password,
        "validated": not settings.ACCOUNT_VALIDATION,
    }
    db_user = User.model_validate(user, update=extra_data)
    try:
        session.add(db_user)
        session.commit()
        session.refresh(db_user)
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Username or email already exists")
    return db_user


# --- Authenticated User Endpoints ---

@router.get("/users/me", response_model=UserPublic)
def read_current_user(current_user: CurrentUser):
    """Get the current authenticated user's profile."""
    return current_user


# --- Admin Endpoints ---

@router.get("/users/", response_model=list[UserPublic])
def read_users(
    session: SessionDep,
    current_user: AdminUser,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
    validated: bool | None = None,
):
    """List all users (admin only). `validated=false` lists the accounts waiting for validation."""
    statement = select(User)
    if validated is not None:
        statement = statement.where(User.validated == validated)
    users = session.exec(statement.offset(offset).limit(limit)).all()
    return users


@router.get("/users/{user_id}", response_model=UserPublic)
def read_user(user_id: UUID, session: SessionDep, current_user: AdminUser):
    """Get a specific user by ID (admin only)."""
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/users/{user_id}", response_model=UserPublic)
def update_user(
    user_id: UUID,
    user: UserUpdate,
    session: SessionDep,
    current_user: AdminUser,
):
    """Update a user's profile (admin only). Password changes use /account/change-password."""
    user_db = session.get(User, user_id)
    if not user_db:
        raise HTTPException(status_code=404, detail="User not found")
    user_data = user.model_dump(exclude_unset=True)
    if user_id == current_user.id and user_data.get("disabled") is True:
        raise HTTPException(status_code=400, detail="Cannot disable your own account")
    user_db.sqlmodel_update(user_data)
    try:
        session.add(user_db)
        session.commit()
        session.refresh(user_db)
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Username or email already exists")
    if user_data.get("disabled") is True:
        revoke_user_refresh_tokens(session, user_id)
    return user_db


@router.post("/users/{user_id}/validate", response_model=UserPublic)
def validate_user(user_id: UUID, session: SessionDep, current_user: AdminUser):
    """Validate a pending account so its owner can log in (admin only)."""
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.validated = True
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@router.delete("/users/{user_id}")
def delete_user(user_id: UUID, session: SessionDep, current_user: AdminUser):
    """Delete a user (admin only)."""
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    session.delete(user)
    session.commit()
    remove_user_files(user_id)
    return {"ok": True}


# --- Group Endpoints (Admin) ---

@router.post("/groups/", response_model=GroupPublic)
def create_group(group: GroupCreate, session: SessionDep, current_user: AdminUser):
    """Create a new group (admin only)."""
    db_group = Group.model_validate(group)
    try:
        session.add(db_group)
        session.commit()
        session.refresh(db_group)
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Group already exists")
    return db_group


@router.get("/groups/", response_model=list[GroupPublic])
def read_groups(session: SessionDep, current_user: AdminUser):
    """List all groups (admin only)."""
    groups = session.exec(select(Group)).all()
    return groups


@router.post("/users/{user_id}/groups/{group_id}", response_model=UserPublic)
def add_user_to_group(
    user_id: UUID,
    group_id: int,
    session: SessionDep,
    current_user: AdminUser,
):
    """Add a user to a group (admin only)."""
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    group = session.get(Group, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    if group not in user.groups:
        user.groups.append(group)
        session.add(user)
        session.commit()
        session.refresh(user)
    return user