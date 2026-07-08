# HANDOFF · 项目交接文档

> 面向接管本项目的人类工程师或 AI 助手。读完本文 + 跑通验收清单，即具备继续开发的全部上下文。
> 如果要**从零重建**同类项目，按 [docs/01](docs/01-从零到一：搭建步骤分解.md)（后端+整体）和 [docs/07](docs/07-前端从零搭建教程.md)（前端）的分步拆解执行，本文的约定部分同样适用。

---

## 1. 项目是什么

企业级前后端分离**开发模板/脚手架**（不是最终业务系统）：

- **后端** `backend/`：FastAPI + SQLAlchemy 2.0（同步）+ Pydantic v2，经典三层架构
- **前端** `frontend/`：Vue 3（**纯 JavaScript，禁止引入 TS**）+ Vite + Pinia + Vue Router + Element Plus，从零搭建
- **示例业务**：CRM 客户管理（多表联查/状态机/数据权限），作为"如何在此模板上开发业务模块"的活教材
- **参考** `reference/`：vue3-element-admin 原始项目，只作借鉴，**不要在里面写代码**

用户（项目所有者）的核心诉求记录在根目录 `CLAUDE.md`：完整工程化、开箱即用、每一步可复现、经验可沉淀。

## 2. 五分钟跑起来

```bash
# 后端（无需装数据库，默认 SQLite + 进程内缓存）
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.seed                 # 建表 + 种子数据，幂等可重跑
uvicorn app.main:app --reload          # :8000，接口文档 /docs

# 前端
cd frontend
npm install
npm run dev                            # :5173，vite 已代理 /api → :8000

# 账号：admin/admin123456（全权限） editor/editor123456（仅CRM+数据权限演示）
# 生产形态：docker compose up -d（PG + Redis + 后端）
```

## 3. 当前完成状态

系统模块：JWT 双令牌认证（旋转刷新+失败锁定）、RBAC 三重防线（路由/接口/数据行级）、用户管理、角色管理（分页+权限大类全选）、审计日志（自动记录+时间/操作人/操作筛选+CSV导出+操作人完整性）、文件上传下载、个人中心（分组权限点/改密/上传示例）。

前端基座：动态权限路由、递归侧边栏、标签页（右键刷新/关闭、affix、keep-alive）、面包屑、全屏、图标库页（/icons，点击复制）、Excel 导入导出、防抖/远程搜索、v-permission 指令。

CRM 示例：客户列表（联查聚合字段/筛选/导入导出）、详情（联系人/跟进时间线/状态流转/编辑资料）、按负责人统计。

**验收基线**：`frontend/e2e/` 下 7 套浏览器 E2E（54+ 用例）+ `backend/tests/` pytest 10 用例，交接时全绿。

## 4. 架构与目录（详见 docs/02）

```
backend/app/
├── api/v1/          # Controller：路由声明+权限依赖，不写业务
├── services/        # Service：业务规则 + 事务边界（commit 只在这层）
├── repositories/    # DAO：拼 SQL、flush，不 commit 不抛业务异常
├── models/          # SQLAlchemy ORM（公共字段用 base.py 的 Mixin）
├── schemas/         # Pydantic 入参出参（Create/Update/Query/Out/Detail 后缀）
└── core/            # 配置/DB/安全/分页/审计/缓存/统一响应，横切能力全在这

frontend/src/
├── api/             # 一个后端模块一个文件；页面禁止直接 import axios
├── stores/          # pinia：user/permission/app/tagsView（注释即文档）
├── router/          # constantRoutes + asyncRoutes；modules/ 按业务拆分
├── layout/          # 布局壳 + Sidebar(递归)/Navbar/TagsView/AppMain
├── views/           # 页面；模块私有组件放各自 components/ 子目录
├── utils/           # request(axios封装)/auth/format/debounce/excel
├── permission.js    # 导航守卫（动态路由挂载的总闸）
└── directives/      # v-permission 按钮级权限
```

## 5. 代码风格与硬性约定

### 5.1 全局

