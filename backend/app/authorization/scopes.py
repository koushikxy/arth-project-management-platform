from sqlalchemy import Select, select

from app.models import ProjectMember


def visible_project_ids(user_id: int) -> Select:
    return select(ProjectMember.project_id).where(ProjectMember.user_id == user_id)
