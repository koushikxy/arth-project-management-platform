from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Header, Request, Response, status

from app.core.config import get_settings
from app.core.exceptions import PermissionDenied
from app.core.rate_limit import limiter
from app.deps import DB, CurrentUser, Pagination
from app.models import User
from app.schemas.auth import AuditEventOut, LoginIn, RegisterIn, TokenOut, UserOut
from app.schemas.common import Envelope, Page, page_meta
from app.services import audit_service, auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE = "refresh_token"
COOKIE_PATH = "/api/auth"


def auditor(request: Request):
    return lambda event, user_id: audit_service.record(request, event, user_id)


def require_xhr(x_requested_with: Annotated[str | None, Header()] = None) -> None:
    if x_requested_with != "XMLHttpRequest":
        raise PermissionDenied("Missing X-Requested-With header")


def token_response(response: Response, user: User, access: str, refresh: str) -> TokenOut:
    settings = get_settings()
    response.set_cookie(
        COOKIE,
        refresh,
        max_age=settings.refresh_token_expire_days * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path=COOKIE_PATH,
    )
    return TokenOut(
        access_token=access,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=Envelope[UserOut])
@limiter.limit("10/minute")
def register(request: Request, data: RegisterIn, db: DB):
    user = auth_service.register(db, data)
    audit_service.record(request, "account.created", user.id)
    return Envelope(message="Account created", data=UserOut.model_validate(user))


@router.post("/login", response_model=Envelope[TokenOut])
@limiter.limit("20/minute")
def login(request: Request, data: LoginIn, db: DB, response: Response):
    user = auth_service.authenticate(db, data, auditor(request))
    access, refresh = auth_service.issue_tokens(db, user)
    return Envelope(message="Logged in", data=token_response(response, user, access, refresh))


@router.post("/refresh", response_model=Envelope[TokenOut], dependencies=[Depends(require_xhr)])
@limiter.limit("120/minute")
def refresh(
    request: Request,
    db: DB,
    response: Response,
    refresh_token: Annotated[str | None, Cookie()] = None,
):
    user, access, new_refresh = auth_service.rotate(db, refresh_token, auditor(request))
    return Envelope(data=token_response(response, user, access, new_refresh))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_xhr)])
def logout(
    request: Request,
    db: DB,
    response: Response,
    refresh_token: Annotated[str | None, Cookie()] = None,
):
    auth_service.logout(db, refresh_token, auditor(request))
    response.delete_cookie(
        COOKIE,
        path=COOKIE_PATH,
        secure=get_settings().cookie_secure,
        httponly=True,
        samesite="strict",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=Envelope[UserOut])
def me(user: CurrentUser):
    return Envelope(data=UserOut.model_validate(user))


@router.get("/activity", response_model=Page[AuditEventOut])
def my_security_activity(db: DB, user: CurrentUser, paging: Pagination):
    items, total = audit_service.list_for_user(db, user, paging.page, paging.limit)
    return Page(data=items, meta=page_meta(paging.page, paging.limit, total))
