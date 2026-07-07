<template>
  <div class="tags-view">
    <el-scrollbar>
      <div class="tags-wrap">
        <router-link
          v-for="tag in tagsViewStore.visitedViews"
          :key="tag.path"
          :to="tag.path"
          class="tag"
          :class="{ active: tag.path === route.path }"
          @contextmenu.prevent="openMenu(tag, $event)"
        >
          {{ tag.title }}
          <el-icon v-if="!tag.affix" class="close" @click.prevent.stop="closeTag(tag)">
            <Close />
          </el-icon>
        </router-link>
      </div>
    </el-scrollbar>

    <!-- 右键菜单：固定定位到鼠标处；点击任意处关闭 -->
    <ul v-show="menu.visible" class="context-menu" :style="{ left: menu.left + 'px', top: menu.top + 'px' }">
      <li @click="refreshTag(menu.tag)"><el-icon><Refresh /></el-icon>刷新</li>
      <li v-if="!menu.tag?.affix" @click="closeTag(menu.tag)"><el-icon><Close /></el-icon>关闭</li>
      <li @click="closeOthers(menu.tag)"><el-icon><CircleClose /></el-icon>关闭其他</li>
      <li @click="closeAll()"><el-icon><FolderDelete /></el-icon>关闭全部</li>
    </ul>
  </div>
</template>

<script setup>
/**
 * 标签页：watch 路由变化 → 写入 tagsView store；
 * AppMain 消费 store 的 cachedViews 做 keep-alive。
 * 右键菜单提供 刷新/关闭/关闭其他/关闭全部（消费 store 的对应 action）。
 */
import { onBeforeUnmount, onMounted, reactive, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useTagsViewStore } from '@/stores/tagsView';
import { usePermissionStore } from '@/stores/permission';

const route = useRoute();
const router = useRouter();
const tagsViewStore = useTagsViewStore();

watch(
  () => route.path,
  () => {
    if (route.name) tagsViewStore.addView(route);
  },
  { immediate: true }
);

/** 预置 affix 标签（如"首页"）：即使用户从未访问过也常驻标签栏 */
onMounted(() => {
  const collect = (routes, basePath = '') => {
    for (const r of routes) {
      const fullPath = r.path.startsWith('/') ? r.path : `${basePath}/${r.path}`.replace(/\/+/g, '/');
      if (r.meta?.affix && r.name) {
        tagsViewStore.addView({ name: r.name, path: fullPath, meta: r.meta });
      }
      if (r.children) collect(r.children, fullPath);
    }
  };
  collect(usePermissionStore().routes);
});

function goLastTag() {
  const last = tagsViewStore.visitedViews.at(-1);
  router.push(last ? last.path : '/');
}

function closeTag(tag) {
  tagsViewStore.delView(tag);
  if (tag.path === route.path) goLastTag();
}

/** 刷新：移出缓存 → 经 /redirect 中转重新挂载组件（见 views/redirect） */
function refreshTag(tag) {
  tagsViewStore.delCached(tag);
  router.replace(`/redirect${tag.path}`);
}

function closeOthers(tag) {
  tagsViewStore.delOtherViews(tag);
  if (tag.path !== route.path) router.push(tag.path);
}

function closeAll() {
  tagsViewStore.delAllViews();
  goLastTag();
}

// ---- 右键菜单开合 ----
const menu = reactive({ visible: false, left: 0, top: 0, tag: null });

function openMenu(tag, event) {
  menu.tag = tag;
  // 菜单宽约 110px，贴近右边缘时向左弹出
  menu.left = Math.min(event.clientX, window.innerWidth - 120);
  menu.top = event.clientY;
  menu.visible = true;
}

const closeMenu = () => {
  menu.visible = false;
};
onMounted(() => document.addEventListener('click', closeMenu));
onBeforeUnmount(() => document.removeEventListener('click', closeMenu));
</script>

<style lang="scss" scoped>
.tags-view {
  height: 34px;
  background: var(--el-bg-color);
  border-bottom: 1px solid var(--el-border-color-light);

  .tags-wrap {
    display: flex;
    align-items: center;
    height: 34px;
    padding: 0 10px;
    gap: 6px;
  }

  .tag {
    display: inline-flex;
    align-items: center;
    gap: 2px;
    padding: 2px 8px;
    font-size: 12px;
    color: var(--el-text-color-regular);
    border: 1px solid var(--el-border-color-light);
    border-radius: 2px;
    text-decoration: none;
    white-space: nowrap;

    &.active {
      background: var(--el-color-primary);
      color: #fff;
      border-color: var(--el-color-primary);
    }

    .close {
      font-size: 12px;
      border-radius: 50%;

      &:hover {
        background: rgba(0, 0, 0, 0.2);
      }
    }
  }

  .context-menu {
    position: fixed;
    z-index: 3000;
    margin: 0;
    padding: 4px 0;
    list-style: none;
    background: var(--el-bg-color-overlay);
    border: 1px solid var(--el-border-color-light);
    border-radius: 4px;
    box-shadow: var(--el-box-shadow-light);
    font-size: 13px;

    li {
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 7px 16px;
      cursor: pointer;

      &:hover {
        background: var(--el-color-primary-light-9);
        color: var(--el-color-primary);
      }
    }
  }
}
</style>
