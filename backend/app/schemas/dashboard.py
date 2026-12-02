from pydantic import BaseModel

from app.schemas.project import ProjectOut
from app.schemas.task import TaskOut


class DashboardStats(BaseModel):
    total_projects: int
    active_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    my_open_tasks: int
    overdue_tasks: int


class Dashboard(BaseModel):
    stats: DashboardStats
    recent_projects: list[ProjectOut]
    recent_tasks: list[TaskOut]
