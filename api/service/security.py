import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request, status, APIRouter
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt.exceptions import InvalidTokenError
from pydantic import BaseModel
from pwdlib import PasswordHash
from sqlmodel import select

from database.db import SessionDep
from account.schemas import User, RefreshToken, PasswordChange
from config import settings, limiter


# --- Response Models ---

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    username: str | None = None


class RefreshTokenRequest(BaseModel):
    refresh_token: str


# --- Password Hashing ---

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("dummy-constant-value-for-timing-attack-prevention")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="account/login")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return password_hash.hash(password)


# --- Helpers ---

def _utcnow() -> datetime:
    """Return current UTC time as a naive datetime (SQLite compatibility)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# --- User Lookup ---

def get_user(session: SessionDep, username: str) -> User | None:
    statement = select(User).where(User.username == username)
    user = session.exec(statement).first()
    return user


def authenticate_user(session: SessionDep, username: str, password: str) -> User | bool:
    user = get_user(session, username)
    if not user:
        # Fix M1: constant-time — always run a hash verification to prevent timing attacks
        verify_password(password, DUMMY_HASH)
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user


# --- JWT Token Management ---

def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a JWT access token with proper claims (L1 fix)."""
    to_encode = data.copy()
    now = _utcnow()
    expire = now + (expires_delta or timedelta(minutes=15))
    to_encode.update({
        "exp": expire,
        "iat": now,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "type": "access",
    })
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


# --- Refresh Token Management ---

def create_refresh_token(session: SessionDep, user_id: UUID) -> str:
    """Create an opaque refresh token, store its hash in DB, return raw token."""
    raw_token = secrets.token_urlsafe(64)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    expires_at = _utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    db_token = RefreshToken(
        token_hash=token_hash,
        user_id=user_id,
        expires_at=expires_at,
    )
    session.add(db_token)
    session.commit()
    return raw_token


def verify_refresh_token(session: SessionDep, raw_token: str) -> RefreshToken | None:
    """Verify a refresh token and return the DB record if valid."""
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    statement = select(RefreshToken).where(
        RefreshToken.token_hash == token_hash,
        RefreshToken.revoked == False,
    )
    db_token = session.exec(statement).first()
    if not db_token:
        return None
    if db_token.expires_at < _utcnow():
        db_token.revoked = True
        session.add(db_token)
        session.commit()
        return None
    return db_token


def revoke_user_refresh_tokens(session: SessionDep, user_id: UUID) -> None:
    """Revoke all refresh tokens for a user (used on password change / logout all)."""
    statement = select(RefreshToken).where(
        RefreshToken.user_id == user_id,
        RefreshToken.revoked == False,
    )
    tokens = session.exec(statement).all()
    for token in tokens:
        token.revoked = True
        session.add(token)
    session.commit()


# --- Auth Dependencies ---

async def get_current_user(
    session: SessionDep,
    token: Annotated[str, Depends(oauth2_scheme)],
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
        )
        username: str | None = payload.get("sub")
        token_type: str | None = payload.get("type")
        if username is None or token_type != "access":
            raise credentials_exception
        token_data = TokenData(username=username)
    except InvalidTokenError:
        raise credentials_exception
    user = get_user(session, username=token_data.username)
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    if not current_user.validated:
        raise HTTPException(status_code=403, detail="Account pending validation")
    return current_user


async def require_admin(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    """Dependency that requires the current user to be in the admin group (C3 fix)."""
    admin_group_ids = [g.id for g in current_user.groups]
    if 2 not in admin_group_ids:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


# Reusable type aliases for dependency injection
CurrentUser = Annotated[User, Depends(get_current_active_user)]
AdminUser = Annotated[User, Depends(require_admin)]


# --- Router ---

router = APIRouter()


@router.post("/account/login")
@limiter.limit("5/minute")
async def login_for_access_token(
    request: Request,
    session: SessionDep,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    user = authenticate_user(session, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if user.disabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )
    if not user.validated:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account pending validation",
        )
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    is_admin = any(g.id == 2 for g in user.groups)
    access_token = create_access_token(
        data={
            "sub": user.username,
            "full_name": f"{user.name} {user.surname}",
            "admin": is_admin
        },
        expires_delta=access_token_expires
    )
    refresh_token = create_refresh_token(session, user.id)
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
    )


@router.post("/account/token/refresh")
@limiter.limit("10/minute")
async def refresh_access_token(
    request: Request,
    session: SessionDep,
    body: RefreshTokenRequest,
) -> Token:
    """Exchange a valid refresh token for a new access + refresh token pair."""
    db_token = verify_refresh_token(session, body.refresh_token)
    if not db_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )
    user = session.get(User, db_token.user_id)
    if not user or user.disabled or not user.validated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    # Rotate: revoke old refresh token, issue new pair
    db_token.revoked = True
    session.add(db_token)
    session.commit()

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    is_admin = any(g.id == 2 for g in user.groups)
    access_token = create_access_token(
        data={
            "sub": user.username,
            "full_name": f"{user.name} {user.surname}",
            "admin": is_admin
        },
        expires_delta=access_token_expires
    )
    new_refresh_token = create_refresh_token(session, user.id)
    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
    )


@router.post("/account/logout")
async def logout(
    session: SessionDep,
    current_user: CurrentUser,
    body: RefreshTokenRequest,
):
    """Revoke the provided refresh token."""
    db_token = verify_refresh_token(session, body.refresh_token)
    if db_token and db_token.user_id == current_user.id:
        db_token.revoked = True
        session.add(db_token)
        session.commit()
    return {"detail": "Successfully logged out"}


@router.post("/account/change-password")
async def change_password(
    session: SessionDep,
    current_user: CurrentUser,
    body: PasswordChange,
):
    """Change the current user's password (C4 fix — requires old password verification)."""
    if not verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    current_user.hashed_password = get_password_hash(body.new_password)
    session.add(current_user)
    # Revoke all refresh tokens on password change
    revoke_user_refresh_tokens(session, current_user.id)
    session.commit()
    return {"detail": "Password changed successfully"}
