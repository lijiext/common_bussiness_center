"""用户 / 角色管理服务。"""
from sqlalchemy.orm import Session

from app.core.exceptions import BizError, DuplicateError, ErrorCode, NotFoundError
from app.core.pagination import PageParams, PageResult, paginate
from app.core.security import hash_password
from app.models.system import Role, User
from app.repositories.system_repo import permission_repo, role_repo, user_repo
from app.schemas.system import RoleCreate, RoleOut, RoleUpdate, UserCreate, UserOut, UserUpdate


class UserService:
    def search(self, db: Session, page: PageParams, keyword: str = "", is_active: bool | None = None) -> PageResult[UserOut]:
        total, rows = paginate(db, user_repo.search_stmt(keyword, is_active), page)
        return PageResult(
            total=total, page=page.page, page_size=page.page_size,
            items=[UserOut.model_validate(u) for u in rows],
        )

    def create(self, db: Session, data: UserCreate) -> UserOut:
        if user_repo.get_by_username(db, data.username):
            raise DuplicateError(f"用户名 {data.username} 已存在")
        user = User(
            username=data.username,
            password_hash=hash_password(data.password),
            nickname=data.nickname or data.username,
            email=str(data.email or ""),
            is_active=data.is_active,
            roles=role_repo.list_by_ids(db, data.role_ids),
        )
        user_repo.create(db, user)
        db.commit()
        return UserOut.model_validate(user)

    def update(self, db: Session, user_id: int, data: UserUpdate) -> UserOut:
        user = user_repo.get(db, user_id)
        if user is None:
            raise NotFoundError("用户不存在")

        # exclude_unset：只更新调用方显式传入的字段（PATCH 语义）
        changes = data.model_dump(exclude_unset=True)
        if "password" in changes:
            user.password_hash = hash_password(changes.pop("password"))
        if "role_ids" in changes:
            user.roles = role_repo.list_by_ids(db, changes.pop("role_ids"))
        if "email" in changes:
            changes["email"] = str(changes["email"] or "")
        for field, value in changes.items():
            setattr(user, field, value)
        db.commit()
        return UserOut.model_validate(user)

    def delete(self, db: Session, user_id: int, current_user: User) -> None:
        if user_id == current_user.id:
            raise BizError(ErrorCode.OPERATION_FAILED, "不能删除当前登录账号")
        user = user_repo.get(db, user_id)
        if user is None:
            raise NotFoundError("用户不存在")
        user_repo.delete(db, user)
        db.commit()


class RoleService:
    def search(self, db: Session, page: PageParams, keyword: str = "") -> PageResult[RoleOut]:
        total, rows = paginate(db, role_repo.search_stmt(keyword), page)
        return PageResult(
            total=total, page=page.page, page_size=page.page_size,
            items=[RoleOut.model_validate(r) for r in rows],
        )

    def create(self, db: Session, data: RoleCreate) -> RoleOut:
        if role_repo.get_by_code(db, data.code):
            raise DuplicateError(f"角色编码 {data.code} 已存在")
        role = Role(
            code=data.code, name=data.name, description=data.description,
            permissions=permission_repo.list_by_ids(db, data.permission_ids),
        )
        role_repo.create(db, role)
        db.commit()
        return RoleOut.model_validate(role)

    def update(self, db: Session, role_id: int, data: RoleUpdate) -> RoleOut:
        role = role_repo.get(db, role_id)
        if role is None:
            raise NotFoundError("角色不存在")
        changes = data.model_dump(exclude_unset=True)
        if "permission_ids" in changes:
            role.permissions = permission_repo.list_by_ids(db, changes.pop("permission_ids"))
        for field, value in changes.items():
            setattr(role, field, value)
        db.commit()
        return RoleOut.model_validate(role)

    def delete(self, db: Session, role_id: int) -> None:
        role = role_repo.get(db, role_id)
        if role is None:
            raise NotFoundError("角色不存在")
        if role.users:
            raise BizError(ErrorCode.OPERATION_FAILED, f"角色下仍有 {len(role.users)} 个用户，无法删除")
        role_repo.delete(db, role)
        db.commit()


user_service = UserService()
role_service = RoleService()
