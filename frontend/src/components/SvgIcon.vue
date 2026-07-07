<template>
  <span class="svg-icon" :style="{ width: size, height: size }" v-html="svgContent" />
</template>

<script setup>
/**
 * 自定义 SVG 图标组件 —— 补充 Element Plus 图标覆盖不到的业务图标。
 *
 * 用法：
 *   1. 把 xxx.svg 放进 src/assets/icons/（设计师给的原始文件即可）；
 *   2. <SvgIcon name="xxx" size="18px" />
 *
 * 原理：vite 的 import.meta.glob 在构建期扫描目录，以原始文本引入（?raw），
 *      无需 sprite 插件；fill 已替换为 currentColor，图标颜色跟随文字颜色。
 */
import { computed } from 'vue';

// eager: 构建期同步引入全部图标（图标体积小、数量有限，无需懒加载）
const icons = import.meta.glob('@/assets/icons/*.svg', { eager: true, query: '?raw', import: 'default' });

const props = defineProps({
  name: { type: String, required: true },
  size: { type: String, default: '1em' }
});

const svgContent = computed(() => {
  const entry = Object.entries(icons).find(([path]) => path.endsWith(`/${props.name}.svg`));
  if (!entry) {
    console.warn(`[SvgIcon] 找不到图标 assets/icons/${props.name}.svg`);
    return '';
  }
  // 颜色跟随文字、尺寸占满容器
  return entry[1]
    .replace(/fill="(?!none)[^"]*"/g, 'fill="currentColor"')
    .replace('<svg', '<svg width="100%" height="100%"');
});
</script>

<style scoped>
.svg-icon {
  display: inline-block;
  vertical-align: -0.15em;
  line-height: 0;
}
</style>
