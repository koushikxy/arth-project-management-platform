from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.authorization.engine import authorize, can
from app.authorization.scopes import visible_project_ids
from app.core import storage
from app.core.exceptions import NotFound
from app.core.realtime import publish
from app.models import Attachment, Project, ProjectMember, Task, TaskStatus, User
from app.schemas.common import UserBrief
from app.schemas.project import (
    MemberOut,
    ProjectDetail,
    ProjectIn,
    ProjectOut,
    ProjectPermissions,
    TaskCounts,
)
from app.services.activity_service import record
from app.services.cache import forget_dashboards
from app.services.events import project_changed
from app.services.query import like_pattern


def counts_columns():
    member_count = (
        select(func.count(ProjectMember.id))
        .where(ProjectMember.project_id == Project.id)
        .correlate(Project)
        .scalar_subquery()
    )
    task_count = (
        select(func.count(Task.id))
        .where(Task.project_id == Project.id)
        .correlate(Project)
        .scalar_subquery()
    )
    open_count = (
        select(func.count(Task.id))
        .where(Task.project_id == Project.id, Task.status != TaskStatus.COMPLETED)
        .correlate(Project)
        .scalar_subquery()
    )
    return member_count, task_count, open_count


def to_out(user: User, project: Project, members: int, tasks: int, open_tasks: int) -> ProjectOut:
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description,
        owner=UserBrief.model_validate(project.owner),
        member_count=members,
        task_count=tasks,
        open_task_count=open_tasks,
        created_at=project.created_at,
        updated_at=project.updated_at,
        permissions=ProjectPermissions(
            update=can(user, "project:update", project),
            delete=can(user, "project:delete", project),
            manage_members=can(user, "project:manage_members", project),
        ),
    )


def get_project(db: Session, project_id: int) -> Project:
    project = db.scalar(
        select(Project)
        .where(Project.id == project_id)
        .options(
            selectinload(Project.owner),
            selectinload(Project.members).selectinload(ProjectMember.user),
        )
        .execution_options(populate_existing=True)
    )
    if project is None:
        raise NotFound("Project not found")
    return project


def load_project(db: Session, user: User, project_id: int, action: str) -> Project:
    project = get_project(db, project_id)
    authorize(user, action, project)
    return project


def list_projects(
    db: Session, user: User, search: str | None, page: int, limit: int
) -> tuple[list[ProjectOut], int]:
    filters = [Project.id.in_(visible_project_ids(user.id))]
    if search:
        pattern = like_pattern(search)
        filters.append(
            or_(
                Project.name.ilike(pattern, escape="\\"),
                Project.description.ilike(pattern, escape="\\"),
            )
        )
    total = db.scalar(select(func.count(Project.id)).where(*filters))
    rows = db.execute(
        select(Project, *counts_columns())
        .where(*filters)
        .options(selectinload(Project.owner), selectinload(Project.members))
        .order_by(Project.updated_at.desc(), Project.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    return [to_out(user, *row) for row in rows], total


def detail(db: Session, user: User, project: Project) -> ProjectDetail:
    members, tasks, open_tasks = db.execute(
        select(*counts_columns()).select_from(Project).where(Project.id == project.id)
    ).one()
    by_status = dict(
        db.execute(
            select(Task.status, func.count(Task.id))
            .where(Task.project_id == project.id)
            .group_by(Task.status)
        ).all()
    )
    member_rows = sorted(
        project.members, key=lambda m: (m.user_id != project.owner_id, m.joined_at)
    )
    return ProjectDetail(
        **to_out(user, project, members, tasks, open_tasks).model_dump(),
        members=[
            MemberOut(
                user=UserBrief.model_validate(m.user),
                joined_at=m.joined_at,
                is_owner=m.user_id == project.owner_id,
            )
            for m in member_rows
        ],
        task_counts=TaskCounts(**by_status),
    )


def create(db: Session, user: User, data: ProjectIn) -> Project:
    project = Project(name=data.name, description=data.description, owner_id=user.id)
    project.members.append(ProjectMember(user_id=user.id))
    db.add(project)
    db.flush()
    record(db, project.id, user, "project.created", name=project.name)
    db.commit()
    project = get_project(db, project.id)
    project_changed(project)
    return project


def update(db: Session, user: User, project_id: int, data: ProjectIn) -> Project:
    project = load_project(db, user, project_id, "project:update")
    project.name = data.name
    project.description = data.description
    record(db, project.id, user, "project.updated", name=project.name)
    db.commit()
    project_changed(project, event="project.updated", actor_id=user.id)
    return project


def delete(db: Session, user: User, project_id: int) -> None:
    project = load_project(db, user, project_id, "project:delete")
    member_ids = tuple(m.user_id for m in project.members)
    keys = db.scalars(
        select(Attachment.storage_key).join(Task).where(Task.project_id == project.id)
    ).all()
    db.delete(project)
    db.commit()
    storage.remove(*keys)
    forget_dashboards(member_ids)
    publish(project_id, "project.deleted", actor_id=user.id)
