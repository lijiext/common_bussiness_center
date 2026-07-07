<template>
  <div />
</template>

<script setup>
/**
 * 刷新中转页 —— "刷新当前页"的经典实现（vue-element-admin 同款模式）。
 *
 * 原理：跳到 /redirect/xxx 再立即 replace 回 /xxx，
 * 路由组件经历 卸载 → 重新挂载，等效于刷新该页但不整页 reload。
 * 配合 TagsView：刷新前先把组件名移出 keep-alive 缓存，保证拿到全新实例。
 */
import { onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';

const route = useRoute();
const router = useRouter();

onMounted(() => {
  const path = '/' + (route.params.path || '');
  router.replace({ path, query: route.query });
});
</script>
