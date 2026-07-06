/** CRM 客户管理模块路由（业务模块改造示例，对应后端 /api/v1/crm/*） */
import type { RouteRecordRaw } from 'vue-router';

const Layout = () => import('@/layout/index.vue');

const crmRouter: RouteRecordRaw = {
  path: '/crm',
  component: Layout,
  redirect: '/crm/customer',
  name: 'Crm',
  meta: {
    title: '客户管理',
    icon: 'peoples',
    // admin 与 editor 都可访问；后端接口另有细粒度权限点校验（双重防线）
    roles: ['admin', 'editor']
  },
  children: [
    {
      path: 'customer',
      component: () => import('@/views/crm/customer/list.vue'),
      name: 'CrmCustomerList',
      meta: { title: '客户列表' }
    },
    {
      path: 'customer/:id(\\d+)',
      component: () => import('@/views/crm/customer/detail.vue'),
      name: 'CrmCustomerDetail',
      meta: { hidden: true, title: '客户详情', activeMenu: '/crm/customer' }
    }
  ]
};

export default crmRouter;
