from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from app.schemas.common import UserBrief

ProjectName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=3, max_length=100, pattern=r"^[^\x00-\x1f\x7f]+$"
    ),
]


class ProjectIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ProjectName
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("description")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class ProjectPermissions(BaseModel):
    update: bool
    delete: bool
    manage_members: bool


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str | None
    owner: UserBrief
    member_count: int
    task_count: int
    open_task_count: int
    created_at: datetime
    updated_at: datetime
    permissions: ProjectPermissions


class MemberIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr

    @field_validator("email")
    @classmethod
    def lower_email(cls, value: str) -> str:
        return value.lower()


class MemberOut(BaseModel):
    user: UserBrief
    joined_at: datetime
    is_owner: bool


class TaskCounts(BaseModel):
    todo: int = 0
    in_progress: int = 0
    completed: int = 0


class ProjectDetail(ProjectOut):
    members: list[MemberOut]
    task_counts: TaskCounts
