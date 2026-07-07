<template>
  <!-- 情况一：hidden 路由不渲染（登录页、详情页等） -->
  <template v-if="!item.meta?.hidden">
    <!-- 情况二：叶子节点 / 唯一可见子节点 → 渲染为菜单项（不套子菜单壳） -->
    <el-menu-item v-if="leafNode" :index="leafNode.fullPath">
      <el-icon v-if="leafNode.meta?.icon"><component :is="leafNode.meta.icon" /></el-icon>
      <template #title>{{ leafNode.meta?.title }}</template>
    </el-menu-item>

    <!-- 情况三：多个子节点 → 渲染为可展开子菜单，children 递归交给自己 -->
    <el-sub-menu v-else :index="basePath">
      <template #title>
        <el-icon v-if="item.meta?.icon"><component :is="item.meta.icon" /></el-icon>
        <span>{{ item.meta?.title }}</span>
      </template>
      <SidebarItem
        v-for="child in visibleChildren"
        :key="child.path"
        :item="child"
        :base-path="joinPath(basePath, child.path)"
      />
    </el-sub-menu>
  </template>
</template>

<script setup>
/**
 * 递归菜单组件 —— "组件自己调用自己"渲染任意深度的路由树。
 *
 * 路径约定（易错点！）：basePath 恒等于"item 自身的完整路径"。
 *   - 渲染自身（叶子）  → index = basePath
 *   - 渲染唯一子节点    → index = joinPath(basePath, child.path)
 *   - 递归传给子组件    → base-path = joinPath(basePath, child.path)
 * 若在递归时二次拼接自身 path，会产生 /system/user/user 这类错误路径。
 */
import { computed } from 'vue';

const props = defineProps({
  item: { type: Object, required: true },
  basePath: { type: String, required: true }
});

/** '/system' + 'user' → '/system/user'；子路径若以 / 开头则视为绝对路径 */
function joinPath(base, path) {
  if (!path) return base;
  if (path.startsWith('/')) return path;
  return `${base}/${path}`.replace(/\/+/g, '/');
}

const visibleChildren = computed(() =>
  (props.item.children || []).filter(child => !child.meta?.hidden)
);

/**
 * 需要"拍平"渲染为单个菜单项的节点：
 *   a) item 自身就是叶子（没有可见子节点）→ 渲染自己，路径就是 basePath；
 *   b) 只有一个可见子节点、且该子节点没有孙节点 → 直接渲染子节点，少套一层壳。
 * 返回 { fullPath, meta }，模板据此渲染；返回 null 则走子菜单分支。
 */
const leafNode = computed(() => {
  if (visibleChildren.value.length === 0) {
    return { fullPath: props.basePath, meta: props.item.meta };
  }
  if (visibleChildren.value.length === 1) {
    const child = visibleChildren.value[0];
    if (!child.children?.length) {
      return {
        fullPath: joinPath(props.basePath, child.path),
        // 子节点没配图标时回退父节点图标（拍平渲染不应丢失图标）
        meta: { ...child.meta, icon: child.meta?.icon || props.item.meta?.icon }
      };
    }
  }
  return null;
});
</script>