- 注释是**教学级**的：解释"为什么这么做/踩过什么坑"，不复述代码在干什么；关键陷阱处必须留注释（现有代码里 `SidebarItem.vue`、`permission.js` 的头注释就是范例）
- 中文注释、中文提交信息；技术名词保留英文
- git 提交：一个提交只做一件事；消息格式为「模块：做了什么」+ 正文列要点 + 验证结果；**提交前先 `git status`**，用户手动改的文件要单独成提交
- 时间的唯一约定：**存 UTC（无时区），展示时前端转本地**（`utils/format.js::formatDateTime` 补 'Z'）

### 5.2 后端

- 分层铁律（Code Review 检查点）：API 层不碰 Session 写方法；Service 不出现 HTTP 概念，只抛 `BizError`；Repository 只 flush；跨模块走对方 Service；**永不把 ORM 对象直接返回给前端**
- 响应恒为 `{code, message, data}`，code=0 成功；错误码分段在 `core/exceptions.py` 的 IntEnum，禁止自造数字；401/403 保留 HTTP 语义（前端流程依赖）
- 命名：表名 `模块_蛇形`（sys_user/crm_customer）；权限点 `模块:资源:动作`；接口路径复数名词，动作用 HTTP 方法表达
- 每个接口必写 `summary`（audit 中间件复用它作操作描述）+ `response_model=ApiResponse[...]` 泛型标注
- 新增权限点 = 在 `scripts/seed.py::PERMISSIONS` 加一行 + 重跑 seed（幂等）
- 库表变更走 Alembic（`alembic revision --autogenerate` 后**人工审查**脚本）；`create_all` 仅限开发
- 条件聚合用 `CASE WHEN`（MySQL 不支持 FILTER）；列表联查用"聚合子查询压行再 LEFT JOIN"防行数膨胀（范本：`crm_repo.search_stmt`）

### 5.3 前端

- **纯 JavaScript**——这是用户的明确要求，任何人不得引入 TypeScript
- 状态管理：只有"两个以上不相关组件读写"的状态才进 store；改状态只通过 action；解构必须 `storeToRefs`；页面私有状态留在页面
- 组件通信选型（详见 docs/07 第三部分）：父子用 props/emit/defineModel，兄弟/跨层用 pinia，页面间用路由参数；**不用** provide/inject 和事件总线
- 列表页固定模式（新页面直接复制 `crm/customer/list.vue` 改字段）：`query(reactive)` → fetchList 前剔除空值 → 表格 + `<Pagination v-model:page ...>` → 搜索重置 page=1
- 表格列宽规范：短定长列固定 `width`，长文本列 `min-width` + `show-overflow-tooltip`，操作列 `fixed="right"`；**1366×768 下不得出现横向滚动条**（交付前截图验证）
- 业务枚举映射放模块 `constants.js` 并注明后端出处；状态色语义：info=中性 / warning=进行中 / success=完成 / danger=失败或重点
- keep-alive 约定：**路由 name === 组件 defineOptions 的 name**，否则页签缓存不生效
- 图标：Element 图标全局已注册（菜单写名字、按钮 import 后 `:icon=`）；业务图标丢 `assets/icons/*.svg` 用 `<SvgIcon>`；到 `/icons` 页找名字点击复制
- ESLint flat/essential，`npm run lint` 必须零输出；格式风格未强制（可自行加 Prettier）

## 6. 已知坑（血泪清单，改动相关代码前必读）

