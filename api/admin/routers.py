from fastapi import APIRouter
from sqlmodel import Session

# Import the required schemas
from .schemas import InstanceConfig, ConfigPublic, ConfigUpdate
from quota.schemas import QuotaPlanPublic, QuotaPlanUpdate
from database.db import SessionDep

# Security
from service.security import AdminUser
from service import quota as quota_service

public_router = APIRouter()
router = APIRouter()


def get_config(session: Session) -> InstanceConfig:
    """Return the configuration of the instance, creating it with defaults on first use."""
    config = session.get(InstanceConfig, 1)
    if not config:
        config = InstanceConfig()
        session.add(config)
        session.commit()
        session.refresh(config)
    return config


# --- Public Endpoints ---

@public_router.get("/config", response_model=ConfigPublic)
def read_config(session: SessionDep):
    """Get the name, description and icon of the instance."""
    return get_config(session)


# --- Admin Endpoints ---

@router.patch("/config", response_model=ConfigPublic)
def update_config(config: ConfigUpdate, session: SessionDep, current_user: AdminUser):
    """Update the configuration of the instance (admin only)."""
    config_db = get_config(session)
    config_db.sqlmodel_update(config.model_dump(exclude_unset=True, exclude_none=True))
    session.add(config_db)
    session.commit()
    session.refresh(config_db)
    return config_db


@router.get("/quotas", response_model=QuotaPlanPublic)
def read_quota_plan(session: SessionDep, current_user: AdminUser):
    """Get the quota plan shared by all users (admin only)."""
    return quota_service.get_plan(session)


@router.patch("/quotas", response_model=QuotaPlanPublic)
def update_quota_plan(plan: QuotaPlanUpdate, session: SessionDep, current_user: AdminUser):
    """Update the quota plan (admin only).

    The new limit applies at once; the new period length applies from each user's next reset."""
    plan_db = quota_service.get_plan(session)
    plan_db.sqlmodel_update(plan.model_dump(exclude_unset=True, exclude_none=True))
    session.add(plan_db)
    session.commit()
    session.refresh(plan_db)
    return plan_db
