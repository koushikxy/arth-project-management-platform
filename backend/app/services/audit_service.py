import logging

from fastapi import Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import AuditEvent, User
from app.schemas.auth import AuditEventOut

logger = logging.getLogger("app.audit")


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def record(request: Request, event: str, user_id: int | None = None, **details) -> None:
    logger.info("audit event=%s user=%s ip=%s", event, user_id, client_ip(request))
    with SessionLocal() as db:
        db.add(
            AuditEvent(
                user_id=user_id,
                event=event,
                ip=client_ip(request),
                user_agent=(request.headers.get("user-agent") or "")[:200] or None,
                details=details,
            )
        )
        db.commit()


def list_for_user(db: Session, user: User, page: int, limit: int):
    where = AuditEvent.user_id == user.id
    total = db.scalar(select(func.count(AuditEvent.id)).where(where))
    events = db.scalars(
        select(AuditEvent)
        .where(where)
        .order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return [AuditEventOut.model_validate(e) for e in events], total
