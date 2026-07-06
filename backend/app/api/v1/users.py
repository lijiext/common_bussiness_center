"""用户管理接口。"""
from fastapi import APIRouter, Depends, Query

from app.core.deps import CurrentUser, DbSession, require_perms
from app.core.pagination import PageParams, PageResult
from app.core.response import ApiResponse, ok
from app.schemas.system import UserCreate, UserOut, UserUpdate
from app.services.user_service import user_service

router = APIRouter(prefix="/users", tags=["用户管理"])


@router.get(
    "", summary="用户列表",
    response_model=ApiResponse[PageResult[UserOut]],
    dependencies=[require_perms("system:user:list")],
)
def list_users(
    db: DbSession,
    page: PageParams = Depends(),
    keyword: str = Query("", description="用户名/昵称/邮箱模糊搜索"),
    is_active: bool | None = Query(None),
):
    return ok(user_service.search(db, page, keyword, is_active))


@router.post(
    "", summary="创建用户",
    response_model=ApiResponse[UserOut],
    dependencies=[require_perms("system:user:create")],
)
def create_user(data: UserCreate, db: DbSession):
    return ok(user_service.create(db, data))


@router.put(
    "/{user_id}", summary="更新用户",
    response_model=ApiResponse[UserOut],
    dependencies=[require_perms("system:user:update")],
)
def update_user(user_id: int, data: UserUpdate, db: DbSession):
    return ok(user_service.update(db, user_id, data))


@router.delete(
    "/{user_id}", summary="删除用户",
    response_model=ApiResponse[None],
    dependencies=[require_perms("system:user:delete")],
)
def delete_user(user_id: int, db: DbSession, current_user: CurrentUser):
    user_service.delete(db, user_id, current_user)
    return ok(message="删除成功")
