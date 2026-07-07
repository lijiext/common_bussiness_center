"""审计中间件：自动记录所有写操作（POST/PUT/PATCH/DELETE）。

设计说明：
- 用中间件而非在每个接口手写日志，保证“不会忘记记审计”；
- 操作人由认证依赖写入 request.state（见 core/deps.py）；
- 请求体做长度截断与敏感字段脱敏后入库；
- 审计写入使用独立的数据库会话，且失败不影响业务请求。
"""
import json
import time
from datetime import datetime, timezone

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.system import AuditLog

AUDITED_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
SENSITIVE_FIELDS = {"password", "old_password", "new_password", "password_hash", "refresh_token", "token"}
MAX_PARAMS_LEN = 2000
# 不记录请求体的路径（登录接口的密码即使脱敏也不留痕）
SKIP_BODY_PATHS = {f"{settings.API_V1_PREFIX}/auth/login"}


def _mask(payload) -> str:
    """序列化请求体并脱敏，任何异常都不能影响业务。"""
    try:
        if isinstance(payload, dict):
            masked = {k: ("***" if k in SENSITIVE_FIELDS else v) for k, v in payload.items()}
        else:
            masked = payload
        text = json.dumps(masked, ensure_ascii=False, default=str)
        return text[:MAX_PARAMS_LEN]
    except Exception:
        return ""


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method not in AUDITED_METHODS or not request.url.path.startswith(settings.API_V1_PREFIX):
            return await call_next(request)

        body_summary = ""
        login_username = ""  # 登录请求无 Authorization 头，操作人从 body 的 username 兜底
        if request.url.path in SKIP_BODY_PATHS:
            body_bytes = await request.body()
            try:
                login_username = str(json.loads(body_bytes).get("username", ""))[:50]
            except (ValueError, UnicodeDecodeError, AttributeError):
                pass
        else:
            body_bytes = await request.body()  # starlette 会缓存 body，后续路由仍可读取
            if body_bytes:
                try:
                    body_summary = _mask(json.loads(body_bytes))
                except (ValueError, UnicodeDecodeError):
                    body_summary = f"<{len(body_bytes)} bytes>"

        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = int((time.perf_counter() - started) * 1000)

        try:
            route = request.scope.get("route")
            log = AuditLog(
                user_id=getattr(request.state, "current_user_id", None),
                # 操作人优先取认证依赖写入的 state；登录类请求回退到 body 中的 username
                username=getattr(request.state, "current_username", "") or login_username,
                action=getattr(route, "summary", "") or getattr(route, "name", "") or "",
                method=request.method,
                path=request.url.path,
                params=body_summary,
                ip=request.client.host if request.client else "",
                user_agent=request.headers.get("user-agent", "")[:255],
                status_code=response.status_code,
                duration_ms=duration_ms,
                created_at=datetime.now(timezone.utc),
            )
            with SessionLocal() as session:
                session.add(log)
                session.commit()
        except Exception:  # noqa: BLE001 审计失败绝不能拖垮业务
            pass
        return response
