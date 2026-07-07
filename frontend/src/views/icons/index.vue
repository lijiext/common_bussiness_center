<template>
  <div class="page-container">
    <el-alert type="info" :closable="false" class="mb16">
      <template #title>
        两套图标的使用方式（点击任意图标复制代码）：
        ① Element Plus 图标已全局注册，菜单配置写名字（icon: 'Setting'），模板里 &lt;el-icon&gt;&lt;Setting /&gt;&lt;/el-icon&gt;；
        ② 业务专属图标把 svg 文件放进 src/assets/icons/，用 &lt;SvgIcon name="excel" /&gt;
      </template>
    </el-alert>

    <el-card shadow="never" class="mb16">
      <template #header>
        <div class="card-header">
          <span>自定义 SVG 图标（src/assets/icons/，{{ customIcons.length }} 个）</span>
          <el-input
            v-model="keyword"
            placeholder="搜索图标名"
            clearable
            style="width: 220px"
            :prefix-icon="Search"
          />
        </div>
      </template>
      <div class="icon-grid">
        <div
          v-for="name in filteredCustom"
          :key="name"
          class="icon-cell"
          @click="copy(`<SvgIcon name=&quot;${name}&quot; />`)"
        >
          <SvgIcon :name="name" size="24px" />
          <span class="icon-name">{{ name }}</span>
        </div>
      </div>
    </el-card>

    <el-card shadow="never">
      <template #header>Element Plus 图标（{{ filteredElement.length }} / {{ elementIconNames.length }} 个）</template>
      <div class="icon-grid">
        <div
          v-for="name in filteredElement"
          :key="name"
          class="icon-cell"
          @click="copy(`<el-icon><${name} /></el-icon>`)"
        >
          <el-icon :size="24"><component :is="name" /></el-icon>
          <span class="icon-name">{{ name }}</span>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
/**
 * 图标库总览页 —— 开发时在这里找图标名，点击即复制可用代码。
 * Element 图标来自 @element-plus/icons-vue（main.js 已全局注册）；
 * 自定义图标扫描 assets/icons 目录（与 SvgIcon 组件同一数据源）。
 */
import { computed, ref } from 'vue';
import { ElMessage } from 'element-plus';
import * as ElementPlusIcons from '@element-plus/icons-vue';
import { Search } from '@element-plus/icons-vue';

defineOptions({ name: 'Icons' });

const keyword = ref('');
const elementIconNames = Object.keys(ElementPlusIcons);
const customIcons = Object.keys(import.meta.glob('@/assets/icons/*.svg')).map(
  path => path.split('/').pop().replace('.svg', '')
);

const match = name => name.toLowerCase().includes(keyword.value.trim().toLowerCase());
const filteredElement = computed(() => elementIconNames.filter(match));
const filteredCustom = computed(() => customIcons.filter(match));

async function copy(code) {
  await navigator.clipboard.writeText(code);
  ElMessage.success(`已复制：${code}`);
}
</script>

<style lang="scss" scoped>
.mb16 {
  margin-bottom: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.icon-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(110px, 1fr));
  gap: 4px;
}

.icon-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 14px 4px;
  border-radius: 4px;
  cursor: pointer;
  color: var(--el-text-color-regular);

  &:hover {
    background: var(--el-color-primary-light-9);
    color: var(--el-color-primary);
  }

  .icon-name {
    font-size: 12px;
    width: 100%;
    text-align: center;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}
</style>
