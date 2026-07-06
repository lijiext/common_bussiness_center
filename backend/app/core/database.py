"""数据库连接与会话管理。

采用 SQLAlchemy 2.0 同步模式：语义直观、生态成熟，配合 FastAPI 的线程池
足以支撑绝大多数企业内部系统的并发量。如需异步可平滑迁移到 async_sessionmaker。
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DB_ECHO,
    pool_pre_ping=True,  # 取连接前先探活，避免 MySQL "server has gone away"
    connect_args=connect_args,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """所有 ORM 模型的基类。"""


def get_db():
    """FastAPI 依赖：每个请求一个会话，请求结束自动归还连接。

    事务边界约定：Service 层负责 commit / rollback，Repository 只 flush。
    """
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
