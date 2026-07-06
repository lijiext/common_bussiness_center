"""密码哈希与 JWT 签发/校验。"""
from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.core.exceptions import AuthError, ErrorCode

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _create_token(subject: str, token_type: str, expire_minutes: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,           # 用户 ID
        "type": token_type,       # access / refresh，防止两种 token 混用
        "iat": now,
        "exp": now + timedelta(minutes=expire_minutes),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: int) -> str:
    return _create_token(str(user_id), TOKEN_TYPE_ACCESS, settings.ACCESS_TOKEN_EXPIRE_MINUTES)


def create_refresh_token(user_id: int) -> str:
    return _create_token(str(user_id), TOKEN_TYPE_REFRESH, settings.REFRESH_TOKEN_EXPIRE_MINUTES)


def decode_token(token: str, expected_type: str = TOKEN_TYPE_ACCESS) -> int:
    """校验 token 并返回用户 ID。失败抛 AuthError（HTTP 401）。"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise AuthError("登录已过期，请重新登录", code=ErrorCode.TOKEN_EXPIRED)
    except jwt.InvalidTokenError:
        raise AuthError("无效的登录凭证")

    if payload.get("type") != expected_type:
        raise AuthError("无效的登录凭证")
    return int(payload["sub"])
