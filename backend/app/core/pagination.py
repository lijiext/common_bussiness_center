"""分页：请求参数 + 响应结构 + 通用执行函数。

用法（API 层）：
    @router.get("/users")
    def list_users(page: PageParams = Depends(), ...):
        return ok(user_service.search(db, page, keyword))

Service/Repository 层组装好 Select 语句后调用 paginate() 即可。
"""
from typing import Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.config import settings

T = TypeVar("T")


class PageParams:
    """分页查询参数（作为 FastAPI 依赖使用，自动出现在 OpenAPI 文档）。"""

    def __init__(
        self,
        page: int = Query(1, ge=1, description="页码，从 1 开始"),
        page_size: int = Query(
            settings.PAGE_SIZE_DEFAULT,
            ge=1,
            le=settings.PAGE_SIZE_MAX,
            description=f"每页条数，最大 {settings.PAGE_SIZE_MAX}",
        ),
    ):
        self.page = page
        self.page_size = page_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class PageResult(BaseModel, Generic[T]):
    total: int
    page: int
    page_size: int
    items: list[T]


def paginate(db: Session, stmt: Select, params: PageParams) -> tuple[int, list]:
    """执行 count + 分页查询，返回 (total, rows)。

    count 使用子查询包装，对 join / group by 的语句同样正确。
    """
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = db.execute(stmt.offset(params.offset).limit(params.page_size)).all()
    # 单实体查询时解包 Row，保持调用方拿到的是 ORM 对象本身
    if rows and len(rows[0]) == 1:
        rows = [r[0] for r in rows]
    return total or 0, rows
