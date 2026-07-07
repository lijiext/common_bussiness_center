/**
 * axios 统一封装 —— 前端与后端契约的唯一落点。
 *
 * 后端契约（backend/app/core/response.py）：
 *   成功: { code: 0, message: 'ok', data: ... }
 *   业务失败: HTTP 200 + { code: 非0, message: '可直接展示的提示' }
 *   未登录/过期: HTTP 401；无权限: HTTP 403
 *
 * 本封装做四件事：
 *   1. 请求自动携带 Authorization: Bearer <token>
 *   2. 响应按 code 解包：成功返回整个 {code,message,data}，失败统一弹错并 reject
 *   3. 401 时用 refresh_token 无感续期并重放原请求（并发只刷新一次）
 *   4. blob（文件下载）不解包直接透传
 */
import axios from 'axios';
import { ElMessage } from 'element-plus';
import { getToken, getRefreshToken, setToken, setRefreshToken, clearTokens } from './auth';

const service = axios.create({
  baseURL: import.meta.env.VITE_BASE_API, // '/api/v1'，开发经 vite 代理到后端
  timeout: 15000
});

// ---------------- 请求拦截器 ----------------
service.interceptors.request.use(config => {
  const token = getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ---------------- 401 无感刷新 ----------------
// 关键点：并发多个请求同时 401 时，只发起一次 refresh，
// 其余请求 await 同一个 Promise，拿到新 token 后各自重放。
let refreshingPromise = null;

function refreshAccessToken() {
  if (!refreshingPromise) {
    // 用原生 axios 而不是 service：避免刷新请求本身再进拦截器造成死循环
    refreshingPromise = axios
      .post(`${import.meta.env.VITE_BASE_API}/auth/refresh`, {
        refresh_token: getRefreshToken()
      })
      .then(res => {
        const { token, refresh_token: newRefresh } = res.data.data;
        setToken(token);
        setRefreshToken(newRefresh); // 后端令牌旋转：每次刷新都换发新 refresh_token
        return token;
      })
      .finally(() => {
        refreshingPromise = null;
      });
  }
  return refreshingPromise;
}

async function handle401(error) {
  const original = error.config;
  const isRefreshCall = original.url.includes('/auth/refresh');
  // 没有 refresh_token / 已重试过 / 刷新接口本身 401 → 彻底登出
  if (!getRefreshToken() || original._retried || isRefreshCall) {
    clearTokens();
    // 整页刷新回登录页：确保 pinia 等内存状态全部重置
    window.location.href = '/login';
    return Promise.reject(error);
  }
  original._retried = true;
  try {
    const token = await refreshAccessToken();
    original.headers.Authorization = `Bearer ${token}`;
    return service(original); // 重放原请求
  } catch {
    clearTokens();
    window.location.href = '/login';
    return Promise.reject(error);
  }
}

// ---------------- 响应拦截器 ----------------
service.interceptors.response.use(
  response => {
    if (response.config.responseType === 'blob') {
      return response;
    }
    const res = response.data;
    if (res.code !== 0) {
      ElMessage.error(res.message || '请求失败');
      return Promise.reject(new Error(res.message || 'Error'));
    }
    return res; // 调用方拿到 { code, message, data }
  },
  error => {
    if (error.response?.status === 401) {
      return handle401(error);
    }
    // 403（无权限）等：优先展示后端返回的 message
    const message = error.response?.data?.message || error.message || '网络异常';
    ElMessage.error(message);
    return Promise.reject(error);
  }
);

export default service;
