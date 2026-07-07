/** 通用格式化函数：纯函数、无副作用，可被任何组件/store 引用。 */

/**
 * 后端时间统一存 UTC（无时区后缀），补 'Z' 后转本地时区展示。
 * @param {string|null} value ISO 时间串
 * @returns {string} 如 '2026/07/06 22:30:15'，空值返回 ''
 */
export function formatDateTime(value) {
  if (!value) return '';
  const iso = value.endsWith('Z') ? value : value + 'Z';
  return new Date(iso).toLocaleString('zh-CN', { hour12: false });
}

/** 字节数 → 可读大小 */
export function formatFileSize(bytes) {
  if (bytes == null) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
