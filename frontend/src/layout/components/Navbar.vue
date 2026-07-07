<template>
  <div class="navbar">
    <!-- 折叠按钮：改的是 app store 状态，Sidebar 响应式变宽窄（兄弟组件经 store 通信） -->
    <el-icon class="hamburger" @click="appStore.toggleSidebar()">
      <Expand v-if="appStore.sidebarCollapsed" />
      <Fold v-else />
    </el-icon>

    <Breadcrumb />

    <div class="spacer" />

    <!-- 全屏切换（原生 Fullscreen API，无需 screenfull 依赖） -->
    <el-tooltip :content="isFullscreen ? '退出全屏' : '全屏'" placement="bottom">
      <el-icon class="action-icon" @click="toggleFullscreen">
        <Aim v-if="isFullscreen" />
        <FullScreen v-else />
      </el-icon>
    </el-tooltip>

    <!-- 用户菜单 -->
    <el-dropdown trigger="click">
      <span class="user-info">
        <el-avatar :size="30" :src="userStore.avatar || undefined">
          {{ userStore.nickname.slice(0, 1) }}
        </el-avatar>
        <span class="nickname">{{ userStore.nickname }}</span>
        <el-icon><ArrowDown /></el-icon>
      </span>
      <template #dropdown>
        <el-dropdown-menu>
          <el-dropdown-item @click="router.push('/profile')">个人中心</el-dropdown-item>
          <el-dropdown-item divided @click="handleLogout">退出登录</el-dropdown-item>
        </el-dropdown-menu>
      </template>
    </el-dropdown>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessageBox } from 'element-plus';
import { useAppStore } from '@/stores/app';
import { useUserStore } from '@/stores/user';
import Breadcrumb from './Breadcrumb.vue';

const router = useRouter();
const appStore = useAppStore();
const userStore = useUserStore();

// ---- 全屏 ----
const isFullscreen = ref(false);

function toggleFullscreen() {
  if (document.fullscreenElement) {
    document.exitFullscreen();
  } else {
    document.documentElement.requestFullscreen();
  }
}

// 监听变化而不是在点击时翻转：Esc 退出全屏也能同步状态
const syncFullscreen = () => {
  isFullscreen.value = !!document.fullscreenElement;
};
onMounted(() => document.addEventListener('fullscreenchange', syncFullscreen));
onBeforeUnmount(() => document.removeEventListener('fullscreenchange', syncFullscreen));

async function handleLogout() {
  await ElMessageBox.confirm('确定退出登录吗？', '提示', { type: 'warning' });
  await userStore.logout();
  // 带上当前页，重新登录后回到原位置
  router.push(`/login?redirect=${encodeURIComponent(router.currentRoute.value.fullPath)}`);
}
</script>

<style lang="scss" scoped>
.navbar {
  height: 50px;
  display: flex;
  align-items: center;
  padding: 0 16px;
  background: var(--el-bg-color);
  border-bottom: 1px solid var(--el-border-color-light);

  .hamburger {
    font-size: 20px;
    cursor: pointer;
    margin-right: 16px;
  }

  .spacer {
    flex: 1;
  }

  .action-icon {
    font-size: 18px;
    cursor: pointer;
    margin-right: 16px;
    color: var(--el-text-color-regular);

    &:hover {
      color: var(--el-color-primary);
    }
  }

  .user-info {
    display: flex;
    align-items: center;
    gap: 8px;
    cursor: pointer;

    .nickname {
      font-size: 14px;
    }
  }
}
</style>
