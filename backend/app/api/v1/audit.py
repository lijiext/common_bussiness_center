"""审计日志查询接口（日志由 AuditMiddleware 自动写入）。"""
from fastapi import APIRouter, Depends, Query

from app.core.deps import DbSession, require_perms
from app.core.pagination import PageParams, PageResult, paginate
from app.core.response import ApiResponse, ok
from app.repositories.system_repo import audit_repo
from app.schemas.system import AuditLogOut

router = APIRouter(prefix="/audit-logs", tags=["审计日志"])


@router.get(
    "", summary="审计日志列表",
    response_model=ApiResponse[PageResult[AuditLogOut]],
    dependencies=[require_perms("system:audit:list")],
)
def list_audit_logs(
    db: DbSession,
    page: PageParams = Depends(),
    username: str = Query(""),
    path: str = Query(""),
    method: str = Query(""),
):
    total, rows = paginate(db, audit_repo.search_stmt(username, path, method), page)
    return ok(PageResult(
        total=total, page=page.page, page_size=page.page_size,
        items=[AuditLogOut.model_validate(r) for r in rows],
    ))
