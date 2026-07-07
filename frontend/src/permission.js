/**
 * 全局导航守卫 —— 认证与动态路由的"总闸"。
 *
 * 每次路由跳转的判定流程：
 *
 *   有 token？
 *   ├─ 否 → 白名单页面放行；其他 → /login?redirect=原目标
 *   └─ 是 → 去登录页？→ 重定向首页
 *          └─ roles 已加载？
 *             ├─ 是 → 放行
 *             └─ 否（首次进入/刷新页面）→ getInfo 拉取 roles/perms
 *                → generateRoutes 过滤动态路由 → addRoute 挂载
 *                → next(to) 重新进入本次导航（此时新路由已生效）
 */
import NProgress from 'nprogress';
import 'nprogress/nprogress.css';
import { ElMessage } from 'element-plus';
import router from '@/router';
import { useUserStore } from '@/stores/user';
import { usePermissionStore } from '@/stores/permission';

NProgress.configure({ showSpinner: false });

const WHITE_LIST = ['/login', '/404'];

router.beforeEach(async (to, from, next) => {
  NProgress.start();
  document.title = to.meta?.title
    ? `${to.meta.title} · ${import.meta.env.VITE_APP_TITLE}`
    : import.meta.env.VITE_APP_TITLE;

  const userStore = useUserStore();

  if (!userStore.isLoggedIn) {
    if (WHITE_LIST.includes(to.path)) {
      next();
    } else {
      // 记住原目标，登录成功后跳回
      next(`/login?redirect=${encodeURIComponent(to.fullPath)}`);
      NProgress.done();
    }
    return;
  }

  if (to.path === '/login') {
    next({ path: '/' });
    NProgress.done();
    return;
  }

  // roles 非空说明动态路由已挂载，直接放行
  if (userStore.roles.length > 0) {
    next();
    return;
  }

  // 首次导航（或 F5 刷新后）：拉用户信息 + 挂动态路由
  try {
    const { roles } = await userStore.getInfo();
    const accessRoutes = usePermissionStore().generateRoutes(roles);
    accessRoutes.forEach(route => router.addRoute(route));
    // 必须按 path 重新导航，不能 next({...to})：此时 to 匹配的是兜底 404 路由，
    // 展开会携带其 name，vue-router 按 name 优先解析导致又落回 404。
    // 按 path 重新解析后，刚挂载的真实路由（评分更高）才能接管。
    next({ path: to.path, query: to.query, hash: to.hash, replace: true });
  } catch (error) {
    // getInfo 失败（token 失效且刷新也失败等）：清理状态回登录页
    userStore.resetState();
    ElMessage.error(error.message || '登录状态失效，请重新登录');
    next(`/login?redirect=${encodeURIComponent(to.fullPath)}`);
    NProgress.done();
  }
});

router.afterEach(() => {
  NProgress.done();
});
