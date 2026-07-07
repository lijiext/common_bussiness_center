<template>
  <div class="app-layout">
    <!-- 左侧：菜单栏（宽度随折叠状态过渡） -->
    <Sidebar class="sidebar" :class="{ collapsed: appStore.sidebarCollapsed }" />

    <!-- 右侧：顶栏 + 标签页 + 内容区 -->
    <div class="main">
      <Navbar />
      <TagsView />
      <AppMain />
    </div>
  </div>
</template>

<script setup>
/**
 * 布局骨架：只负责"拼装"，各区域逻辑在自己的组件里。
 * 组件间不互相传 props —— 共享状态（如折叠）全部走 pinia 的 app store，
 * 这是"兄弟组件通信用全局状态"模式的示例（见 docs/07 组件通信章节）。
 */
import { useAppStore } from '@/stores/app';
import Sidebar from './components/Sidebar/index.vue';
import Navbar from './components/Navbar.vue';
import TagsView from './components/TagsView.vue';
import AppMain from './components/AppMain.vue';

const appStore = useAppStore();
</script>

<style lang="scss" scoped>
.app-layout {
  display: flex;
  height: 100vh;
}

.sidebar {
  flex-shrink: 0;
  width: 210px;
  transition: width 0.25s;
  overflow: hidden;

  &.collapsed {
    width: 64px;
  }
}

.main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0; // 防止内容把 flex 撑破
  background: var(--el-bg-color-page);
}
</style>
