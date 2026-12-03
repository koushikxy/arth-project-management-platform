from typing import Annotated

from fastapi import APIRouter, Path

from app.deps import DB, CurrentUser, Pagination
from app.schemas.activity import ActivityOut
from app.schemas.common import Envelope, Page, page_meta
from app.schemas.dashboard import Dashboard
from app.services import activity_service, dashboard_service, project_service

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/stats", response_model=Envelope[Dashboard])
def stats(db: DB, user: CurrentUser):
    return Envelope(data=dashboard_service.build(db, user))


@router.get("/projects/{project_id}/activity", response_model=Page[ActivityOut])
def project_activity(
    project_id: Annotated[int, Path(ge=1, le=2147483647)],
    db: DB,
    user: CurrentUser,
    paging: Pagination,
):
    project_service.load_project(db, user, project_id, "project:view")
    items, total = activity_service.list_activity(db, project_id, paging.page, paging.limit)
    return Page(data=items, meta=page_meta(paging.page, paging.limit, total))
