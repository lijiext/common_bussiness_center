<template>
  <el-breadcrumb separator="/">
    <el-breadcrumb-item v-for="item in crumbs" :key="item.path">
      {{ item.meta.title }}
    </el-breadcrumb-item>
  </el-breadcrumb>
</template>

<script setup>
/**
 * 面包屑 = 当前路由的 matched 链（父路由 → 子路由）。
 * route.matched 由 vue-router 提供，含所有嵌套层级，取有 title 的即可。
 */
import { computed } from 'vue';
import { useRoute } from 'vue-router';

const route = useRoute();

const crumbs = computed(() =>
  route.matched.filter(item => item.meta?.title && item.meta?.breadcrumb !== false)
);
</script>
