# 企业级前后端分离开发模板

基于成熟稳定的开源技术栈，面向企业内部系统（管理后台、业务中台）的**可直接上手开发**的完整工程模板。
![login](docs/images/login.png)
![dashboard](docs/images/dashboard.png)
![customers](docs/images/customers.png)
![userlist](docs/images/userlist.png)
![roles](docs/images/roles.png)
![audit](docs/images/audit.png)
![personal_center](docs/images/personal_center.png)

| 层 | 技术选型 | 说明 |
|---|---|---|
| 前端 | Vue 3 (JavaScript) + Element Plus + Vite + Pinia + Vue Router | **从零搭建**，每个文件都有教学级注释；[vue3-element-admin](https://github.com/midfar/vue3-element-admin) 保留在 `reference/` 作参考 |
| 后端 | FastAPI + SQLAlchemy 2.0 + Pydantic v2 | 经典三层架构（api → service → repository） |
| 数据库 | PostgreSQL / MySQL（开发默认 SQLite） | Alembic 管理迁移 |
| 缓存 | Redis（开发环境可自动降级为进程内缓存） | 登录保护、令牌黑名单 |

## 开箱即得的能力

- ✅ **认证**：JWT 双令牌（access + refresh），令牌旋转防重放，登录失败锁定
- ✅ **权限**：RBAC（用户-角色-权限点），前端路由级 + 后端接口级 + 数据行级三重控制
- ✅ **审计**：中间件自动记录全部写操作（操作人/参数脱敏/耗时/IP），带查询界面接口
- ✅ **分页**：统一分页参数与响应结构，一行代码接入
- ✅ **文件上传下载**：白名单校验、大小限制、UUID 存储防路径穿越、sha256 去重
- ✅ **统一响应/异常**：`{code, message, data}` 全局收敛，业务错误码分段管理
- ✅ **OpenAPI**：自动文档（/docs），泛型响应模型让文档展示真实数据结构
- ✅ **业务示例**：CRM 客户管理模块（多表联查、状态机、数据权限、真实业务流）

## 快速开始

### 1. 后端（3 分钟跑起来，无需安装数据库）

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.seed          # 建表 + 初始化种子数据（默认 SQLite）
uvicorn app.main:app --reload   # http://localhost:8000/docs 查看接口文档
```

### 2. 前端

```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173（vite 已代理 /api → localhost:8000）
```

### 3. 登录体验

| 账号 | 密码 | 角色 | 能看到什么 |
|---|---|---|---|
| admin | admin123456 | 系统管理员 | 全部功能 + 全部客户数据 |
| editor | editor123456 | 业务人员 | 仅 CRM 模块 + 自己名下的客户 |

登录后进入「客户管理」，可体验列表联查、跟进时间线、状态流转、数据权限等真实业务流。

### 4. 生产形态（PG + Redis）

```bash
docker compose up -d
docker compose exec backend alembic upgrade head
docker compose exec backend python -m scripts.seed
```

## 目录结构

```
├── backend/                 # FastAPI 后端
│   ├── app/
│   │   ├── api/v1/          # 接口层：路由 + 参数声明 + 权限依赖（相当于 Controller）
│   │   ├── services/        # 业务层：业务规则 + 事务边界（相当于 Service）
│   │   ├── repositories/    # 数据层：SQL 组装与执行（相当于 DAO/Mapper）
│   │   ├── models/          # SQLAlchemy ORM 模型（相当于 Entity）
│   │   ├── schemas/         # Pydantic 入参/出参模型（相当于 DTO/VO）
│   │   └── core/            # 配置/数据库/安全/分页/审计/统一响应等基础设施
│   ├── alembic/             # 数据库迁移
│   ├── scripts/seed.py      # 种子数据
│   └── tests/               # pytest 测试（含写法示例）
├── frontend/                # 前端（从零搭建，纯 JavaScript）
│   ├── src/api/             # 接口层：一个后端模块一个文件，页面禁止直接用 axios
│   ├── src/stores/          # Pinia：user/permission/app/tagsView（教学级注释）
│   ├── src/router/          # 路由表 + modules/ 模块拆分（动态权限路由）
│   ├── src/layout/          # 布局：递归 Sidebar / Navbar / TagsView / keep-alive
│   ├── src/views/           # 页面：login/dashboard/system/crm/profile/error
│   ├── src/utils/request.js # axios 封装：Bearer、统一响应、401 无感刷新
│   ├── src/permission.js    # 导航守卫（登录校验 + 动态路由挂载）
│   └── src/directives/      # v-permission 按钮级权限指令
├── reference/               # vue3-element-admin 参考实现（组件示例的活文档）
├── docs/                    # 📖 完整文档（从第一行代码开始的分解步骤）
└── docker-compose.yml       # PG + Redis + 后端一键启动
```

## 文档导航

| 文档 | 内容 |
|---|---|
| [01-从零到一：搭建步骤分解](docs/01-从零到一：搭建步骤分解.md) | 这套模板是如何从第一行代码开始一步步搭出来的（第一步做什么、第二步做什么） |
| [02-架构设计与工程规范](docs/02-架构设计与工程规范.md) | 三层架构在 Python 中的优雅实现、分层职责、命名/事务/异常约定 |
| [03-通用能力设计详解](docs/03-通用能力设计详解.md) | 认证、权限、审计、分页、文件、统一响应、OpenAPI 的设计取舍与代码索引 |
| [04-CRM 改造案例](docs/04-CRM改造案例.md) | 以客户管理系统为例，演示如何基于本框架开发一个真实业务模块（含多表联查） |
| [05-项目开发流程建议](docs/05-项目开发流程建议.md) | 需求分析 → 接口设计 → 数据库设计 → 开发 → 测试上线的阶段化打法 |
| [06-设计系统与经验沉淀](docs/06-设计系统与经验沉淀.md) | 可复用的设计决策、踩坑记录、如何把经验沉淀为团队资产 |
| [07-前端从零搭建教程](docs/07-前端从零搭建教程.md) | Vue3+JS+Vite+Pinia+Router 逐步搭建：Pinia 状态管理规范、组件通信全景（props/emit/v-model/store/路由/插槽）、动态路由闭环 |

## 常用命令

```bash
# 后端
cd backend
uvicorn app.main:app --reload            # 开发服务
pytest tests/ -q                         # 测试
alembic revision --autogenerate -m "..."  # 生成迁移
alembic upgrade head                     # 执行迁移

# 前端
cd frontend
npm run dev                              # 开发（连本地后端）
npm run build                            # 生产构建（产物 dist/）
npm run lint                             # 代码检查
```
