from app.core.realtime import publish
from app.models import Project
from app.services.cache import forget_dashboards


def project_changed(
    project: Project,
    extra_user_ids: tuple[int, ...] = (),
    event: str | None = None,
    **data,
) -> None:
    forget_dashboards({m.user_id for m in project.members} | set(extra_user_ids))
    if event:
        publish(project.id, event, **data)
