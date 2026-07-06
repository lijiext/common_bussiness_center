"""通用仓储基类。

Repository 层职责（对应 Java 三层中的 DAO/Mapper）：
- 只做数据访问：拼 SQL、执行查询、flush；
- 不开启/提交事务（事务边界在 Service 层）；
- 不抛业务异常、不做权限判断。

利用 Python 泛型 + 类属性实现零样板的通用 CRUD：子类只需声明 model。
"""
from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    model: type[ModelT]

    def get(self, db: Session, pk: int) -> ModelT | None:
        return db.get(self.model, pk)

    def get_by(self, db: Session, **filters) -> ModelT | None:
        stmt = select(self.model).filter_by(**filters)
        return db.scalars(stmt).first()

    def list_all(self, db: Session, **filters) -> list[ModelT]:
        stmt = select(self.model).filter_by(**filters)
        return list(db.scalars(stmt).all())

    def create(self, db: Session, obj: ModelT) -> ModelT:
        db.add(obj)
        db.flush()  # 拿到自增 ID，但不提交事务
        return obj

    def delete(self, db: Session, obj: ModelT) -> None:
        db.delete(obj)
        db.flush()
