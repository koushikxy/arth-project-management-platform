from pydantic import BaseModel, ConfigDict


class Envelope[T](BaseModel):
    success: bool = True
    message: str = "OK"
    data: T


class PageMeta(BaseModel):
    page: int
    limit: int
    total: int
    total_pages: int


class Page[T](BaseModel):
    success: bool = True
    message: str = "OK"
    data: list[T]
    meta: PageMeta


def page_meta(page: int, limit: int, total: int) -> PageMeta:
    return PageMeta(page=page, limit=limit, total=total, total_pages=(total + limit - 1) // limit)


class UserBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
