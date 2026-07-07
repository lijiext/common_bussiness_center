import request from '@/utils/request';

/** 客户分页列表（返回多表联查聚合字段：负责人名/联系人数/最近跟进） */
export function listCustomers(params) {
  return request.get('/crm/customers', { params });
}

/** 客户统计（按状态 / 按负责人） */
export function getCustomerStats() {
  return request.get('/crm/customers/stats');
}

/** 客户详情（含联系人列表 + 跟进时间线） */
export function getCustomer(id) {
  return request.get(`/crm/customers/${id}`);
}

/** 创建客户（contacts 可随客户一并创建，后端单事务落库） */
export function createCustomer(data) {
  return request.post('/crm/customers', data);
}

export function updateCustomer(id, data) {
  return request.put(`/crm/customers/${id}`, data);
}

export function deleteCustomer(id) {
  return request.delete(`/crm/customers/${id}`);
}

export function addContact(customerId, data) {
  return request.post(`/crm/customers/${customerId}/contacts`, data);
}

/** 写跟进 @param {{type,content,next_plan}} data */
export function addFollowUp(customerId, data) {
  return request.post(`/crm/customers/${customerId}/follow-ups`, data);
}
