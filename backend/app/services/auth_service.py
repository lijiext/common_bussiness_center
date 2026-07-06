"""认证服务：登录、刷新、登出、修改密码。

Service 层职责（对应 Java 三层中的 Service）：
- 承载业务规则与校验；
- 管理事务边界（commit / rollback）；
- 组合多个 Repository，向 API 层返回 Schema 或 ORM 对象。
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.cache import cache
from app.core.config import settings
from app.core.exceptions import AuthError, BizError, ErrorCode
from app.core.security import (
    TOKEN_TYPE_REFRESH,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.system import User
from app.repositories.system_repo import user_repo
from app.schemas.system import TokenPair, UserProfile

_FAIL_KEY = "login:fail:{username}"
_BLACKLIST_KEY = "token:blacklist:{token}"


class AuthService:
    def login(self, db: Session, username: str, password: str) -> TokenPair:
        fail_key = _FAIL_KEY.format(username=username)

        # 登录失败次数保护（防暴力破解），计数存缓存（Redis / 内存）
        fails = int(cache.get(fail_key) or 0)
        if fails >= settings.LOGIN_MAX_ATTEMPTS:
            raise BizError(
                ErrorCode.ACCOUNT_LOCKED,
                f"失败次数过多，请 {settings.LOGIN_LOCK_MINUTES} 分钟后再试",
            )

        user = user_repo.get_by_username(db, username)
        # 用户不存在与密码错误返回同一提示，避免暴露用户名是否存在
        if user is None or not verify_password(password, user.password_hash):
            cache.incr(fail_key, expire_seconds=settings.LOGIN_LOCK_MINUTES * 60)
            raise BizError(ErrorCode.BAD_CREDENTIALS, "用户名或密码错误")
        if not user.is_active:
            raise BizError(ErrorCode.ACCOUNT_DISABLED, "账号已被禁用，请联系管理员")

        cache.delete(fail_key)
        user.last_login_at = datetime.now(timezone.utc)
        db.commit()

        return TokenPair(
            token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    def refresh(self, db: Session, refresh_token: str) -> TokenPair:
        if cache.get(_BLACKLIST_KEY.format(token=refresh_token)):
            raise AuthError("登录已失效，请重新登录")
        user_id = decode_token(refresh_token, expected_type=TOKEN_TYPE_REFRESH)
        user = user_repo.get(db, user_id)
        if user is None or not user.is_active:
            raise AuthError("账号不可用")

        # 旧 refresh token 立即作废（旋转刷新，防重放）
        self._blacklist(refresh_token)
        return TokenPair(
            token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    def logout(self, refresh_token: str | None) -> None:
        if refresh_token:
            self._blacklist(refresh_token)

    def get_profile(self, user: User) -> UserProfile:
        return UserProfile(
            id=user.id,
            name=user.nickname or user.username,
            avatar=user.avatar,
            introduction=f"角色：{'、'.join(user.role_codes) or '无'}",
            roles=user.role_codes,
            perms=sorted(user.permission_codes),
        )

    def change_password(self, db: Session, user: User, old_password: str, new_password: str) -> None:
        if not verify_password(old_password, user.password_hash):
            raise BizError(ErrorCode.BAD_CREDENTIALS, "原密码不正确")
        user.password_hash = hash_password(new_password)
        db.commit()

    @staticmethod
    def _blacklist(token: str) -> None:
        cache.set(
            _BLACKLIST_KEY.format(token=token),
            "1",
            expire_seconds=settings.REFRESH_TOKEN_EXPIRE_MINUTES * 60,
        )


auth_service = AuthService()
