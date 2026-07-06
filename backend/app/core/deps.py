"""FastAPI 依赖注入：当前用户、权限校验。

用法：
    @router.get("/users", dependencies=[Depends(require_perms("system:user:list"))])
    def list_users(current_user: CurrentUser, db: DbSession): ...

CurrentUser / DbSession 是带注解的类型别名，业务代码里一行拿到依赖。
"""
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AuthError, PermissionDeniedError
from app.core.security import decode_token
from app.models.system import User

# auto_error=False：缺少 Authorization 头时不由 fastapi 抛 403，而是走我们统一的 401
_bearer = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: DbSession,
) -> User:
    if credentials is None:
        raise AuthError("请先登录")
    user_id = decode_token(credentials.credentials)
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthError("账号不可用")
    # 挂到 request.state，审计中间件从这里取操作人
    request.state.current_user_id = user.id
    request.state.current_username = user.username
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]

ADMIN_ROLE = "admin"


def require_perms(*perms: str):
    """接口级权限校验依赖工厂。admin 角色拥有全部权限。"""

    def checker(current_user: CurrentUser) -> None:
        if ADMIN_ROLE in current_user.role_codes:
            return
        owned = current_user.permission_codes
        missing = [p for p in perms if p not in owned]
        if missing:
            raise PermissionDeniedError(f"缺少权限：{'、'.join(missing)}")

    return Depends(checker)


def require_roles(*roles: str):
    """角色级校验（粗粒度），一般优先使用 require_perms。"""

    def checker(current_user: CurrentUser) -> None:
        if not set(roles) & set(current_user.role_codes):
            raise PermissionDeniedError(f"需要角色：{'、'.join(roles)}")

    return Depends(checker)
