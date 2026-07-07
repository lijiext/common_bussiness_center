import request from '@/utils/request';

/** 角色分页列表 @param {{page,page_size,keyword}} params */
export function listRoles(params) {
  return request.get('/roles', { params });
}

/** 全部权限点（角色分配权限时用） */
export function listPermissions() {
  return request.get('/roles/permissions');
}

export function createRole(data) {
  return request.post('/roles', data);
}

export function updateRole(id, data) {
  return request.put(`/roles/${id}`, data);
}

export function deleteRole(id) {
  return request.delete(`/roles/${id}`);
}
