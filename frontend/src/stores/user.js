/**
 * 用户 store —— Pinia 状态管理的标准示例。
 *
 * Pinia 三要素（对应 Vuex 的老概念）：
 *   state   = 数据（替代 Vuex state）
 *   getters = 派生数据（替代 Vuex getters，等价于 computed）
 *   actions = 修改状态的方法（合并了 Vuex 的 mutations + actions，可以是 async）
 *
 * 使用规范：
 *   - 组件里读状态：const userStore = useUserStore(); userStore.nickname
 *     解构必须用 storeToRefs 保持响应性：const { roles } = storeToRefs(userStore)
 *   - 改状态：只通过 action（userStore.login(...)），不要在组件里直接赋值，
 *     这样"谁在什么时候改了状态"永远可追溯；
 *   - 跨 store 调用：在 action 里直接 useXxxStore()（如 logout 里重置 permission store）。
 */
import { defineStore } from 'pinia';
import { login as apiLogin, getInfo as apiGetInfo, logout as apiLogout } from '@/api/auth';
import { getToken, setToken, setRefreshToken, getRefreshToken, clearTokens } from '@/utils/auth';
import { resetRouter } from '@/router';
import { usePermissionStore } from './permission';
import { useTagsViewStore } from './tagsView';

export const useUserStore = defineStore('user', {
  state: () => ({
    // token 放 Cookie（持久化）+ state（响应式）双份：
    // Cookie 负责"刷新页面不丢"，state 负责"组件响应变化"
    token: getToken() || '',
    userId: null,
    nickname: '',
    avatar: '',
    roles: [],   // 角色编码，如 ['admin']，驱动动态路由
    perms: []    // 权限点，如 ['crm:customer:create']，驱动按钮显隐
  }),

  getters: {
    isLoggedIn: state => !!state.token,
    // getter 可接收参数：返回一个函数（用于 v-permission 指令）
    hasPerm: state => perm => state.roles.includes('admin') || state.perms.includes(perm)
  },

  actions: {
    /** 登录：只拿令牌，用户信息由导航守卫触发 getInfo 获取（职责分离） */
    async login({ username, password }) {
      const res = await apiLogin({ username: username.trim(), password });
      const { token, refresh_token: refreshToken } = res.data;
      this.token = token;
      setToken(token);
      setRefreshToken(refreshToken);
    },

    /** 拉取当前用户信息（roles/perms），导航守卫在第一次进入时调用 */
    async getInfo() {
      const res = await apiGetInfo();
      const { id, name, avatar, roles, perms } = res.data;
      if (!roles || roles.length === 0) {
        // 后端保证有角色；这里防御空数据导致动态路由生成为空
        throw new Error('该账号未分配角色，请联系管理员');
      }
      this.userId = id;
      this.nickname = name;
      this.avatar = avatar;
      this.roles = roles;
      this.perms = perms;
      return res.data;
    },

    /** 登出：通知后端拉黑令牌 → 清空本地所有状态 */
    async logout() {
      try {
        await apiLogout(getRefreshToken());
      } finally {
        // 即使后端调用失败，本地也必须完成登出
        const permissionStore = usePermissionStore();
        resetRouter(permissionStore.addedRoutes); // 从 router 实例卸载动态路由（防止切换账号后残留）
        permissionStore.resetRoutes();
        useTagsViewStore().delAllViews();
        this.resetState();
      }
    },

    /** 仅清理本地状态（401 兜底、token 失效时用） */
    resetState() {
      clearTokens();
      this.$reset(); // Pinia 内置：恢复到 state() 初始值
      this.token = '';
    }
  }
});
