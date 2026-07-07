# 企业级中后台前端模板

Vue 3（JavaScript）+ Vite + Pinia + Vue Router + Element Plus，**从零搭建**、每个文件带教学级注释。
完整搭建教程与设计取舍见 [docs/07-前端从零搭建教程](../docs/07-前端从零搭建教程.md)。

## 快速开始

```bash
npm install
npm run dev        # http://localhost:5173，需要后端在 8000 端口（见 ../backend）
npm run lint       # ESLint（flat config，essential 级别），应零输出
npm run build      # 生产构建 → dist/
```

登录账号：`admin / admin123456`（全部功能）、`editor / editor123456`（仅客户管理 + 数据权限演示）。

## 功能清单

- **认证**：JWT 双令牌，401 无感刷新（并发只刷一次），登录后跳回原目标页
- **权限**：角色过滤动态路由（菜单即路由）、`v-permission` 按钮级指令、登出卸载动态路由
- **布局**：递归侧边栏（自动拍平单子菜单）、面包屑、标签页（右键：刷新/关闭/关闭其他/关闭全部）、keep-alive 页签缓存、全屏切换
- **图标**：Element Plus 全局注册 + 自定义 SvgIcon（`assets/icons/*.svg` 零配置收录）；`/icons` 页可浏览并点击复制
- **工具**：防抖节流、Excel 导入导出（含模板下载）、远程搜索、UTC 时间格式化
- **页面样板**：列表页（筛选/分页/联查字段）、详情页（描述+子表+时间线）、表单对话框（新建/编辑复用）

## 目录结构

```
src/
├── api/            # 接口层：一个后端模块一个文件，页面禁止直接 import axios
├── assets/icons/   # 自定义 svg 图标（放入即用）
├── components/     # 跨页面组件：Pagination、SvgIcon
├── directives/     # v-permission
├── layout/         # 布局骨架与 Sidebar/Navbar/TagsView/AppMain
├── router/         # constantRoutes + asyncRoutes，modules/ 按业务拆分
├── stores/         # pinia：user / permission / app / tagsView
├── styles/         # 全局样式（只放 reset 与通用类）
├── utils/          # request（axios 封装）/ auth / format / debounce / excel
├── views/          # 页面（模块内私有组件放各自 components/）
├── permission.js   # 全局导航守卫
└── main.js         # 组装入口（安装顺序见文件注释）
```

## 新增一个业务模块的固定动作

1. `api/<module>.js` 写接口函数；
2. `views/<module>/` 复制客户列表/详情页样板改字段；
3. `router/modules/<module>.js` 建路由（meta.roles 控制可见角色），在 `router/index.js` 聚合；
4. 权限点由后端种子数据下发，按钮用 `v-permission="'module:res:action'"` 控制。
