/**
 * 应用级 UI 状态：侧边栏折叠等。
 * 示例：跨组件通信的第 3 种方式（见 docs/07）——
 * Navbar 的折叠按钮改这里的状态，Sidebar 读这里的状态，两个组件互不相识。
 */
import { defineStore } from 'pinia';

const SIDEBAR_KEY = 'sidebar-collapsed';

export const useAppStore = defineStore('app', {
  state: () => ({
    // 从 localStorage 恢复用户偏好
    sidebarCollapsed: localStorage.getItem(SIDEBAR_KEY) === '1'
  }),

  actions: {
    toggleSidebar() {
      this.sidebarCollapsed = !this.sidebarCollapsed;
      localStorage.setItem(SIDEBAR_KEY, this.sidebarCollapsed ? '1' : '0');
    }
  }
});
