from fastapi import APIRouter, HTTPException
from uuid import UUID

# Import the required schemas
from .schemas import Quota, QuotaPublic, QuotaUpdate
from account.schemas import User
from database.db import SessionDep

# Security
from service.security import CurrentUser, AdminUser
from service import quota as quota_service

router = APIRouter()


def _to_public(session: SessionDep, quota: Quota) -> QuotaPublic:
    return QuotaPublic(
        limit=quota.limit,
        utilisation=quota.utilisation,
        reset_date=quota.reset_date,
        history=quota_service.get_history(session, quota.user_id),
    )


def _get_user_quota(session: SessionDep, user_id: UUID) -> Quota:
    if not session.get(User, user_id):
        raise HTTPException(status_code=404, detail="User not found")
    return quota_service.get_quota(session, user_id)


# --- Authenticated User Endpoints ---

@router.get("/quota", response_model=QuotaPublic)
def read_current_user_quota(session: SessionDep, current_user: CurrentUser):
    """Get the current user's quota and daily usage history."""
    return _to_public(session, quota_service.get_quota(session, current_user.id))


# --- Admin Endpoints ---

@router.get("/users/{user_id}/quota", response_model=QuotaPublic)
def read_user_quota(user_id: UUID, session: SessionDep, current_user: AdminUser):
    """Get a specific user's quota (admin only)."""
    return _to_public(session, _get_user_quota(session, user_id))


@router.patch("/users/{user_id}/quota", response_model=QuotaPublic)
def update_user_quota(
    user_id: UUID,
    quota: QuotaUpdate,
    session: SessionDep,
    current_user: AdminUser,
):
    """Change a user's quota limit (admin only)."""
    quota_db = _get_user_quota(session, user_id)
    quota_db.limit = quota.limit
    session.add(quota_db)
    session.commit()
    session.refresh(quota_db)
    return _to_public(session, quota_db)


@router.post("/users/{user_id}/quota/reset", response_model=QuotaPublic)
def reset_user_quota(user_id: UUID, session: SessionDep, current_user: AdminUser):
    """Reset a user's consumption and start a new period (admin only)."""
    _get_user_quota(session, user_id)
    return _to_public(session, quota_service.reset_quota(session, user_id))
