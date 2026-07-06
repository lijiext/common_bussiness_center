"""系统模块模型：用户 / 角色 / 权限点 / 审计日志 / 上传文件。

RBAC 模型：用户 —(多对多)— 角色 —(多对多)— 权限点。
- 角色 code（如 admin / editor）用于前端路由级别的粗粒度控制；
- 权限点 code（如 system:user:create）用于后端接口级别的细粒度控制。
"""
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, PkInteger, TimestampMixin

user_role = Table(
    "sys_user_role",
    Base.metadata,
    Column("user_id", PkInteger, ForeignKey("sys_user.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", PkInteger, ForeignKey("sys_role.id", ondelete="CASCADE"), primary_key=True),
)

role_permission = Table(
    "sys_role_permission",
    Base.metadata,
    Column("role_id", PkInteger, ForeignKey("sys_role.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", PkInteger, ForeignKey("sys_permission.id", ondelete="CASCADE"), primary_key=True),
)


class User(IdMixin, TimestampMixin, Base):
    __tablename__ = "sys_user"

    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, comment="登录名")
    password_hash: Mapped[str] = mapped_column(String(128), comment="bcrypt 哈希")
    nickname: Mapped[str] = mapped_column(String(50), default="", comment="显示名")
    email: Mapped[str] = mapped_column(String(120), default="", comment="邮箱")
    avatar: Mapped[str] = mapped_column(String(255), default="", comment="头像 URL")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="是否启用")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    roles: Mapped[list["Role"]] = relationship(secondary=user_role, back_populates="users", lazy="selectin")

    @property
    def role_codes(self) -> list[str]:
        return [r.code for r in self.roles]

    @property
    def permission_codes(self) -> set[str]:
        return {p.code for r in self.roles for p in r.permissions}


class Role(IdMixin, TimestampMixin, Base):
    __tablename__ = "sys_role"

    code: Mapped[str] = mapped_column(String(50), unique=True, comment="角色编码，如 admin")
    name: Mapped[str] = mapped_column(String(50), comment="角色名称，如 系统管理员")
    description: Mapped[str] = mapped_column(String(200), default="")

    users: Mapped[list[User]] = relationship(secondary=user_role, back_populates="roles")
    permissions: Mapped[list["Permission"]] = relationship(
        secondary=role_permission, back_populates="roles", lazy="selectin"
    )


class Permission(IdMixin, Base):
    __tablename__ = "sys_permission"

    code: Mapped[str] = mapped_column(String(100), unique=True, comment="权限点，如 system:user:create")
    name: Mapped[str] = mapped_column(String(100), comment="权限名称")
    module: Mapped[str] = mapped_column(String(50), default="", index=True, comment="所属模块，如 system/crm")

    roles: Mapped[list[Role]] = relationship(secondary=role_permission, back_populates="permissions")


class AuditLog(IdMixin, Base):
    __tablename__ = "sys_audit_log"

    user_id: Mapped[int | None] = mapped_column(PkInteger, nullable=True, index=True)
    username: Mapped[str] = mapped_column(String(50), default="", comment="冗余登录名，用户删除后仍可追溯")
    action: Mapped[str] = mapped_column(String(200), default="", comment="操作描述（取自接口 summary）")
    method: Mapped[str] = mapped_column(String(10))
    path: Mapped[str] = mapped_column(String(200), index=True)
    params: Mapped[str] = mapped_column(Text, default="", comment="请求参数摘要（已脱敏）")
    ip: Mapped[str] = mapped_column(String(45), default="")
    user_agent: Mapped[str] = mapped_column(String(255), default="")
    status_code: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, comment="耗时毫秒")
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class UploadedFile(IdMixin, TimestampMixin, Base):
    __tablename__ = "sys_file"

    original_name: Mapped[str] = mapped_column(String(255), comment="原始文件名")
    stored_name: Mapped[str] = mapped_column(String(255), unique=True, comment="磁盘存储名（uuid+后缀）")
    content_type: Mapped[str] = mapped_column(String(100), default="")
    size: Mapped[int] = mapped_column(Integer, comment="字节数")
    sha256: Mapped[str] = mapped_column(String(64), index=True, comment="内容哈希，可用于秒传/去重")
    uploader_id: Mapped[int] = mapped_column(PkInteger, index=True)
