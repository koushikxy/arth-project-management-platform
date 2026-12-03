from dataclasses import replace
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.deps import DB, CurrentUser, Pagination
from app.models import TaskPriority, TaskStatus
from app.schemas.common import Envelope, Page, page_meta
from app.schemas.task import SortField, TaskCreate, TaskOut, TaskPatch, TaskUpdate
from app.services import project_service, task_service
from app.services.task_service import TaskFilters

router = APIRouter(tags=["tasks"])

TaskId = Annotated[int, Path(ge=1, le=2147483647)]
ProjectId = Annotated[int, Path(ge=1, le=2147483647)]


def task_filters(
    user: CurrentUser,
    search: Annotated[str | None, Query(max_length=100)] = None,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee: Annotated[str | None, Query(pattern=r"^(me|[1-9][0-9]{0,8})$")] = None,
    sort: SortField = "-created_at",
) -> TaskFilters:
    assignee_id = user.id if assignee == "me" else int(assignee) if assignee else None
    return TaskFilters(
        search=(search or "").strip() or None,
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        sort=sort,
    )


Filters = Annotated[TaskFilters, Depends(task_filters)]


@router.get("/tasks", response_model=Page[TaskOut])
def list_tasks(
    db: DB,
    user: CurrentUser,
    filters: Filters,
    paging: Pagination,
    project_id: Annotated[int | None, Query(ge=1, le=2147483647)] = None,
):
    scoped = replace(filters, project_id=project_id)
    items, total = task_service.list_tasks(db, user, scoped, paging.page, paging.limit)
    return Page(data=items, meta=page_meta(paging.page, paging.limit, total))


@router.get("/projects/{project_id}/tasks", response_model=Page[TaskOut])
def list_project_tasks(
    project_id: ProjectId, db: DB, user: CurrentUser, filters: Filters, paging: Pagination
):
    project_service.load_project(db, user, project_id, "project:view")
    scoped = replace(filters, project_id=project_id)
    items, total = task_service.list_tasks(db, user, scoped, paging.page, paging.limit)
    return Page(data=items, meta=page_meta(paging.page, paging.limit, total))


@router.post(
    "/projects/{project_id}/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=Envelope[TaskOut],
)
def create_task(project_id: ProjectId, data: TaskCreate, db: DB, user: CurrentUser):
    task = task_service.create(db, user, project_id, data)
    return Envelope(message="Task created", data=task_service.to_out(user, task))


@router.get("/tasks/{task_id}", response_model=Envelope[TaskOut])
def get_task(task_id: TaskId, db: DB, user: CurrentUser):
    task = task_service.load_task(db, user, task_id, "task:view")
    return Envelope(data=task_service.to_out(user, task))


@router.put("/tasks/{task_id}", response_model=Envelope[TaskOut])
def replace_task(task_id: TaskId, data: TaskUpdate, db: DB, user: CurrentUser):
    task = task_service.update(db, user, task_id, data.model_dump())
    return Envelope(message="Task updated", data=task_service.to_out(user, task))


@router.patch("/tasks/{task_id}", response_model=Envelope[TaskOut])
def patch_task(task_id: TaskId, data: TaskPatch, db: DB, user: CurrentUser):
    task = task_service.update(db, user, task_id, data.model_dump(exclude_unset=True))
    return Envelope(message="Task updated", data=task_service.to_out(user, task))


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: TaskId, db: DB, user: CurrentUser):
    task_service.delete(db, user, task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
