"""CRM 模块 Schema。"""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CustomerStatus = Literal["lead", "following", "won", "lost"]
CustomerLevel = Literal["A", "B", "C"]
FollowUpType = Literal["phone", "visit", "email", "wechat", "other"]


# ---------- 联系人 ----------
class ContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    title: str = ""
    phone: str = ""
    email: str = ""
    is_primary: bool = False


class ContactOut(ContactIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int


# ---------- 客户 ----------
class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    industry: str = ""
    level: CustomerLevel = "C"
    status: CustomerStatus = "lead"
    source: str = ""
    annual_revenue: float | None = None
    address: str = ""
    remark: str = ""
    owner_id: int | None = Field(default=None, description="不填默认为当前登录人")
    contacts: list[ContactIn] = Field(default=[], description="随客户一并创建的联系人")


class CustomerUpdate(BaseModel):
    name: str | None = None
    industry: str | None = None
    level: CustomerLevel | None = None
    status: CustomerStatus | None = None
    source: str | None = None
    annual_revenue: float | None = None
    address: str | None = None
    remark: str | None = None
    owner_id: int | None = None


class CustomerListItem(BaseModel):
    """列表行：多表联查的聚合结果（负责人名、联系人数、最近跟进）。"""
    id: int
    name: str
    industry: str
    level: str
    status: str
    source: str
    owner_id: int
    owner_name: str
    contact_count: int
    follow_up_count: int
    last_followed_at: datetime | None
    created_at: datetime


class CustomerQuery(BaseModel):
    """列表筛选条件（GET 查询参数）。"""
    keyword: str = Field(default="", description="客户名/联系人名模糊搜索")
    status: CustomerStatus | None = None
    level: CustomerLevel | None = None
    industry: str = ""
    owner_id: int | None = None


class FollowUpOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int
    user_id: int
    user_name: str = ""
    type: str
    content: str
    next_plan: str
    followed_at: datetime


class CustomerDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    industry: str
    level: str
    status: str
    source: str
    annual_revenue: float | None
    address: str
    remark: str
    owner_id: int
    owner_name: str = ""
    created_at: datetime
    updated_at: datetime
    contacts: list[ContactOut] = []
    follow_ups: list[FollowUpOut] = []


# ---------- 跟进记录 ----------
class FollowUpCreate(BaseModel):
    type: FollowUpType = "phone"
    content: str = Field(min_length=1)
    next_plan: str = ""
    followed_at: datetime | None = Field(default=None, description="不填默认当前时间")


# ---------- 统计 ----------
class StatusCount(BaseModel):
    status: str
    count: int


class OwnerStat(BaseModel):
    """按负责人统计：演示 group by + join 聚合。"""
    owner_id: int
    owner_name: str
    customer_count: int
    won_count: int
    follow_up_count: int


class CrmStats(BaseModel):
    total: int
    by_status: list[StatusCount]
    by_owner: list[OwnerStat]
