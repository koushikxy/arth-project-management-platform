from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import UserBrief


class ActivityOut(BaseModel):
    id: int
    action: str
    actor: UserBrief | None
    task_id: int | None
    details: dict
    created_at: datetime
