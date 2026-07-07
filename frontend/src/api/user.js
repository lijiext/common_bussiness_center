import request from '@/utils/request';

/** 用户分页列表 @param {{page,page_size,keyword,is_active}} params */
export function listUsers(params) {
  return request.get('/users', { params });
}

export function createUser(data) {
  return request.post('/users', data);
}

export function updateUser(id, data) {
  return request.put(`/users/${id}`, data);
}

export function deleteUser(id) {
  return request.delete(`/users/${id}`);
}
