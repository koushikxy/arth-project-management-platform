from app.models import Project
from app.services.cache import forget_dashboards


def project_changed(project: Project, extra_user_ids: tuple[int, ...] = ()) -> None:
    forget_dashboards({m.user_id for m in project.members} | set(extra_user_ids))
