import request from '@/utils/request';

/** 审计日志分页列表 @param {{page,page_size,username,path,method}} params */
export function listAuditLogs(params) {
  return request.get('/audit-logs', { params });
}
