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
        >
          {{ tag.title }}
          <el-icon v-if="!tag.affix" class="close" @click.prevent.stop="closeTag(tag)">
            <Close />
          </el-icon>
        </router-link>
      </div>
    </el-scrollbar>
  </div>
</template>

<script setup>
/**
 * 标签页：watch 路由变化 → 写入 tagsView store；
 * AppMain 消费 store 的 cachedViews 做 keep-alive。
 * （"watch 路由 + store 记录"是历史访问类需求的通用模式）
 */
import { onMounted, watch } from 'vue';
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

function closeTag(tag) {
  tagsViewStore.delView(tag);
  // 关闭的是当前页 → 跳到最后一个剩余标签（或首页）
  if (tag.path === route.path) {
    const last = tagsViewStore.visitedViews.at(-1);
    router.push(last ? last.path : '/');
  }
}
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
}
</style>
