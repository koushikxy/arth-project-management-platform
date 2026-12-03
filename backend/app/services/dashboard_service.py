from sqlalchemy import and_, distinct, func, select
from sqlalchemy.orm import Session

from app.authorization.scopes import visible_project_ids
from app.models import Task, TaskStatus, User
from app.schemas.dashboard import Dashboard, DashboardStats
from app.schemas.task import today
from app.services import project_service, task_service
from app.services.cache import DASHBOARD_TTL, dashboard_key, get_json, set_json


def build(db: Session, user: User) -> Dashboard:
    cached = get_json(dashboard_key(user.id))
    if cached:
        return Dashboard.model_validate(cached)
    dashboard = compute(db, user)
    set_json(dashboard_key(user.id), dashboard.model_dump(mode="json"), DASHBOARD_TTL)
    return dashboard


def compute(db: Session, user: User) -> Dashboard:
    visible = visible_project_ids(user.id)
    open_task = Task.status != TaskStatus.COMPLETED
    total_projects = db.scalar(select(func.count()).select_from(visible.subquery()))
    row = db.execute(
        select(
            func.count(Task.id),
            func.count(Task.id).filter(Task.status == TaskStatus.COMPLETED),
            func.count(distinct(Task.project_id)).filter(open_task),
            func.count(Task.id).filter(and_(open_task, Task.assignee_id == user.id)),
            func.count(Task.id).filter(and_(open_task, Task.due_date < today())),
        ).where(Task.project_id.in_(visible))
    ).one()
    total, completed, active, mine, overdue = row
    stats = DashboardStats(
        total_projects=total_projects,
        active_projects=active,
        total_tasks=total,
        completed_tasks=completed,
        pending_tasks=total - completed,
        my_open_tasks=mine,
        overdue_tasks=overdue,
    )
    projects, _ = project_service.list_projects(db, user, None, 1, 5)
    tasks, _ = task_service.list_tasks(db, user, task_service.TaskFilters(sort="-updated_at"), 1, 5)
    return Dashboard(stats=stats, recent_projects=projects, recent_tasks=tasks)
