"""CRM 客户管理接口（业务模块改造示例，见 docs/05-CRM改造案例）。"""
from fastapi import APIRouter, Depends

from app.core.deps import CurrentUser, DbSession, require_perms
from app.core.pagination import PageParams, PageResult
from app.core.response import ApiResponse, ok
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
)
from app.services.crm_service import crm_service

router = APIRouter(prefix="/crm/customers", tags=["CRM 客户管理"])


@router.get(
    "", summary="客户列表（多表联查）",
    response_model=ApiResponse[PageResult[CustomerListItem]],
    dependencies=[require_perms("crm:customer:list")],
)
def list_customers(
    db: DbSession,
    current_user: CurrentUser,
    page: PageParams = Depends(),
    q: CustomerQuery = Depends(),
):
    return ok(crm_service.search(db, page, q, current_user))


@router.get(
    "/stats", summary="客户统计（按状态/负责人）",
    response_model=ApiResponse[CrmStats],
    dependencies=[require_perms("crm:customer:list")],
)
def customer_stats(db: DbSession):
    return ok(crm_service.stats(db))


@router.get(
    "/{customer_id}", summary="客户详情（含联系人与跟进记录）",
    response_model=ApiResponse[CustomerDetail],
    dependencies=[require_perms("crm:customer:read")],
)
def get_customer(customer_id: int, db: DbSession, current_user: CurrentUser):
    return ok(crm_service.get_detail(db, customer_id, current_user))


@router.post(
    "", summary="创建客户（可携带联系人）",
    response_model=ApiResponse[CustomerDetail],
    dependencies=[require_perms("crm:customer:create")],
)
def create_customer(data: CustomerCreate, db: DbSession, current_user: CurrentUser):
    return ok(crm_service.create(db, data, current_user))


@router.put(
    "/{customer_id}", summary="更新客户",
    response_model=ApiResponse[CustomerDetail],
    dependencies=[require_perms("crm:customer:update")],
)
def update_customer(customer_id: int, data: CustomerUpdate, db: DbSession, current_user: CurrentUser):
    return ok(crm_service.update(db, customer_id, data, current_user))


@router.delete(
    "/{customer_id}", summary="删除客户（软删除）",
    response_model=ApiResponse[None],
    dependencies=[require_perms("crm:customer:delete")],
)
def delete_customer(customer_id: int, db: DbSession, current_user: CurrentUser):
    crm_service.delete(db, customer_id, current_user)
    return ok(message="删除成功")


@router.post(
    "/{customer_id}/contacts", summary="新增联系人",
    response_model=ApiResponse[ContactOut],
    dependencies=[require_perms("crm:customer:update")],
)
def add_contact(customer_id: int, data: ContactIn, db: DbSession, current_user: CurrentUser):
    return ok(crm_service.add_contact(db, customer_id, data, current_user))


@router.post(
    "/{customer_id}/follow-ups", summary="新增跟进记录",
    response_model=ApiResponse[FollowUpOut],
    dependencies=[require_perms("crm:customer:follow")],
)
def add_follow_up(customer_id: int, data: FollowUpCreate, db: DbSession, current_user: CurrentUser):
    return ok(crm_service.add_follow_up(db, customer_id, data, current_user))