| # | 坑 | 约定/解法 |
|---|---|---|
| 1 | passlib 1.7 与 bcrypt≥4.1 不兼容 | requirements 固定 `bcrypt==4.0.1`，别乱升 |
| 2 | SQLite 自增只认 INTEGER | 主键用 `models/base.py::PkInteger`（with_variant） |
| 3 | MySQL 无聚合 FILTER 子句 | 条件聚合一律 CASE WHEN |
| 4 | 重建 dev.db 后旧连接写入报 readonly | 重建库必须重启 uvicorn |
| 5 | 守卫里 `next({...to})` 会带上兜底 404 路由的 name，按 name 解析又落回 404 | 必须按 `path/query/hash` 重导航（见 permission.js 注释） |
| 6 | 兜底 404 用 redirect 会在守卫前改写目标、丢原路径 | constantRoutes 里直接渲染 404 组件 |
| 7 | /redirect 中转被 TagsView watch 捕获产生"未命名"标签 | 中转类路由加 `meta.noTag`，addView 统一跳过 |
| 8 | 模板引用未定义变量 Vue 只发 **warning** 不报错（曾致联系人对话框静默失效） | 排查"点了没反应"先跑 `e2e/diag.mjs` 抓全量 warning |
| 9 | 前端批量拉数据超 `PAGE_SIZE_MAX`(100) 被 422 拒 | 全量导出逐页循环（见客户列表 handleExport） |
| 10 | E2E 用 `page.goto` 直达页面 = 整页刷新重置 pinia，且绕过菜单 bug | 用例必须点真实菜单/按钮导航 |
| 11 | 递归菜单路径二次拼接产生 /system/user/user | SidebarItem 约定 `basePath=自身完整路径`（见头注释） |
| 12 | 登录/登出/刷新天然无 Authorization 头，审计记不到人 | 登出挂 CurrentUser；刷新回填 state；登录由中间件从 body 提取 username |

## 7. 改动工作流（AI 接管者尤其要遵守）

1. **改前**：读相关文件 + 本文第 5/6 节；涉及路由/守卫先看坑 5/6/7
2. **改后必跑**：
   ```bash
   cd frontend && npx eslint src && npm run build        # 零输出 + 构建通过
   cd backend && .venv/bin/python -m pytest tests/ -q    # 改了后端时
   cd frontend/e2e && node <相关套件>.mjs                 # 见 e2e/README.md 的套件-功能对照
   node diag.mjs                                          # 改了路由/守卫/store 时
   ```
3. **验证标准是浏览器里的真实行为**，不是"代码看起来对"；界面改动截图确认（1366 宽度）
4. 改后端接口契约 → 同步更新前端 `api/` 注释与调用方 → 同步 docs/03 对应小节
5. 提交遵守 5.1 的 git 约定；坑与决策沉淀进 docs/06（ADR + 踩坑表）

## 8. 文档地图

| 文档 | 何时读 |
|---|---|
| `README.md` | 第一次接触，快速开始 |
| `docs/01` 搭建步骤分解 | 想理解"为什么是现在这个结构"/ 从零重建 |
| `docs/02` 架构与工程规范 | 写任何后端代码前 |
| `docs/03` 通用能力详解 | 动认证/权限/审计/分页/文件时（取舍+代码索引） |
| `docs/04` CRM 改造案例 | **开发新业务模块前必读**（完整方法论+可运行范本） |
| `docs/05` 开发流程建议 | 接到新需求时（需求分析→接口→库表的阶段化打法） |
| `docs/06` 设计系统与经验沉淀 | 做 UI 决策前；ADR 与踩坑表在此**持续追加** |
| `docs/07` 前端从零搭建教程 | 写任何前端代码前（含 Pinia 规范、组件通信 7 式、工具库） |
| `frontend/e2e/README.md` | 每次改动后（验收基线与编写约定） |

## 9. 下一步方向（未做，按需启动）

- 审计中间件记录业务 code（当前失败登录 HTTP 200，状态列无法区分业务成败）
- 权限点中文名下发（/auth/info 目前只回编码，个人中心分组用的前端映射）
- 通知/站内信、数据字典、部门与数据权限树等常见企业模块
- CI：GitHub Actions 跑 pytest + eslint + build + E2E（脚本已具备，缺 workflow）
- 生产部署文档：Nginx 配置样例在 docs/07 第 14 步，可扩为完整部署篇

## 10. 环境备忘

- Python 3.12 / Node 22；后端 venv 在 `backend/.venv`
- IDE Pylance 报导入错误 = 没选 `backend/.venv/bin/python` 解释器，不是代码问题
- E2E 依赖本机 Chrome（`CHROME_PATH` 可覆盖）+ `npm i playwright-core`
- 数据库文件 `backend/dev.db`（gitignore），删掉重跑 seed 即全新环境（记得重启后端，坑 4）
