from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, Unauthorized
from app.core.security import DUMMY_HASH, hash_password, verify_password
from app.models import User
from app.schemas.auth import LoginIn, RegisterIn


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


def authenticate(db: Session, data: LoginIn) -> User:
    user = db.scalar(select(User).where(User.email == data.email))
    if user is None:
        verify_password(data.password, DUMMY_HASH)
        raise Unauthorized("Incorrect email or password")
    if not verify_password(data.password, user.password_hash):
        raise Unauthorized("Incorrect email or password")
    return user
