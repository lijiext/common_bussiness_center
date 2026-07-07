/**
 * 权限路由 store —— 动态路由的核心。
 *
 * 工作流：登录后导航守卫拿到 roles → generateRoutes(roles) 过滤 asyncRoutes
 *        → router.addRoute() 逐个挂载 → 侧边栏用 store 里的 routes 渲染菜单。
 *
 * 过滤规则：路由 meta.roles 声明谁可见；不声明 = 所有登录用户可见；
 *          admin 拥有一切。递归处理 children，父节点无可见子节点时整棵剪掉。
 */
import { defineStore } from 'pinia';
import { constantRoutes, asyncRoutes } from '@/router';

function hasRoutePermission(roles, route) {
  if (!route.meta?.roles) return true;
  if (roles.includes('admin')) return true;
  return route.meta.roles.some(role => roles.includes(role));
}

export function filterAsyncRoutes(routes, roles) {
  const result = [];
  for (const route of routes) {
    const tmp = { ...route };
    if (hasRoutePermission(roles, tmp)) {
      if (tmp.children) {
        tmp.children = filterAsyncRoutes(tmp.children, roles);
        if (tmp.children.length === 0) continue; // 子节点全被过滤则父节点也不显示
      }
      result.push(tmp);
    }
  }
  return result;
}

export const usePermissionStore = defineStore('permission', {
  state: () => ({
    routes: [],        // 完整可见路由（constant + 过滤后的 async），供侧边栏渲染
    addedRoutes: []    // 本次动态添加的路由，登出时用于卸载
  }),

  actions: {
    generateRoutes(roles) {
      const accessible = filterAsyncRoutes(asyncRoutes, roles);
      this.addedRoutes = accessible;
      this.routes = [...constantRoutes, ...accessible];
      return accessible; // 返回给导航守卫去 router.addRoute()
    },

    resetRoutes() {
      this.$reset();
    }
  }
});
