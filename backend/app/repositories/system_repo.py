"""系统模块仓储。"""
from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.system import AuditLog, Permission, Role, UploadedFile, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    def get_by_username(self, db: Session, username: str) -> User | None:
        return self.get_by(db, username=username)

    def search_stmt(self, keyword: str = "", is_active: bool | None = None) -> Select:
        """返回 Select 供分页函数执行（Repository 拼语句，分页在通用层）。"""
        stmt = select(User).options(selectinload(User.roles)).order_by(User.id.desc())
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(or_(User.username.like(like), User.nickname.like(like), User.email.like(like)))
        if is_active is not None:
            stmt = stmt.where(User.is_active == is_active)
        return stmt


class RoleRepository(BaseRepository[Role]):
    model = Role

    def get_by_code(self, db: Session, code: str) -> Role | None:
        return self.get_by(db, code=code)

    def search_stmt(self, keyword: str = "") -> Select:
        stmt = select(Role).options(selectinload(Role.permissions)).order_by(Role.id.asc())
        if keyword:
            like = f"%{keyword}%"
            stmt = stmt.where(or_(Role.code.like(like), Role.name.like(like)))
        return stmt

    def list_by_ids(self, db: Session, ids: list[int]) -> list[Role]:
        if not ids:
            return []
        return list(db.scalars(select(Role).where(Role.id.in_(ids))).all())


class PermissionRepository(BaseRepository[Permission]):
    model = Permission

    def list_by_ids(self, db: Session, ids: list[int]) -> list[Permission]:
        if not ids:
            return []
        return list(db.scalars(select(Permission).where(Permission.id.in_(ids))).all())


class AuditLogRepository(BaseRepository[AuditLog]):
    model = AuditLog

    def search_stmt(
        self,
        username: str = "",
        path: str = "",
        method: str = "",
        action: str = "",
        start_time=None,
        end_time=None,
    ) -> Select:
        stmt = select(AuditLog).order_by(AuditLog.id.desc())
        if username:
            stmt = stmt.where(AuditLog.username.like(f"%{username}%"))
        if path:
            stmt = stmt.where(AuditLog.path.like(f"%{path}%"))
        if method:
            stmt = stmt.where(AuditLog.method == method.upper())
        if action:
            stmt = stmt.where(AuditLog.action.like(f"%{action}%"))
        if start_time is not None:
            stmt = stmt.where(AuditLog.created_at >= start_time)
        if end_time is not None:
            stmt = stmt.where(AuditLog.created_at <= end_time)
        return stmt


class FileRepository(BaseRepository[UploadedFile]):
    model = UploadedFile


user_repo = UserRepository()
role_repo = RoleRepository()
permission_repo = PermissionRepository()
audit_repo = AuditLogRepository()
file_repo = FileRepository()
