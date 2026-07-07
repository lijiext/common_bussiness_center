<template>
  <div class="sidebar-container">
    <!-- Logo 区 -->
    <div class="logo">
      <span v-if="!appStore.sidebarCollapsed">{{ title }}</span>
      <span v-else>{{ title.slice(0, 1) }}</span>
    </div>

    <!-- 菜单：数据源是 permission store 过滤后的路由表（菜单 = 路由的另一种渲染） -->
    <el-scrollbar>
      <el-menu
        :default-active="activeMenu"
        :collapse="appStore.sidebarCollapsed"
        :collapse-transition="false"
        background-color="#263445"
        text-color="#bfcbd9"
        active-text-color="#409eff"
        router
      >
        <SidebarItem
          v-for="route in permissionStore.routes"
          :key="route.path"
          :item="route"
          :base-path="route.path"
        />
      </el-menu>
    </el-scrollbar>
  </div>
</template>

<script setup>
import { computed } from 'vue';
import { useRoute } from 'vue-router';
import { useAppStore } from '@/stores/app';
import { usePermissionStore } from '@/stores/permission';
import SidebarItem from './SidebarItem.vue';

const title = import.meta.env.VITE_APP_TITLE;
const appStore = useAppStore();
const permissionStore = usePermissionStore();
const route = useRoute();

// 详情页通过 meta.activeMenu 指定要高亮的列表菜单
const activeMenu = computed(() => route.meta?.activeMenu || route.path);
</script>

<style lang="scss" scoped>
.sidebar-container {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #263445;

  .logo {
    height: 50px;
    line-height: 50px;
    text-align: center;
    color: #fff;
    font-weight: 600;
    font-size: 15px;
    white-space: nowrap;
    flex-shrink: 0;
    background: #1f2d3d;
  }

  .el-menu {
    border-right: none;
  }
}
</style>
