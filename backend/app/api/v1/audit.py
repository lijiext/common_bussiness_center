"""审计日志查询与导出接口（日志由 AuditMiddleware 自动写入）。"""
import csv
import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.core.deps import DbSession, require_perms
from app.core.pagination import PageParams, PageResult, paginate
from app.core.response import ApiResponse, ok
from app.repositories.system_repo import audit_repo
from app.schemas.system import AuditLogOut

router = APIRouter(prefix="/audit-logs", tags=["审计日志"])

EXPORT_MAX_ROWS = 10000


def _to_naive_utc(value: datetime | None) -> datetime | None:
    """入参可能带时区（前端传 ISO+Z），统一转为无时区 UTC 与库中存储对齐。"""
    if value is None or value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


class AuditQuery:
    """列表与导出共用的筛选条件。"""

    def __init__(
        self,
        username: str = Query("", description="操作人模糊搜索"),
        action: str = Query("", description="操作名模糊搜索，如 登录/删除用户"),
        path: str = Query("", description="接口路径模糊搜索"),
        method: str = Query("", description="HTTP 方法"),
        start_time: datetime | None = Query(None, description="开始时间（ISO 格式）"),
        end_time: datetime | None = Query(None, description="结束时间（ISO 格式）"),
    ):
        self.username = username
        self.action = action
        self.path = path
        self.method = method
        self.start_time = _to_naive_utc(start_time)
        self.end_time = _to_naive_utc(end_time)

    def to_stmt(self):
        return audit_repo.search_stmt(
            username=self.username, path=self.path, method=self.method,
            action=self.action, start_time=self.start_time, end_time=self.end_time,
        )


@router.get(
    "", summary="审计日志列表",
    response_model=ApiResponse[PageResult[AuditLogOut]],
    dependencies=[require_perms("system:audit:list")],
)
def list_audit_logs(db: DbSession, page: PageParams = Depends(), q: AuditQuery = Depends()):
    total, rows = paginate(db, q.to_stmt(), page)
    return ok(PageResult(
        total=total, page=page.page, page_size=page.page_size,
        items=[AuditLogOut.model_validate(r) for r in rows],
    ))


@router.get(
    "/export", summary="导出审计日志 CSV（按当前筛选条件）",
    dependencies=[require_perms("system:audit:list")],
)
def export_audit_logs(db: DbSession, q: AuditQuery = Depends()):
    rows = db.scalars(q.to_stmt().limit(EXPORT_MAX_ROWS)).all()

    buffer = io.StringIO()
    # BOM 让 Excel 直接双击打开时正确识别 UTF-8 中文
    buffer.write("\ufeff")
    writer = csv.writer(buffer)
    writer.writerow(["ID", "时间(UTC)", "操作人", "操作", "方法", "路径", "参数", "IP", "状态码", "耗时ms"])
    for log in rows:
        writer.writerow([
            log.id, log.created_at.isoformat(sep=" ", timespec="seconds"),
            log.username, log.action, log.method, log.path,
            log.params, log.ip, log.status_code, log.duration_ms,
        ])

    filename = f"audit-logs-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}.csv"
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
