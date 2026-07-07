/** 系统管理模块路由：仅 admin 可见。 */
import Layout from '@/layout/index.vue';

export default {
  path: '/system',
  component: Layout,
  redirect: '/system/user',
  name: 'System',
  meta: { title: '系统管理', icon: 'Setting', roles: ['admin'] },
  children: [
    {
      path: 'user',
      name: 'SystemUser',
      component: () => import('@/views/system/user/index.vue'),
      meta: { title: '用户管理', icon: 'User' }
    },
    {
      path: 'role',
      name: 'SystemRole',
      component: () => import('@/views/system/role/index.vue'),
      meta: { title: '角色管理', icon: 'Avatar' }
    },
    {
      path: 'audit',
      name: 'SystemAudit',
      component: () => import('@/views/system/audit/index.vue'),
      meta: { title: '审计日志', icon: 'Document' }
    }
  ]
};
