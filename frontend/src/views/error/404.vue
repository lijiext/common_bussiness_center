<template>
  <div class="error-page">
    <el-result icon="warning" title="404" sub-title="页面不存在，或者你没有访问它的权限">
      <template #extra>
        <el-button type="primary" @click="$router.push('/')">回首页</el-button>
      </template>
    </el-result>
  </div>
</template>

<script setup>
defineOptions({ name: 'NotFound' });
</script>

<style scoped>
.error-page {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
