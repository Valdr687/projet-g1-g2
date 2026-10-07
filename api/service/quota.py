from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlmodel import Session, select

from config import settings
from quota.schemas import Quota, QuotaPlan, UsagePoint


def _today() -> date:
    return datetime.now(timezone.utc).date()


def get_plan(session: Session) -> QuotaPlan:
    """Return the quota plan shared by all users, creating it from the settings on first use."""
    plan = session.get(QuotaPlan, 1)
    if not plan:
        plan = QuotaPlan(limit=settings.QUOTA_LIMIT, reset_days=settings.QUOTA_RESET_DAYS)
        session.add(plan)
        session.commit()
        session.refresh(plan)
    return plan


def get_quota(session: Session, user_id: UUID) -> Quota:
    """Return the user's quota, creating it on first use and resetting it when the period is over."""
    quota = session.get(Quota, user_id)
    today = _today()
    reset_days = get_plan(session).reset_days
    if not quota:
        quota = Quota(user_id=user_id, reset_date=today + timedelta(days=reset_days))
    elif quota.reset_date <= today:
        quota.utilisation = 0
        quota.reset_date = today + timedelta(days=reset_days)
    else:
        return quota
    session.add(quota)
    session.commit()
    session.refresh(quota)
    return quota


def ensure_quota_available(session: Session, user_id: UUID) -> None:
    """Raise 429 when the user has no request left on the current period."""
    quota = get_quota(session, user_id)
    if quota.utilisation >= get_plan(session).limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Quota exceeded, resets on {quota.reset_date.isoformat()}",
        )


def record_usage(session: Session, user_id: UUID, amount: int = 1) -> None:
    """Count a request against the user's quota and its daily history."""
    quota = get_quota(session, user_id)
    quota.utilisation += amount
    session.add(quota)

    today = _today()
    point = session.exec(
        select(UsagePoint).where(UsagePoint.user_id == user_id, UsagePoint.date == today)
    ).first()
    if not point:
        point = UsagePoint(user_id=user_id, date=today)
    point.utilisation += amount
    session.add(point)
    session.commit()


def reset_quota(session: Session, user_id: UUID) -> Quota:
    """Start a new period for the user (history is kept)."""
    quota = get_quota(session, user_id)
    quota.utilisation = 0
    quota.reset_date = _today() + timedelta(days=get_plan(session).reset_days)
    session.add(quota)
    session.commit()
    session.refresh(quota)
    return quota


def get_history(session: Session, user_id: UUID, limit: int = 30) -> list[UsagePoint]:
    """Return the most recent daily usage points, oldest first."""
    statement = (
        select(UsagePoint)
        .where(UsagePoint.user_id == user_id)
        .order_by(UsagePoint.date.desc())
        .limit(limit)
    )
    return list(reversed(session.exec(statement).all()))
