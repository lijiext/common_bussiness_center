"""CRM 仓储：演示企业开发中最常见的多表联合查询写法。

要点：
- 聚合子查询（联系人数、跟进数、最近跟进时间）用 LEFT JOIN 挂到主查询上，
  避免 N+1，也避免 join 导致的行数膨胀；
- 关键字搜索跨表（客户名 OR 联系人名）用 EXISTS 子查询；
- Repository 返回 Select 语句，分页由 core.pagination.paginate 统一执行。
"""
from sqlalchemy import Select, case, exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.crm import Contact, Customer, FollowUp
from app.models.system import User
from app.repositories.base import BaseRepository
from app.schemas.crm import CustomerQuery


class CustomerRepository(BaseRepository[Customer]):
    model = Customer

    def search_stmt(self, q: CustomerQuery) -> Select:
        """客户列表：客户表 JOIN 用户表（负责人） LEFT JOIN 两个聚合子查询。

        等价 SQL：
            SELECT c.*, u.nickname, ct.cnt, fu.cnt, fu.last_at
            FROM crm_customer c
            JOIN sys_user u ON u.id = c.owner_id
            LEFT JOIN (SELECT customer_id, COUNT(*) cnt
                       FROM crm_contact GROUP BY customer_id) ct ON ct.customer_id = c.id
            LEFT JOIN (SELECT customer_id, COUNT(*) cnt, MAX(followed_at) last_at
                       FROM crm_follow_up GROUP BY customer_id) fu ON fu.customer_id = c.id
            WHERE c.is_deleted = false AND ...
        """
        contact_agg = (
            select(Contact.customer_id, func.count(Contact.id).label("contact_count"))
            .group_by(Contact.customer_id)
            .subquery()
        )
        follow_agg = (
            select(
                FollowUp.customer_id,
                func.count(FollowUp.id).label("follow_up_count"),
                func.max(FollowUp.followed_at).label("last_followed_at"),
            )
            .group_by(FollowUp.customer_id)
            .subquery()
        )

        stmt = (
            select(
                Customer.id,
                Customer.name,
                Customer.industry,
                Customer.level,
                Customer.status,
                Customer.source,
                Customer.owner_id,
                func.coalesce(User.nickname, User.username).label("owner_name"),
                func.coalesce(contact_agg.c.contact_count, 0).label("contact_count"),
                func.coalesce(follow_agg.c.follow_up_count, 0).label("follow_up_count"),
                follow_agg.c.last_followed_at,
                Customer.created_at,
            )
            .join(User, User.id == Customer.owner_id)
            .outerjoin(contact_agg, contact_agg.c.customer_id == Customer.id)
            .outerjoin(follow_agg, follow_agg.c.customer_id == Customer.id)
            .where(Customer.is_deleted.is_(False))
            .order_by(Customer.id.desc())
        )

        if q.keyword:
            like = f"%{q.keyword}%"
            has_contact = exists().where(Contact.customer_id == Customer.id, Contact.name.like(like))
            stmt = stmt.where(or_(Customer.name.like(like), has_contact))
        if q.status:
            stmt = stmt.where(Customer.status == q.status)
        if q.level:
            stmt = stmt.where(Customer.level == q.level)
        if q.industry:
            stmt = stmt.where(Customer.industry == q.industry)
        if q.owner_id:
            stmt = stmt.where(Customer.owner_id == q.owner_id)
        return stmt

    def get_detail(self, db: Session, pk: int) -> Customer | None:
        """详情：selectinload 一次性取回联系人与跟进记录，避免 N+1。"""
        stmt = (
            select(Customer)
            .options(
                selectinload(Customer.contacts),
                selectinload(Customer.follow_ups).selectinload(FollowUp.user),
            )
            .where(Customer.id == pk, Customer.is_deleted.is_(False))
        )
        return db.scalars(stmt).first()

    def count_by_status(self, db: Session) -> list[tuple[str, int]]:
        stmt = (
            select(Customer.status, func.count(Customer.id))
            .where(Customer.is_deleted.is_(False))
            .group_by(Customer.status)
        )
        return [(s, c) for s, c in db.execute(stmt).all()]

    def stats_by_owner(self, db: Session) -> list[tuple]:
        """按负责人统计：JOIN + 条件聚合（CASE WHEN）+ 关联子查询。"""
        follow_count = (
            select(func.count(FollowUp.id))
            .join(Customer, Customer.id == FollowUp.customer_id)
            .where(Customer.owner_id == User.id, Customer.is_deleted.is_(False))
            .correlate(User)
            .scalar_subquery()
        )
        stmt = (
            select(
                User.id.label("owner_id"),
                func.coalesce(User.nickname, User.username).label("owner_name"),
                func.count(Customer.id).label("customer_count"),
                # 条件聚合用 CASE WHEN（FILTER 子句 MySQL 不支持，避免使用）
                func.sum(case((Customer.status == "won", 1), else_=0)).label("won_count"),
                follow_count.label("follow_up_count"),
            )
            .join(Customer, Customer.owner_id == User.id)
            .where(Customer.is_deleted.is_(False))
            .group_by(User.id, User.nickname, User.username)
            .order_by(func.count(Customer.id).desc())
        )
        return list(db.execute(stmt).all())


class ContactRepository(BaseRepository[Contact]):
    model = Contact


class FollowUpRepository(BaseRepository[FollowUp]):
    model = FollowUp


customer_repo = CustomerRepository()
contact_repo = ContactRepository()
follow_up_repo = FollowUpRepository()
