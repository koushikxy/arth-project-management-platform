from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Activity, User
from app.schemas.activity import ActivityOut
from app.schemas.common import UserBrief


def record(
    db: Session,
    project_id: int,
    actor: User,
    action: str,
    task_id: int | None = None,
    **details,
) -> None:
    db.add(
        Activity(
            project_id=project_id,
            task_id=task_id,
            actor_id=actor.id,
            action=action,
            details=details,
        )
    )


def list_activity(
    db: Session, project_id: int, page: int, limit: int
) -> tuple[list[ActivityOut], int]:
    where = Activity.project_id == project_id
    total = db.scalar(select(func.count(Activity.id)).where(where))
    rows = db.scalars(
        select(Activity)
        .where(where)
        .options(selectinload(Activity.actor))
        .order_by(Activity.created_at.desc(), Activity.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    items = [
        ActivityOut(
            id=a.id,
            action=a.action,
            actor=UserBrief.model_validate(a.actor) if a.actor else None,
            task_id=a.task_id,
            details=a.details,
            created_at=a.created_at,
        )
        for a in rows
    ]
    return items, total
