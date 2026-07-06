import axios from 'axios';
import store from '@/store';
import { getToken, getRefreshToken, setToken, setRefreshToken } from '@/utils/auth';

// 与后端的约定（见 backend/app/core/response.py）：
//   成功: { code: 0, message: 'ok', data: ... }
//   失败: { code: 非0业务错误码, message: '可直接展示的提示' }，HTTP 401/403 用于认证/鉴权
const SUCCESS_CODE = 0;
// 兼容 vue-element-admin 遗留 mock 接口（演示页面），mock 全部移除后可删除
const LEGACY_MOCK_SUCCESS_CODE = 20000;

const service = axios.create({
  baseURL: import.meta.env.VITE_BASE_API, // url = base url + request url
  timeout: 15000
});

// request interceptor：统一携带 Bearer token
service.interceptors.request.use(
  config => {
    const token = getToken();
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
  },
  error => Promise.reject(error)
);

// ---- 401 自动刷新：并发请求只触发一次 refresh，其余请求排队等待 ----
let refreshing = null;

async function refreshToken() {
  if (!refreshing) {
    // 用原生 axios 而非 service，避免刷新请求再次进入拦截器造成死循环
    const base = (import.meta.env.VITE_BASE_API || '/').replace(/\/$/, '');
    refreshing = axios
      .post(`${base}/api/v1/auth/refresh`, {
        refresh_token: getRefreshToken()
      })
      .then(res => {
        const data = res.data.data;
        setToken(data.token);
        setRefreshToken(data.refresh_token);
        return data.token;
      })
      .finally(() => {
        refreshing = null;
      });
  }
  return refreshing;
}

async function handleUnauthorized(error) {
  const original = error.config;
  // 刷新接口本身失败 / 已重试过 → 回登录页
  if (!getRefreshToken() || original._retried || original.url.includes('/auth/refresh')) {
    await store.user().resetToken();
    location.reload();
    return Promise.reject(error);
  }
  original._retried = true;
  const token = await refreshToken().catch(async() => {
    await store.user().resetToken();
    location.reload();
    return Promise.reject(error);
  });
  original.headers['Authorization'] = `Bearer ${token}`;
  return service(original);
}

// response interceptor：按统一响应结构解包
service.interceptors.response.use(
  response => {
    // 文件下载等二进制响应直接透传
    if (response.config.responseType === 'blob') {
      return response;
    }
    const res = response.data;
    if (res.code !== SUCCESS_CODE && res.code !== LEGACY_MOCK_SUCCESS_CODE) {
      ElMessage({ message: res.message || 'Error', type: 'error', duration: 5 * 1000 });
      return Promise.reject(new Error(res.message || 'Error'));
    }
    return res;
  },
  error => {
    const status = error.response?.status;
    if (status === 401) {
      return handleUnauthorized(error);
    }
    const message = error.response?.data?.message || error.message;
    ElMessage({ message, type: 'error', duration: 5 * 1000 });
    return Promise.reject(error);
  }
);

export default service;
