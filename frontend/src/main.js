/**
 * 应用入口：按 "创建应用 → 安装插件 → 全局注册 → 挂载" 的顺序组装。
 *
 * 插件安装顺序有讲究：
 *   1. pinia 最先（router 守卫里要用 store）；
 *   2. router 其次；
 *   3. 导航守卫（permission.js）在 router 安装后导入即可生效。
 */
import { createApp } from 'vue';
import { createPinia } from 'pinia';
import ElementPlus from 'element-plus';
import zhCn from 'element-plus/es/locale/lang/zh-cn';
import 'element-plus/dist/index.css';
import * as ElementPlusIcons from '@element-plus/icons-vue';

import App from './App.vue';
import router from './router';
import permissionDirective from './directives/permission';
import SvgIcon from './components/SvgIcon.vue';
import './permission'; // 路由导航守卫（登录校验 + 动态路由）
import './styles/index.scss';

const app = createApp(App);

app.use(createPinia());
app.use(router);
// Element Plus 全量引入：模板追求零配置坑，包体积由 vite 分包缓解；
// 极致体积可换按需引入（unplugin-vue-components），见 docs/07
app.use(ElementPlus, { locale: zhCn });

// 图标注册为全局组件，模板/菜单配置中可直接用名字引用（如 icon: 'User'）
for (const [name, component] of Object.entries(ElementPlusIcons)) {
  app.component(name, component);
}

// 自定义业务图标（src/assets/icons/*.svg），Element 图标覆盖不到时用
app.component('SvgIcon', SvgIcon);

// 自定义指令：v-permission="'crm:customer:create'" 按权限点控制按钮显隐
app.directive('permission', permissionDirective);

app.mount('#app');
