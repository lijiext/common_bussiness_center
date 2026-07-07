/**
 * v-permission 指令：按"权限点"控制按钮级显隐（第三重防线的前端部分）。
 *
 * 用法：
 *   <el-button v-permission="'crm:customer:create'">新建客户</el-button>
 *   <el-button v-permission="['system:user:update', 'system:user:delete']">…</el-button>  // 任一满足即显示
 *
 * 注意：这只是体验优化，真正的强制拦截在后端 require_perms（前端代码可被绕过）。
 */
import { useUserStore } from '@/stores/user';

function check(el, binding) {
  const required = Array.isArray(binding.value) ? binding.value : [binding.value];
  const userStore = useUserStore();
  const allowed = required.some(perm => userStore.hasPerm(perm));
  if (!allowed) {
    // 直接从 DOM 移除（比 display:none 更彻底，避免被调试工具改回来——当然后端才是底线）
    el.parentNode?.removeChild(el);
  }
}

export default {
  mounted: check,
  updated: check
};
