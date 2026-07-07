/**
 * 标签页 store：记录访问过的页面，支持多页签切换与 keep-alive 缓存。
 *
 * visitedViews: 显示为标签的路由（title/path/name/affix）
 * cachedViews:  keep-alive 缓存的组件名（route.name 必须等于组件 name 才生效）
 */
import { defineStore } from 'pinia';

export const useTagsViewStore = defineStore('tagsView', {
  state: () => ({
    visitedViews: [],
    cachedViews: []
  }),

  actions: {
    addView(route) {
      // 匿名路由、显式标记 noTag 的路由（如 /redirect 中转页）不进标签
      if (!route.name || route.meta?.noTag) return;
      if (!this.visitedViews.some(v => v.path === route.path)) {
        this.visitedViews.push({
          title: route.meta?.title || '未命名',
          path: route.path,
          name: route.name,
          affix: !!route.meta?.affix
        });
      }
      // meta.noCache 的页面不缓存（如需每次进入都刷新的表单页）
      if (!route.meta?.noCache && !this.cachedViews.includes(route.name)) {
        this.cachedViews.push(route.name);
      }
    },

    delView(view) {
      this.visitedViews = this.visitedViews.filter(v => v.path !== view.path);
      this.cachedViews = this.cachedViews.filter(name => name !== view.name);
    },

    /** 仅移出 keep-alive 缓存（"刷新当前页"用：重新进入时组件全新挂载） */
    delCached(view) {
      this.cachedViews = this.cachedViews.filter(name => name !== view.name);
    },

    delOtherViews(view) {
      this.visitedViews = this.visitedViews.filter(v => v.affix || v.path === view.path);
      this.cachedViews = this.cachedViews.filter(name => name === view.name);
    },

    delAllViews() {
      this.visitedViews = this.visitedViews.filter(v => v.affix);
      this.cachedViews = [];
    }
  }
});
