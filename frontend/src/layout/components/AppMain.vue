<template>
  <section class="app-main">
    <!--
      keep-alive 缓存标签页对应的组件实例（include 匹配组件 name）。
      约定：路由 name === 页面组件 defineOptions 的 name，缓存才会命中。
    -->
    <router-view v-slot="{ Component }">
      <keep-alive :include="tagsViewStore.cachedViews">
        <component :is="Component" />
      </keep-alive>
    </router-view>
  </section>
</template>

<script setup>
import { useTagsViewStore } from '@/stores/tagsView';

const tagsViewStore = useTagsViewStore();
</script>

<style lang="scss" scoped>
.app-main {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}
</style>
