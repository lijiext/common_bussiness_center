"""角色与权限点管理接口。"""
from fastapi import APIRouter, Depends, Query

from app.core.deps import DbSession, require_perms
from app.core.pagination import PageParams, PageResult
from app.core.response import ApiResponse, ok
from app.repositories.system_repo import permission_repo
from app.schemas.system import PermissionOut, RoleCreate, RoleOut, RoleUpdate
from app.services.user_service import role_service

router = APIRouter(prefix="/roles", tags=["角色管理"])


@router.get(
    "", summary="角色列表",
    response_model=ApiResponse[PageResult[RoleOut]],
    dependencies=[require_perms("system:role:list")],
)
def list_roles(
    db: DbSession,
    page: PageParams = Depends(),
    keyword: str = Query("", description="角色编码/名称模糊搜索"),
):
    return ok(role_service.search(db, page, keyword))


@router.get(
    "/permissions", summary="全部权限点（分配权限时用）",
    response_model=ApiResponse[list[PermissionOut]],
    dependencies=[require_perms("system:role:list")],
)
def list_permissions(db: DbSession):
    return ok([PermissionOut.model_validate(p) for p in permission_repo.list_all(db)])


@router.post(
    "", summary="创建角色",
    response_model=ApiResponse[RoleOut],
    dependencies=[require_perms("system:role:create")],
)
def create_role(data: RoleCreate, db: DbSession):
    return ok(role_service.create(db, data))


@router.put(
    "/{role_id}", summary="更新角色",
    response_model=ApiResponse[RoleOut],
    dependencies=[require_perms("system:role:update")],
)
def update_role(role_id: int, data: RoleUpdate, db: DbSession):
    return ok(role_service.update(db, role_id, data))


@router.delete(
    "/{role_id}", summary="删除角色",
    response_model=ApiResponse[None],
    dependencies=[require_perms("system:role:delete")],
)
def delete_role(role_id: int, db: DbSession):
    role_service.delete(db, role_id)
    return ok(message="删除成功")
