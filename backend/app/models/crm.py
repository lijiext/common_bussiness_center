"""CRM 示例模块模型：客户 / 联系人 / 跟进记录。

演示真实业务中最常见的建模场景：
- 一对多（客户 → 联系人、客户 → 跟进记录）
- 跨模块外键（客户负责人 → 系统用户）
- 枚举字段用短字符串存储 + 应用层校验（比数据库枚举更易演进）
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, PkInteger, TimestampMixin

# 客户状态机：潜在 → 跟进中 → 已成交 / 已流失
CUSTOMER_STATUSES = ("lead", "following", "won", "lost")
CUSTOMER_LEVELS = ("A", "B", "C")
FOLLOW_UP_TYPES = ("phone", "visit", "email", "wechat", "other")


class Customer(IdMixin, TimestampMixin, Base):
    __tablename__ = "crm_customer"

    name: Mapped[str] = mapped_column(String(100), index=True, comment="客户名称（公司名）")
    industry: Mapped[str] = mapped_column(String(50), default="", index=True, comment="行业")
    level: Mapped[str] = mapped_column(String(1), default="C", comment="客户等级 A/B/C")
    status: Mapped[str] = mapped_column(String(20), default="lead", index=True, comment="状态")
    source: Mapped[str] = mapped_column(String(50), default="", comment="来源渠道")
    annual_revenue: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True, comment="年营收（万元）")
    address: Mapped[str] = mapped_column(String(200), default="")
    remark: Mapped[str] = mapped_column(Text, default="")
    owner_id: Mapped[int] = mapped_column(
        PkInteger, ForeignKey("sys_user.id"), index=True, comment="负责人（销售）"
    )
    is_deleted: Mapped[bool] = mapped_column(default=False, index=True, comment="软删除标记")

    owner = relationship("User", lazy="joined")
    contacts: Mapped[list["Contact"]] = relationship(
        back_populates="customer", cascade="all, delete-orphan", lazy="selectin"
    )
    follow_ups: Mapped[list["FollowUp"]] = relationship(
        back_populates="customer", cascade="all, delete-orphan",
        order_by="FollowUp.followed_at.desc()",
    )


class Contact(IdMixin, TimestampMixin, Base):
    __tablename__ = "crm_contact"

    customer_id: Mapped[int] = mapped_column(
        PkInteger, ForeignKey("crm_customer.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(50), comment="联系人姓名")
    title: Mapped[str] = mapped_column(String(50), default="", comment="职位")
    phone: Mapped[str] = mapped_column(String(30), default="")
    email: Mapped[str] = mapped_column(String(120), default="")
    is_primary: Mapped[bool] = mapped_column(default=False, comment="是否主联系人")

    customer: Mapped[Customer] = relationship(back_populates="contacts")


class FollowUp(IdMixin, TimestampMixin, Base):
    __tablename__ = "crm_follow_up"

    customer_id: Mapped[int] = mapped_column(
        PkInteger, ForeignKey("crm_customer.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int] = mapped_column(PkInteger, ForeignKey("sys_user.id"), index=True, comment="跟进人")
    type: Mapped[str] = mapped_column(String(20), default="phone", comment="跟进方式")
    content: Mapped[str] = mapped_column(Text, comment="跟进内容")
    next_plan: Mapped[str] = mapped_column(String(200), default="", comment="下一步计划")
    followed_at: Mapped[datetime] = mapped_column(DateTime, index=True, comment="跟进时间")

    customer: Mapped[Customer] = relationship(back_populates="follow_ups")
    user = relationship("User", lazy="joined")
