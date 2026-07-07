<template>
  <el-pagination
    class="pagination"
    :current-page="page"
    :page-size="pageSize"
    :total="total"
    :page-sizes="[10, 20, 50, 100]"
    layout="total, sizes, prev, pager, next"
    @update:current-page="$emit('update:page', $event)"
    @update:page-size="onSizeChange"
    @current-change="$emit('change')"
  />
</template>

<script setup>
/**
 * 分页组件 —— 父子通信三板斧的完整示例：
 *   1. props 下行：父组件把 page/pageSize/total 传下来（子组件只读）；
 *   2. emit 上行：子组件通过 update:page / update:pageSize 请求父组件改值；
 *   3. v-model 语法糖：父组件写 v-model:page="query.page" 即自动接收 update:page。
 *
 * 用法：
 *   <Pagination v-model:page="query.page" v-model:page-size="query.page_size"
 *               :total="total" @change="fetchList" />
 */
defineProps({
  page: { type: Number, required: true },
  pageSize: { type: Number, required: true },
  total: { type: Number, required: true }
});

const emit = defineEmits(['update:page', 'update:pageSize', 'change']);

function onSizeChange(size) {
  emit('update:pageSize', size);
  emit('update:page', 1); // 改每页条数时重置到第一页
  emit('change');
}
</script>
