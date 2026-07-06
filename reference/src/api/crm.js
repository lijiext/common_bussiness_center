import request from '@/utils/request';

const PREFIX = '/api/v1/crm';

// 客户列表（分页 + 多条件筛选，返回联查聚合字段）
export function listCustomers(params) {
  return request({
    url: `${PREFIX}/customers`,
    method: 'get',
    params // { page, page_size, keyword, status, level, industry, owner_id }
  });
}

export function getCustomerStats() {
  return request({
    url: `${PREFIX}/customers/stats`,
    method: 'get'
  });
}

export function getCustomer(id) {
  return request({
    url: `${PREFIX}/customers/${id}`,
    method: 'get'
  });
}

export function createCustomer(data) {
  return request({
    url: `${PREFIX}/customers`,
    method: 'post',
    data
  });
}

export function updateCustomer(id, data) {
  return request({
    url: `${PREFIX}/customers/${id}`,
    method: 'put',
    data
  });
}

export function deleteCustomer(id) {
  return request({
    url: `${PREFIX}/customers/${id}`,
    method: 'delete'
  });
}

export function addContact(customerId, data) {
  return request({
    url: `${PREFIX}/customers/${customerId}/contacts`,
    method: 'post',
    data
  });
}

export function addFollowUp(customerId, data) {
  return request({
    url: `${PREFIX}/customers/${customerId}/follow-ups`,
    method: 'post',
    data // { type, content, next_plan, followed_at }
  });
}
