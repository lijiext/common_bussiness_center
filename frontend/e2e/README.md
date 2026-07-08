# 浏览器 E2E 验证套件

真实浏览器（Chrome headless + playwright-core）驱动的端到端验证，**每次改动前端后必跑相关套件**。
这些脚本是本项目的验收基线：所有历史 bug（菜单 404、联系人对话框失效、未命名标签等）都靠它们复现与回归。

## 运行前提

1. 后端已启动：`cd backend && .venv/bin/uvicorn app.main:app --port 8000`（先 `python -m scripts.seed`）
2. 前端已启动：`cd frontend && npm run dev`（端口 5173）
3. 安装驱动（任意目录一次性）：`npm install playwright-core`
4. 本机有 Chrome：默认用 `/usr/bin/google-chrome`，可用环境变量覆盖 `CHROME_PATH=/path/to/chrome`

## 套件清单

| 脚本 | 覆盖内容 | 用例数 |
|---|---|---|
| `e2e.mjs` | 主流程：登录/动态路由/联查列表/详情/权限差异/数据权限/404 | 11 |
| `e2e-crud.mjs` | 菜单点击导航 + 用户/角色完整增删改查 + 写跟进 | 11 |
| `e2e-tags.mjs` | 标签页：右键菜单/刷新中转/关闭其他/全部/全屏按钮 | 6 |
| `e2e-role.mjs` | 角色分页（自动预置 22 个临时角色并清理）+ 权限大类全选/半选 | 7 |
| `e2e-audit.mjs` | 审计：筛选（时间/操作人/操作）/操作人完整性/CSV 导出内容校验 | 5 |
| `e2e-perms.mjs` | 个人中心权限点分组展示（admin/editor 双视角） | 3 |
| `e2e-visual.mjs` | 全页面截图（存 `./shots/`）+ 远程搜索/Excel 导入导出/图标 | 11 |
| `diag.mjs` | 诊断工具：全场景捕获 console warning+error（排查"点了没反应"先跑这个） | — |

```bash
cd frontend/e2e
node e2e.mjs && node e2e-crud.mjs && node e2e-tags.mjs   # 核心回归
node diag.mjs                                            # 改路由/守卫后必跑
```

## 编写约定（新增用例时遵守）

- **必须点真实菜单/按钮**，不要用 `page.goto` 直达业务页面——goto 是整页刷新会重置 pinia，且绕过了菜单/路由 bug（历史上就因此漏过菜单 404）；
- 断言 console：**warning 也要抓**（模板引用未定义变量 Vue 只发 warn）；
- 造数据的用例负责清理（参考 e2e-role.mjs 用 API 预置/删除临时角色）；
- 每个套件独立可跑，互不依赖执行顺序。
