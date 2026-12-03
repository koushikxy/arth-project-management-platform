from typing import Annotated

from fastapi import APIRouter, File, Path, Response, UploadFile, status
from fastapi.responses import FileResponse

from app.core.storage import path_for
from app.deps import DB, CurrentUser
from app.schemas.attachment import AttachmentOut
from app.schemas.common import Envelope
from app.services import attachment_service

router = APIRouter(tags=["attachments"])

TaskId = Annotated[int, Path(ge=1, le=2147483647)]
AttachmentId = Annotated[int, Path(ge=1, le=2147483647)]


@router.get("/tasks/{task_id}/attachments", response_model=Envelope[list[AttachmentOut]])
def list_attachments(task_id: TaskId, db: DB, user: CurrentUser):
    return Envelope(data=attachment_service.list_for_task(db, user, task_id))


@router.post(
    "/tasks/{task_id}/attachments",
    status_code=status.HTTP_201_CREATED,
    response_model=Envelope[AttachmentOut],
)
async def upload_attachment(
    task_id: TaskId, db: DB, user: CurrentUser, file: Annotated[UploadFile, File()]
):
    attachment = await attachment_service.upload(db, user, task_id, file)
    return Envelope(message="File attached", data=attachment)


@router.get("/attachments/{attachment_id}/download")
def download_attachment(attachment_id: AttachmentId, db: DB, user: CurrentUser):
    attachment = attachment_service.load_attachment(db, user, attachment_id, "attachment:view")
    return FileResponse(
        path_for(attachment.storage_key),
        media_type=attachment.content_type,
        filename=attachment.filename,
        content_disposition_type="attachment",
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.delete("/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attachment(attachment_id: AttachmentId, db: DB, user: CurrentUser):
    attachment_service.delete(db, user, attachment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
