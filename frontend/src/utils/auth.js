/**
 * 令牌存取。集中封装的意义：
 * 1. 存储介质可整体替换（Cookie ↔ localStorage）而不动业务代码；
 * 2. key 名只出现在这一个文件里。
 *
 * 用 Cookie 而非 localStorage：可设过期时间、关浏览器可清（会话级）。
 * 注意本方案 JS 可读取 token（XSS 风险由 Vue 的默认转义 + CSP 缓解）；
 * 更高安全要求可改 httpOnly Cookie + 后端 Session，见 docs/07。
 */
import Cookies from 'js-cookie';

const TOKEN_KEY = 'Admin-Token';
const REFRESH_TOKEN_KEY = 'Admin-Refresh-Token';

export function getToken() {
  return Cookies.get(TOKEN_KEY);
}

export function setToken(token) {
  return Cookies.set(TOKEN_KEY, token);
}

export function getRefreshToken() {
  return Cookies.get(REFRESH_TOKEN_KEY);
}

export function setRefreshToken(token) {
  // 与后端 refresh token 有效期（7 天）对齐
  return Cookies.set(REFRESH_TOKEN_KEY, token, { expires: 7 });
}

export function clearTokens() {
  Cookies.remove(TOKEN_KEY);
  Cookies.remove(REFRESH_TOKEN_KEY);
}
