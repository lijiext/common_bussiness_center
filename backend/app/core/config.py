"""应用配置。

所有可变配置集中在此，通过环境变量或 .env 文件覆盖，代码中不允许出现散落的
硬编码配置。参考 12-Factor App 的配置原则。
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ---- 基本信息 ----
    PROJECT_NAME: str = "Enterprise Admin Template"
    API_V1_PREFIX: str = "/api/v1"
    ENV: str = "dev"  # dev / test / prod
    DEBUG: bool = True

    # ---- 数据库 ----
    # 开发环境默认 SQLite，开箱即用；生产环境通过环境变量切换：
    #   PostgreSQL: postgresql+psycopg2://user:pass@localhost:5432/admin_db
    #   MySQL:      mysql+pymysql://user:pass@localhost:3306/admin_db?charset=utf8mb4
    DATABASE_URL: str = "sqlite:///./dev.db"
    DB_ECHO: bool = False

    # ---- Redis（可选，未配置时自动降级为进程内缓存）----
    REDIS_URL: str = ""

    # ---- 安全 ----
    SECRET_KEY: str = "CHANGE-ME-IN-PRODUCTION-32-bytes-random"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 2
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    # 登录失败锁定：窗口期内失败 N 次锁定
    LOGIN_MAX_ATTEMPTS: int = 5
    LOGIN_LOCK_MINUTES: int = 10

    # ---- 跨域 ----
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:4173"]

    # ---- 文件上传 ----
    UPLOAD_DIR: str = "./storage/uploads"
    UPLOAD_MAX_SIZE_MB: int = 20
    UPLOAD_ALLOWED_EXTENSIONS: list[str] = [
        ".jpg", ".jpeg", ".png", ".gif", ".webp",
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".txt", ".zip",
    ]

    # ---- 分页 ----
    PAGE_SIZE_DEFAULT: int = 20
    PAGE_SIZE_MAX: int = 100


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
