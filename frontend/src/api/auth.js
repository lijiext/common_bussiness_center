/**
 * API 层约定（所有 api/*.js 遵守）：
 * - 一个后端模块一个文件，函数名与后端接口 summary 对应；
 * - 只做"参数 → 请求"的映射，不写业务逻辑、不弹消息（由 request.js 统一处理）；
 * - 页面组件永远 import api 函数，禁止直接 import axios。
 */
import request from '@/utils/request';

/** 登录 @param {{username:string, password:string}} data */
export function login(data) {
  return request.post('/auth/login', data);
}

/** 当前用户信息（roles + perms，登录后与刷新页面时调用） */
export function getInfo() {
  return request.get('/auth/info');
}

/** 登出（携带 refresh_token 让后端拉黑） */
export function logout(refreshToken) {
  return request.post('/auth/logout', { refresh_token: refreshToken });
}

/** 修改密码 @param {{old_password:string, new_password:string}} data */
export function changePassword(data) {
  return request.post('/auth/password', data);
}
