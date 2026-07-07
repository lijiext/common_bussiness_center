/** CRM 模块路由。业务模块一个文件，在 router/index.js 聚合。 */
import Layout from '@/layout/index.vue';

export default {
  path: '/crm',
  component: Layout,
  redirect: '/crm/customer',
  name: 'Crm',
  meta: { title: '客户管理', icon: 'Suitcase', roles: ['admin', 'editor'] },
  children: [
    {
      path: 'customer',
      name: 'CrmCustomerList',
      component: () => import('@/views/crm/customer/list.vue'),
      meta: { title: '客户列表' }
    },
    {
      path: 'customer/:id(\\d+)',
      name: 'CrmCustomerDetail',
      component: () => import('@/views/crm/customer/detail.vue'),
      // hidden：详情页不进侧边栏；activeMenu：进入详情时仍高亮"客户列表"菜单
      meta: { title: '客户详情', hidden: true, activeMenu: '/crm/customer' }
    }
  ]
};
