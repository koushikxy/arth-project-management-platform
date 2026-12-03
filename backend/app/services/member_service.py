from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import Conflict, NotFound
from app.jobs import enqueue, notify_member_added
from app.models import ProjectMember, Task, TaskStatus, User
from app.schemas.common import UserBrief
from app.schemas.project import MemberIn, MemberOut
from app.services.activity_service import record
from app.services.events import project_changed
from app.services.project_service import load_project


def list_members(db: Session, user: User, project_id: int) -> list[MemberOut]:
    project = load_project(db, user, project_id, "project:view")
    members = sorted(project.members, key=lambda m: (m.user_id != project.owner_id, m.joined_at))
    return [
        MemberOut(
            user=UserBrief.model_validate(m.user),
            joined_at=m.joined_at,
            is_owner=m.user_id == project.owner_id,
        )
        for m in members
    ]


def add_member(db: Session, user: User, project_id: int, data: MemberIn) -> MemberOut:
    project = load_project(db, user, project_id, "project:manage_members")
    target = db.scalar(select(User).where(User.email == data.email))
    if target is None:
        raise NotFound("No registered user has this email")
    if any(m.user_id == target.id for m in project.members):
        raise Conflict("This user is already a member")
    membership = ProjectMember(project_id=project.id, user_id=target.id)
    db.add(membership)
    record(db, project.id, user, "member.added", name=target.name)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("This user is already a member") from None
    project_changed(project, (target.id,), "member.added", user_id=target.id, actor_id=user.id)
    enqueue(notify_member_added, project.id, target.id, user.id)
    return MemberOut(
        user=UserBrief.model_validate(target), joined_at=membership.joined_at, is_owner=False
    )


def remove_member(db: Session, user: User, project_id: int, member_id: int) -> None:
    project = load_project(db, user, project_id, "project:manage_members")
    if member_id == project.owner_id:
        raise Conflict("The project owner can't be removed")
    membership = next((m for m in project.members if m.user_id == member_id), None)
    if membership is None:
        raise NotFound("This user is not a member of the project")
    db.execute(
        update(Task)
        .where(
            Task.project_id == project.id,
            Task.assignee_id == member_id,
            Task.status != TaskStatus.COMPLETED,
        )
        .values(assignee_id=None)
    )
    record(db, project.id, user, "member.removed", name=membership.user.name)
    project.members.remove(membership)
    db.commit()
    project_changed(project, (member_id,), "member.removed", user_id=member_id, actor_id=user.id)
