"""认证接口。

API 层职责（对应 Java 三层中的 Controller）：
- 声明路由、入参出参 Schema、权限依赖；
- 调用 Service，包装统一响应；
- 不写业务逻辑、不直接操作数据库。
"""
from fastapi import APIRouter

from app.core.deps import CurrentUser, DbSession
from app.core.response import ApiResponse, ok
from app.schemas.system import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    TokenPair,
    UserProfile,
)
from app.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", summary="登录", response_model=ApiResponse[TokenPair])
def login(data: LoginRequest, db: DbSession):
    return ok(auth_service.login(db, data.username, data.password))


@router.post("/refresh", summary="刷新令牌", response_model=ApiResponse[TokenPair])
def refresh(data: RefreshRequest, db: DbSession):
    return ok(auth_service.refresh(db, data.refresh_token))


@router.get("/info", summary="当前用户信息", response_model=ApiResponse[UserProfile])
def get_info(current_user: CurrentUser):
    return ok(auth_service.get_profile(current_user))


@router.post("/logout", summary="登出", response_model=ApiResponse[None])
def logout(data: RefreshRequest | None = None):
    auth_service.logout(data.refresh_token if data else None)
    return ok()


@router.post("/password", summary="修改密码", response_model=ApiResponse[None])
def change_password(data: ChangePasswordRequest, current_user: CurrentUser, db: DbSession):
    auth_service.change_password(db, current_user, data.old_password, data.new_password)
    return ok(message="密码修改成功")
