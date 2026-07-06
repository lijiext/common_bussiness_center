import request from '@/utils/request';

// 后端接口前缀（vite 开发代理见 vite.config.ts，生产由 Nginx 转发 /api）
const PREFIX = '/api/v1';

export function login(data) {
  return request({
    url: `${PREFIX}/auth/login`,
    method: 'post',
    data // { username, password }
  });
}

export function getInfo() {
  return request({
    url: `${PREFIX}/auth/info`,
    method: 'get'
  });
}

export function logout(refreshToken) {
  return request({
    url: `${PREFIX}/auth/logout`,
    method: 'post',
    data: { refresh_token: refreshToken }
  });
}

export function refreshToken(data) {
  return request({
    url: `${PREFIX}/auth/refresh`,
    method: 'post',
    data // { refresh_token }
  });
}

export function changePassword(data) {
  return request({
    url: `${PREFIX}/auth/password`,
    method: 'post',
    data // { old_password, new_password }
  });
}

// ---- 用户管理（需要 system:user:* 权限）----
export function listUsers(params) {
  return request({
    url: `${PREFIX}/users`,
    method: 'get',
    params // { page, page_size, keyword, is_active }
  });
}

export function createUser(data) {
  return request({
    url: `${PREFIX}/users`,
    method: 'post',
    data
  });
}

export function updateUser(id, data) {
  return request({
    url: `${PREFIX}/users/${id}`,
    method: 'put',
    data
  });
}

export function deleteUser(id) {
  return request({
    url: `${PREFIX}/users/${id}`,
    method: 'delete'
  });
}
