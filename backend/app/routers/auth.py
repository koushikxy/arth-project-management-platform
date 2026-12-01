from fastapi import APIRouter, status

from app.core.config import get_settings
from app.core.security import create_access_token
from app.deps import DB, CurrentUser
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut
from app.schemas.common import Envelope
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=Envelope[UserOut])
def register(data: RegisterIn, db: DB):
    user = auth_service.register(db, data)
    return Envelope(message="Account created", data=UserOut.model_validate(user))


@router.post("/login", response_model=Envelope[TokenOut])
def login(data: LoginIn, db: DB):
    user = auth_service.authenticate(db, data)
    token = TokenOut(
        access_token=create_access_token(user.id),
        expires_in=get_settings().access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )
    return Envelope(message="Logged in", data=token)


@router.get("/me", response_model=Envelope[UserOut])
def me(user: CurrentUser):
    return Envelope(data=UserOut.model_validate(user))
