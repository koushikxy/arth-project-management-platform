import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import Conflict, Unauthorized
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    hash_token,
    new_refresh_token,
    verify_password,
)
from app.models import RefreshToken, User
from app.schemas.auth import LoginIn, RegisterIn


def as_utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def register(db: Session, data: RegisterIn) -> User:
    if db.scalar(select(User.id).where(User.email == data.email)):
        raise Conflict("An account with this email already exists")
    user = User(name=data.name, email=data.email, password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("An account with this email already exists") from None
    return user


def authenticate(db: Session, data: LoginIn, audit) -> User:
    user = db.scalar(select(User).where(User.email == data.email))
    if user is None:
        verify_password(data.password, DUMMY_HASH)
        audit("login.failed", None)
        raise Unauthorized("Incorrect email or password")
    if not verify_password(data.password, user.password_hash):
        audit("login.failed", user.id)
        raise Unauthorized("Incorrect email or password")
    audit("login.succeeded", user.id)
    return user


def issue_tokens(db: Session, user: User, family_id: str | None = None) -> tuple[str, str]:
    raw = new_refresh_token()
    days = get_settings().refresh_token_expire_days
    db.add(
        RefreshToken(
            user_id=user.id,
            family_id=family_id or uuid.uuid4().hex,
            token_hash=hash_token(raw),
            expires_at=datetime.now(UTC) + timedelta(days=days),
        )
    )
    db.commit()
    return create_access_token(user.id), raw


def revoke_family(db: Session, family_id: str) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    db.commit()


def rotate(db: Session, raw: str | None, audit) -> tuple[User, str, str]:
    token = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw or "")))
    if token is None:
        raise Unauthorized("Session expired, please log in again")
    if token.revoked_at is not None:
        revoke_family(db, token.family_id)
        audit("session.reuse_detected", token.user_id)
        raise Unauthorized("Session expired, please log in again")
    if as_utc(token.expires_at) <= datetime.now(UTC):
        raise Unauthorized("Session expired, please log in again")
    claimed = db.execute(
        update(RefreshToken)
        .where(RefreshToken.id == token.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    if claimed.rowcount != 1:
        db.rollback()
        revoke_family(db, token.family_id)
        audit("session.reuse_detected", token.user_id)
        raise Unauthorized("Session expired, please log in again")
    user = db.get(User, token.user_id)
    if user is None:
        db.rollback()
        raise Unauthorized("Session expired, please log in again")
    access, new_raw = issue_tokens(db, user, token.family_id)
    return user, access, new_raw


def logout(db: Session, raw: str | None, audit) -> None:
    token = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw or "")))
    if token is not None:
        revoke_family(db, token.family_id)
        audit("logout", token.user_id)
