import request from '@/utils/request';

/** 审计日志分页列表 @param {{page,page_size,username,action,path,method,start_time,end_time}} params */
export function listAuditLogs(params) {
  return request.get('/audit-logs', { params });
}

/** 按筛选条件导出 CSV（blob 响应由 request.js 透传） */
export function exportAuditLogs(params) {
  return request.get('/audit-logs/export', { params, responseType: 'blob' });
}
