"""系统模块 Pydantic Schema。

命名约定：XxxCreate（创建入参）/ XxxUpdate（更新入参，字段全可选）/ XxxOut（出参）。
出参统一 from_attributes=True，直接由 ORM 对象序列化。
"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- 认证 ----------
class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)


class TokenPair(BaseModel):
    token: str = Field(description="访问令牌（Bearer）")
    refresh_token: str
    expires_in: int = Field(description="访问令牌有效期（秒）")


class RefreshRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=128, description="至少 8 位")


# ---------- 用户 ----------
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    nickname: str
    email: str
    avatar: str
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime
    roles: list["RoleBrief"] = []


class UserProfile(BaseModel):
    """GET /auth/info 返回，字段与 vue3-element-admin 的 user store 对齐。"""
    id: int
    name: str = Field(description="显示名")
    avatar: str
    introduction: str = ""
    roles: list[str] = Field(description="角色编码列表，前端路由权限用")
    perms: list[str] = Field(description="权限点列表，前端按钮级权限用")


class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)
    nickname: str = ""
    email: EmailStr | None = None
    role_ids: list[int] = []
    is_active: bool = True


class UserUpdate(BaseModel):
    nickname: str | None = None
    email: EmailStr | None = None
    avatar: str | None = None
    is_active: bool | None = None
    role_ids: list[int] | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128, description="填写则重置密码")


# ---------- 角色 / 权限 ----------
class RoleBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str


class PermissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    module: str


class RoleOut(RoleBrief):
    description: str
    permissions: list[PermissionOut] = []
    created_at: datetime


class RoleCreate(BaseModel):
    code: str = Field(min_length=2, max_length=50, pattern=r"^[a-z0-9_]+$")
    name: str = Field(min_length=1, max_length=50)
    description: str = ""
    permission_ids: list[int] = []


class RoleUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    permission_ids: list[int] | None = None


# ---------- 审计日志 ----------
class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    username: str
    action: str
    method: str
    path: str
    params: str
    ip: str
    status_code: int
    duration_ms: int
    created_at: datetime


# ---------- 文件 ----------
class FileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_name: str
    content_type: str
    size: int
    sha256: str
    uploader_id: int
    created_at: datetime
    url: str = ""


UserOut.model_rebuild()
