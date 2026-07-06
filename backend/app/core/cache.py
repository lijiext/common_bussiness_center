"""缓存抽象：优先 Redis，未配置时降级为进程内字典。

好处：
- 开发环境无需启动 Redis 即可跑通全部功能；
- 业务代码只依赖 Cache 接口，切换实现零改动；
- 生产环境配置 REDIS_URL 后自动启用 Redis（多实例部署必须使用 Redis）。
"""
import threading
import time
from typing import Protocol

from app.core.config import settings


class Cache(Protocol):
    def get(self, key: str) -> str | None: ...
    def set(self, key: str, value: str, expire_seconds: int | None = None) -> None: ...
    def delete(self, key: str) -> None: ...
    def incr(self, key: str, expire_seconds: int | None = None) -> int: ...


class MemoryCache:
    """进程内缓存，仅用于开发/单实例。带过期时间，线程安全。"""

    def __init__(self):
        self._data: dict[str, tuple[str, float | None]] = {}
        self._lock = threading.Lock()

    def _alive(self, key: str) -> str | None:
        item = self._data.get(key)
        if item is None:
            return None
        value, expire_at = item
        if expire_at is not None and time.time() > expire_at:
            del self._data[key]
            return None
        return value

    def get(self, key: str) -> str | None:
        with self._lock:
            return self._alive(key)

    def set(self, key: str, value: str, expire_seconds: int | None = None) -> None:
        expire_at = time.time() + expire_seconds if expire_seconds else None
        with self._lock:
            self._data[key] = (value, expire_at)

    def delete(self, key: str) -> None:
        with self._lock:
            self._data.pop(key, None)

    def incr(self, key: str, expire_seconds: int | None = None) -> int:
        with self._lock:
            current = self._alive(key)
            value = int(current or 0) + 1
            _, expire_at = self._data.get(key, (None, None))
            if current is None:
                expire_at = time.time() + expire_seconds if expire_seconds else None
            self._data[key] = (str(value), expire_at)
            return value


class RedisCache:
    def __init__(self, url: str):
        import redis

        self._client = redis.from_url(url, decode_responses=True)

    def get(self, key: str) -> str | None:
        return self._client.get(key)

    def set(self, key: str, value: str, expire_seconds: int | None = None) -> None:
        self._client.set(key, value, ex=expire_seconds)

    def delete(self, key: str) -> None:
        self._client.delete(key)

    def incr(self, key: str, expire_seconds: int | None = None) -> int:
        value = self._client.incr(key)
        if value == 1 and expire_seconds:
            self._client.expire(key, expire_seconds)
        return value


def _build_cache() -> Cache:
    if settings.REDIS_URL:
        return RedisCache(settings.REDIS_URL)
    return MemoryCache()


cache: Cache = _build_cache()
