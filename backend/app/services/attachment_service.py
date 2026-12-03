from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.authorization.engine import authorize, can
from app.core import storage
from app.core.exceptions import NotFound
from app.models import Attachment, Project, Task, User
from app.schemas.attachment import AttachmentOut
from app.schemas.common import UserBrief
from app.services.activity_service import record
from app.services.events import project_changed
from app.services.task_service import load_task


def to_out(user: User, attachment: Attachment) -> AttachmentOut:
    uploader = attachment.uploader
    return AttachmentOut(
        id=attachment.id,
        task_id=attachment.task_id,
        filename=attachment.filename,
        content_type=attachment.content_type,
        size=attachment.size,
        uploaded_by=UserBrief.model_validate(uploader) if uploader else None,
        created_at=attachment.created_at,
        can_delete=can(user, "attachment:delete", attachment),
    )


def load_attachment(db: Session, user: User, attachment_id: int, action: str) -> Attachment:
    attachment = db.scalar(
        select(Attachment)
        .where(Attachment.id == attachment_id)
        .options(
            selectinload(Attachment.uploader),
            selectinload(Attachment.task).selectinload(Task.project).selectinload(Project.members),
        )
    )
    if attachment is None:
        raise NotFound("File not found")
    authorize(user, action, attachment)
    return attachment


def list_for_task(db: Session, user: User, task_id: int) -> list[AttachmentOut]:
    task = load_task(db, user, task_id, "attachment:view")
    attachments = db.scalars(
        select(Attachment)
        .where(Attachment.task_id == task.id)
        .options(selectinload(Attachment.uploader), selectinload(Attachment.task))
        .order_by(Attachment.created_at.desc(), Attachment.id.desc())
    ).all()
    return [to_out(user, a) for a in attachments]


async def upload(db: Session, user: User, task_id: int, file: UploadFile) -> AttachmentOut:
    task = load_task(db, user, task_id, "attachment:upload")
    filename = storage.clean_name(file.filename)
    content_type = storage.content_type_for(filename)
    key, size = await storage.save(file)
    attachment = Attachment(
        task_id=task.id,
        uploaded_by=user.id,
        filename=filename,
        content_type=content_type,
        size=size,
        storage_key=key,
    )
    db.add(attachment)
    record(db, task.project_id, user, "attachment.added", task.id, title=task.title, file=filename)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        storage.remove(key)
        raise
    project_changed(task.project, event="attachment.added", task_id=task.id, actor_id=user.id)
    return to_out(user, attachment)


def delete(db: Session, user: User, attachment_id: int) -> None:
    attachment = load_attachment(db, user, attachment_id, "attachment:delete")
    task, key, name = attachment.task, attachment.storage_key, attachment.filename
    record(db, task.project_id, user, "attachment.removed", task.id, title=task.title, file=name)
    db.delete(attachment)
    db.commit()
    storage.remove(key)
    project_changed(task.project, event="attachment.removed", task_id=task.id, actor_id=user.id)
