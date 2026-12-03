from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import UserBrief


class AttachmentOut(BaseModel):
    id: int
    task_id: int
    filename: str
    content_type: str
    size: int
    uploaded_by: UserBrief | None
    created_at: datetime
    can_delete: bool
