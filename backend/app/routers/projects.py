from typing import Annotated

from fastapi import APIRouter, Path, Query, Response, status

from app.deps import DB, CurrentUser, Pagination
from app.schemas.common import Envelope, Page, page_meta
from app.schemas.project import MemberIn, MemberOut, ProjectDetail, ProjectIn, ProjectOut
from app.services import member_service, project_service

router = APIRouter(prefix="/projects", tags=["projects"])

ProjectId = Annotated[int, Path(ge=1, le=2147483647)]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=Envelope[ProjectDetail])
def create_project(data: ProjectIn, db: DB, user: CurrentUser):
    project = project_service.create(db, user, data)
    return Envelope(message="Project created", data=project_service.detail(db, user, project))


@router.get("", response_model=Page[ProjectOut])
def list_projects(
    db: DB,
    user: CurrentUser,
    paging: Pagination,
    search: Annotated[str | None, Query(max_length=100)] = None,
):
    items, total = project_service.list_projects(
        db, user, (search or "").strip() or None, paging.page, paging.limit
    )
    return Page(data=items, meta=page_meta(paging.page, paging.limit, total))


@router.get("/{project_id}", response_model=Envelope[ProjectDetail])
def get_project(project_id: ProjectId, db: DB, user: CurrentUser):
    project = project_service.load_project(db, user, project_id, "project:view")
    return Envelope(data=project_service.detail(db, user, project))


@router.put("/{project_id}", response_model=Envelope[ProjectDetail])
def update_project(project_id: ProjectId, data: ProjectIn, db: DB, user: CurrentUser):
    project = project_service.update(db, user, project_id, data)
    return Envelope(message="Project updated", data=project_service.detail(db, user, project))


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: ProjectId, db: DB, user: CurrentUser):
    project_service.delete(db, user, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{project_id}/members", response_model=Envelope[list[MemberOut]])
def list_members(project_id: ProjectId, db: DB, user: CurrentUser):
    return Envelope(data=member_service.list_members(db, user, project_id))


@router.post(
    "/{project_id}/members",
    status_code=status.HTTP_201_CREATED,
    response_model=Envelope[MemberOut],
)
def add_member(project_id: ProjectId, data: MemberIn, db: DB, user: CurrentUser):
    member = member_service.add_member(db, user, project_id, data)
    return Envelope(message="Member added", data=member)


@router.delete("/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    project_id: ProjectId,
    user_id: Annotated[int, Path(ge=1, le=2147483647)],
    db: DB,
    user: CurrentUser,
):
    member_service.remove_member(db, user, project_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
