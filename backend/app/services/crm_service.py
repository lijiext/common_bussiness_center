"""CRM 客户管理服务：演示真实业务流的编排。

体现的业务规则：
- 客户与联系人一次事务创建（要么全部成功要么全部回滚）；
- 数据权限：非管理员只能看到/操作自己负责的客户；
- 状态机约束：已成交/已流失的客户不允许直接改回“潜在”；
- 软删除：删除客户是打标记，历史跟进数据可追溯。
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import BizError, ErrorCode, NotFoundError, PermissionDeniedError
from app.core.pagination import PageParams, PageResult, paginate
from app.models.crm import Contact, Customer, FollowUp
from app.models.system import User
from app.repositories.crm_repo import contact_repo, customer_repo, follow_up_repo
from app.repositories.system_repo import user_repo
from app.schemas.crm import (
    ContactIn,
    ContactOut,
    CrmStats,
    CustomerCreate,
    CustomerDetail,
    CustomerListItem,
    CustomerQuery,
    CustomerUpdate,
    FollowUpCreate,
    FollowUpOut,
    OwnerStat,
    StatusCount,
)

ADMIN_ROLE = "admin"

# 不允许的状态回退：已成交/已流失 → 潜在
_FORBIDDEN_TRANSITIONS = {("won", "lead"), ("lost", "lead")}


def _is_admin(user: User) -> bool:
    return ADMIN_ROLE in user.role_codes


class CrmService:
    # ---------- 查询 ----------
    def search(self, db: Session, page: PageParams, q: CustomerQuery, current_user: User) -> PageResult[CustomerListItem]:
        if not _is_admin(current_user):
            q.owner_id = current_user.id  # 数据权限：非管理员强制只看自己的客户
        total, rows = paginate(db, customer_repo.search_stmt(q), page)
        items = [CustomerListItem(**row._mapping) for row in rows]
        return PageResult(total=total, page=page.page, page_size=page.page_size, items=items)

    def get_detail(self, db: Session, customer_id: int, current_user: User) -> CustomerDetail:
        customer = customer_repo.get_detail(db, customer_id)
        if customer is None:
            raise NotFoundError("客户不存在")
        self._check_data_scope(customer, current_user)

        detail = CustomerDetail.model_validate(customer)
        detail.owner_name = customer.owner.nickname or customer.owner.username
        detail.follow_ups = [
            FollowUpOut(
                id=f.id, customer_id=f.customer_id, user_id=f.user_id,
                user_name=f.user.nickname or f.user.username,
                type=f.type, content=f.content, next_plan=f.next_plan, followed_at=f.followed_at,
            )
            for f in customer.follow_ups
        ]
        return detail

    def stats(self, db: Session) -> CrmStats:
        by_status = [StatusCount(status=s, count=c) for s, c in customer_repo.count_by_status(db)]
        by_owner = [OwnerStat(**row._mapping) for row in customer_repo.stats_by_owner(db)]
        return CrmStats(total=sum(s.count for s in by_status), by_status=by_status, by_owner=by_owner)

    # ---------- 写操作 ----------
    def create(self, db: Session, data: CustomerCreate, current_user: User) -> CustomerDetail:
        owner_id = data.owner_id or current_user.id
        if user_repo.get(db, owner_id) is None:
            raise BizError(ErrorCode.PARAM_ERROR, "指定的负责人不存在")

        customer = Customer(
            **data.model_dump(exclude={"contacts", "owner_id"}),
            owner_id=owner_id,
            contacts=[Contact(**c.model_dump()) for c in data.contacts],
        )
        customer_repo.create(db, customer)
        db.commit()  # 客户 + 联系人在同一事务内落库
        return self.get_detail(db, customer.id, current_user)

    def update(self, db: Session, customer_id: int, data: CustomerUpdate, current_user: User) -> CustomerDetail:
        customer = self._get_writable(db, customer_id, current_user)
        changes = data.model_dump(exclude_unset=True)

        new_status = changes.get("status")
        if new_status and (customer.status, new_status) in _FORBIDDEN_TRANSITIONS:
            raise BizError(ErrorCode.OPERATION_FAILED, f"客户状态不允许从 {customer.status} 回退为 {new_status}")
        if "owner_id" in changes and not _is_admin(current_user):
            raise PermissionDeniedError("只有管理员可以转移客户负责人")

        for field, value in changes.items():
            setattr(customer, field, value)
        db.commit()
        return self.get_detail(db, customer_id, current_user)

    def delete(self, db: Session, customer_id: int, current_user: User) -> None:
        customer = self._get_writable(db, customer_id, current_user)
        customer.is_deleted = True  # 软删除，保留历史数据
        db.commit()

    def add_contact(self, db: Session, customer_id: int, data: ContactIn, current_user: User) -> ContactOut:
        customer = self._get_writable(db, customer_id, current_user)
        contact = Contact(customer_id=customer.id, **data.model_dump())
        contact_repo.create(db, contact)
        db.commit()
        return ContactOut.model_validate(contact)

    def add_follow_up(self, db: Session, customer_id: int, data: FollowUpCreate, current_user: User) -> FollowUpOut:
        customer = self._get_writable(db, customer_id, current_user)

        follow_up = FollowUp(
            customer_id=customer.id,
            user_id=current_user.id,
            type=data.type,
            content=data.content,
            next_plan=data.next_plan,
            followed_at=data.followed_at or datetime.now(timezone.utc),
        )
        follow_up_repo.create(db, follow_up)
        # 业务联动：给“潜在”客户写跟进，自动推进为“跟进中”
        if customer.status == "lead":
            customer.status = "following"
        db.commit()
        return FollowUpOut(
            id=follow_up.id, customer_id=follow_up.customer_id, user_id=follow_up.user_id,
            user_name=current_user.nickname or current_user.username,
            type=follow_up.type, content=follow_up.content,
            next_plan=follow_up.next_plan, followed_at=follow_up.followed_at,
        )

    # ---------- 内部 ----------
    def _get_writable(self, db: Session, customer_id: int, current_user: User) -> Customer:
        customer = customer_repo.get(db, customer_id)
        if customer is None or customer.is_deleted:
            raise NotFoundError("客户不存在")
        self._check_data_scope(customer, current_user)
        return customer

    @staticmethod
    def _check_data_scope(customer: Customer, current_user: User) -> None:
        if not _is_admin(current_user) and customer.owner_id != current_user.id:
            raise PermissionDeniedError("无权访问该客户（仅负责人或管理员可见）")


crm_service = CrmService()
