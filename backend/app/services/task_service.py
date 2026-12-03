from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.authorization.engine import authorize, can
from app.authorization.scopes import visible_project_ids
from app.core import storage
from app.core.exceptions import BusinessRuleError, NotFound
from app.jobs import enqueue, notify_task_assigned
from app.models import Attachment, Project, Task, TaskStatus, User
from app.schemas.common import UserBrief
from app.schemas.task import TaskCreate, TaskOut, TaskPermissions, earliest_due_date, today
from app.services.activity_service import record
from app.services.events import project_changed
from app.services.project_service import load_project
from app.services.query import like_pattern

PRIORITY_ORDER = case({"low": 1, "medium": 2, "high": 3}, value=Task.priority)
SORT_COLUMNS = {
    "created_at": Task.created_at,
    "updated_at": Task.updated_at,
    "due_date": Task.due_date,
    "priority": PRIORITY_ORDER,
    "title": Task.title,
}


@dataclass(frozen=True)
class TaskFilters:
    search: str | None = None
    status: str | None = None
    priority: str | None = None
    project_id: int | None = None
    assignee_id: int | None = None
    sort: str = "-created_at"


def to_out(user: User, task: Task) -> TaskOut:
    return TaskOut(
        id=task.id,
        project_id=task.project_id,
        project_name=task.project.name,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        due_date=task.due_date,
        is_overdue=bool(
            task.due_date and task.due_date < today() and task.status != TaskStatus.COMPLETED
        ),
        creator=UserBrief.model_validate(task.creator),
        assignee=UserBrief.model_validate(task.assignee) if task.assignee else None,
        created_at=task.created_at,
        updated_at=task.updated_at,
        completed_at=task.completed_at,
        permissions=TaskPermissions(
            update=can(user, "task:update", task), delete=can(user, "task:delete", task)
        ),
    )


def task_options():
    return (
        selectinload(Task.project).selectinload(Project.members),
        selectinload(Task.creator),
        selectinload(Task.assignee),
    )


def get_task(db: Session, task_id: int) -> Task:
    task = db.scalar(
        select(Task)
        .where(Task.id == task_id)
        .options(*task_options())
        .execution_options(populate_existing=True)
    )
    if task is None:
        raise NotFound("Task not found")
    return task


def load_task(db: Session, user: User, task_id: int, action: str) -> Task:
    task = get_task(db, task_id)
    authorize(user, action, task)
    return task


def list_tasks(
    db: Session, user: User, filters: TaskFilters, page: int, limit: int
) -> tuple[list[TaskOut], int]:
    conditions = [Task.project_id.in_(visible_project_ids(user.id))]
    if filters.project_id:
        conditions.append(Task.project_id == filters.project_id)
    if filters.status:
        conditions.append(Task.status == filters.status)
    if filters.priority:
        conditions.append(Task.priority == filters.priority)
    if filters.assignee_id:
        conditions.append(Task.assignee_id == filters.assignee_id)
    if filters.search:
        pattern = like_pattern(filters.search)
        conditions.append(
            or_(
                Task.title.ilike(pattern, escape="\\"), Task.description.ilike(pattern, escape="\\")
            )
        )

    column = SORT_COLUMNS[filters.sort.lstrip("-")]
    order = column.desc() if filters.sort.startswith("-") else column.asc()
    total = db.scalar(select(func.count(Task.id)).where(*conditions))
    tasks = db.scalars(
        select(Task)
        .where(*conditions)
        .options(*task_options())
        .order_by(order.nulls_last(), Task.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return [to_out(user, t) for t in tasks], total


def check_assignee(project: Project, assignee_id: int | None) -> None:
    if assignee_id is not None and all(m.user_id != assignee_id for m in project.members):
        raise BusinessRuleError("The assignee must be a member of this project")


def create(db: Session, user: User, project_id: int, data: TaskCreate) -> Task:
    project = load_project(db, user, project_id, "task:create")
    check_assignee(project, data.assignee_id)
    task = Task(
        project_id=project.id,
        title=data.title,
        description=data.description,
        priority=data.priority,
        due_date=data.due_date,
        assignee_id=data.assignee_id,
        status=TaskStatus.TODO,
        created_by=user.id,
    )
    db.add(task)
    db.flush()
    record(db, project.id, user, "task.created", task.id, title=task.title)
    db.commit()
    project_changed(project, event="task.created", task_id=task.id, actor_id=user.id)
    if task.assignee_id:
        enqueue(notify_task_assigned, task.id, user.id)
    return get_task(db, task.id)


def update(db: Session, user: User, task_id: int, changes: dict) -> Task:
    task = load_task(db, user, task_id, "task:update")
    check_assignee(task.project, changes.get("assignee_id"))
    new_due = changes.get("due_date")
    if new_due is not None and new_due != task.due_date and new_due < earliest_due_date():
        raise BusinessRuleError("Due date can't be in the past")

    was_completed = task.status == TaskStatus.COMPLETED
    before = {field: getattr(task, field) for field in changes}
    for field, value in changes.items():
        setattr(task, field, value)
    try:
        if task.status == TaskStatus.COMPLETED:
            authorize(user, "task:complete", task)
    except BusinessRuleError:
        db.rollback()
        raise
    if task.status == TaskStatus.COMPLETED and not was_completed:
        task.completed_at = datetime.now(UTC)
    elif task.status != TaskStatus.COMPLETED:
        task.completed_at = None
    if task.due_date != before.get("due_date", task.due_date):
        task.reminder_sent_at = None
    log_changes(db, user, task, before)
    db.commit()
    project_changed(task.project, event="task.updated", task_id=task.id, actor_id=user.id)
    if task.assignee_id and task.assignee_id != before.get("assignee_id", task.assignee_id):
        enqueue(notify_task_assigned, task.id, user.id)
    return get_task(db, task.id)


def log_changes(db: Session, user: User, task: Task, before: dict) -> None:
    changed = [f for f, old in before.items() if getattr(task, f) != old]
    if "status" in changed:
        record(
            db,
            task.project_id,
            user,
            "task.status_changed",
            task.id,
            title=task.title,
            old=before["status"],
            new=task.status,
        )
    if "assignee_id" in changed:
        assignee = next(
            (m.user for m in task.project.members if m.user_id == task.assignee_id), None
        )
        record(
            db,
            task.project_id,
            user,
            "task.assigned",
            task.id,
            title=task.title,
            assignee=assignee.name if assignee else None,
        )
    rest = [f for f in changed if f not in ("status", "assignee_id")]
    if rest:
        record(db, task.project_id, user, "task.updated", task.id, title=task.title, fields=rest)


def delete(db: Session, user: User, task_id: int) -> None:
    task = load_task(db, user, task_id, "task:delete")
    record(db, task.project_id, user, "task.deleted", title=task.title)
    project = task.project
    keys = db.scalars(select(Attachment.storage_key).where(Attachment.task_id == task.id)).all()
    db.delete(task)
    db.commit()
    storage.remove(*keys)
    project_changed(project, event="task.deleted", task_id=task_id, actor_id=user.id)
