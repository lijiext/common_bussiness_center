/**
 * 路由表分两类：
 *   constantRoutes —— 无需权限（登录页、错误页、所有人可见的页面），createRouter 时静态注册；
 *   asyncRoutes    —— 按角色动态挂载（登录后由 permission store 过滤 + router.addRoute()）。
 *
 * meta 字段约定（侧边栏/面包屑/标签页都消费这些字段）：
 *   title:    菜单与标签页显示名（必填）
 *   icon:     Element Plus 图标组件名（一级菜单建议填）
 *   roles:    可见角色数组，缺省 = 登录即可见
 *   hidden:   true 则不出现在侧边栏（如详情页）
 *   affix:    true 则标签页固定不可关闭（如首页）
 *   noCache:  true 则不做 keep-alive 缓存
 *   activeMenu: 高亮指定菜单路径（详情页高亮列表菜单）
 */
import { createRouter, createWebHistory } from 'vue-router';
import Layout from '@/layout/index.vue';
import crmRoutes from './modules/crm';
import systemRoutes from './modules/system';

export const constantRoutes = [
  {
    // 刷新中转：/redirect/crm/customer → 立即 replace 回 /crm/customer（组件重新挂载）
    path: '/redirect',
    component: Layout,
    meta: { hidden: true },
    children: [
      {
        path: ':path(.*)',
        name: 'Redirect',
        component: () => import('@/views/redirect/index.vue'),
        // noTag：中转页一闪而过，绝不能进标签栏/keep-alive（见 stores/tagsView.js）
        meta: { hidden: true, noTag: true }
      }
    ]
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/login/index.vue'),
    meta: { hidden: true, title: '登录' }
  },
  {
    path: '/404',
    name: 'NotFound',
    component: () => import('@/views/error/404.vue'),
    meta: { hidden: true, title: '404' }
  },
  {
    // 兜底放 constantRoutes 且直接渲染组件（不能用 redirect！）：
    // 1. 消除动态路由挂载前首次解析的 "No match found" 警告；
    // 2. redirect 会在守卫执行前改写目标丢失原路径，导致 F5 刷新深层路由
    //    在 getInfo 后无法回到原页面。真实路由挂载后因路径评分更高会优先匹配。
    path: '/:pathMatch(.*)*',
    name: 'NotFoundFallback',
    component: () => import('@/views/error/404.vue'),
    meta: { hidden: true, title: '404' }
  },
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/index.vue'),
        meta: { title: '首页', icon: 'HomeFilled', affix: true }
      }
    ]
  },
  {
    path: '/profile',
    component: Layout,
    meta: { hidden: true },
    children: [
      {
        path: '',
        name: 'Profile',
        component: () => import('@/views/profile/index.vue'),
        meta: { title: '个人中心' }
      }
    ]
  }
];

export const asyncRoutes = [
  // 业务模块与系统模块分文件维护（src/router/modules/），此处聚合
  crmRoutes,
  systemRoutes,
  {
    path: '/icons',
    component: Layout,
    children: [
      {
        path: '',
        name: 'Icons',
        component: () => import('@/views/icons/index.vue'),
        meta: { title: '图标库', icon: 'Picture' }
      }
    ]
  }
];

const router = createRouter({
  // HTML5 history 模式（URL 无 #），需要服务器把所有路径回退到 index.html（Nginx try_files）
  history: createWebHistory(),
  routes: constantRoutes,
  scrollBehavior: () => ({ top: 0 })
});

/** 登出时移除动态路由，避免切换账号后残留上一个账号的路由 */
export function resetRouter(addedRoutes) {
  addedRoutes.forEach(route => {
    if (route.name && router.hasRoute(route.name)) {
      router.removeRoute(route.name);
    }
  });
}

export default router;
