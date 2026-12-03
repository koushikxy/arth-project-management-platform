from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.models import TaskPriority, TaskStatus
from app.schemas.common import UserBrief

Title = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=3, max_length=200, pattern=r"^[^\x00-\x1f\x7f]+$"
    ),
]
Description = Annotated[str | None, Field(default=None, max_length=5000)]
AssigneeId = Annotated[int | None, Field(default=None, ge=1, le=2147483647)]

SortField = Literal[
    "created_at",
    "-created_at",
    "updated_at",
    "-updated_at",
    "due_date",
    "-due_date",
    "priority",
    "-priority",
    "title",
    "-title",
]


def today() -> date:
    return datetime.now(UTC).date()


def earliest_due_date() -> date:
    return today() - timedelta(days=1)


class TaskBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @field_validator("description", check_fields=False)
    @classmethod
    def blank_description_to_none(cls, value: str | None) -> str | None:
        return (value.strip() or None) if value is not None else None


class TaskCreate(TaskBase):
    title: Title
    description: Description
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: date | None = None
    assignee_id: AssigneeId

    @field_validator("due_date")
    @classmethod
    def not_in_past(cls, value: date | None) -> date | None:
        if value is not None and value < earliest_due_date():
            raise ValueError("Due date can't be in the past")
        return value


class TaskUpdate(TaskBase):
    title: Title
    description: Description
    priority: TaskPriority
    status: TaskStatus
    due_date: date | None = None
    assignee_id: AssigneeId


class TaskPatch(TaskBase):
    title: Title | None = None
    description: Description
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: date | None = None
    assignee_id: AssigneeId

    @field_validator("title", "priority", "status")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("This field can't be empty")
        return value


class TaskPermissions(BaseModel):
    update: bool
    delete: bool


class TaskOut(BaseModel):
    id: int
    project_id: int
    project_name: str
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: date | None
    is_overdue: bool
    creator: UserBrief
    assignee: UserBrief | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    permissions: TaskPermissions
