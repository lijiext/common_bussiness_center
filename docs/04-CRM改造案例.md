# 04 · CRM 改造案例：如何基于本框架开发一个真实业务模块

> 以「客户管理系统」为例，完整演示从需求到上线的模块开发过程。
> 本模块代码全部在仓库中可运行：后端 `app/{models,schemas,repositories,services,api/v1}/crm*`，前端 `src/{api/crm.js,views/crm,router/modules/crm.ts}`。

## 一、需求分析（真实业务流）

**业务描述**：销售团队管理客户全生命周期。

- 客户按状态流转：`潜在 lead → 跟进中 following → 已成交 won / 已流失 lost`；
- 一个客户有多个**联系人**（其中一个主联系人）、多条**跟进记录**（谁、何时、以什么方式、聊了什么、下一步）；
- 每个客户有唯一**负责人**（销售）；销售只能看自己的客户，管理员看全部；
- 列表页要看到：负责人姓名、联系人数、跟进次数、最近跟进时间（跨 4 张表）；
- 管理层要看统计：按状态分布、按销售的客户量/成交量/跟进量。

**提炼业务规则**（这一步最关键，规则决定 Service 层代码）：

| # | 规则 | 实现位置 |
|---|---|---|
| R1 | 非管理员只能查/改自己名下客户 | `crm_service` 数据权限过滤 + `_check_data_scope` |
| R2 | 已成交/已流失不允许回退为潜在 | `_FORBIDDEN_TRANSITIONS` 状态机 |
| R3 | 给潜在客户写跟进 → 自动推进为跟进中 | `add_follow_up` 业务联动 |
| R4 | 只有管理员能转移客户负责人 | `update` 中判断 |
| R5 | 删除客户是软删除，历史可追溯 | `is_deleted` 标记 |
| R6 | 创建客户可携带联系人，同一事务落库 | `create` 单次 commit |

## 二、数据库设计

```
sys_user (已有)          crm_customer                crm_contact
┌──────────┐   1      n ┌──────────────┐   1     n ┌────────────┐
│ id       │←───────────│ owner_id(FK) │←──────────│ customer_id│
│ username │            │ name         │           │ name/title │
└──────────┘            │ status       │           │ is_primary │
                        │ level  A/B/C │           └────────────┘
                        │ is_deleted   │   1     n ┌────────────┐
                        └──────────────┘←──────────│ crm_follow_up
                                                   │ user_id(FK→sys_user)
                                                   │ type/content
                                                   │ followed_at │
                                                   └────────────┘
```

设计要点：
- 表名带模块前缀 `crm_`，与系统表 `sys_` 区隔；
- 状态/等级/跟进方式存**短字符串**（应用层 `Literal` 校验），不用数据库枚举——加值不需要 DDL；
- 高频过滤字段（status、owner_id、is_deleted、followed_at）建索引；
- 金额类字段用 `Numeric` 不用 Float（精度）。

## 三、后端实现：五个文件的开发顺序

### 1. Model（`models/crm.py`）——先把关系画对

- `Customer.contacts` / `Customer.follow_ups` 用 `cascade="all, delete-orphan"`；
- `owner` 关系 `lazy="joined"`（详情页必带）、`contacts` 用 `selectin`（避免 N+1）；
- 跟进记录默认按时间倒序（`order_by` 声明在 relationship 上）。

### 2. Schema（`schemas/crm.py`）——契约先行

五件套：`CustomerCreate`（含内嵌 `contacts`）、`CustomerUpdate`（全可选，PATCH 语义）、`CustomerQuery`（筛选条件）、`CustomerListItem`（**列表行是联查聚合结果**，不是 ORM 映射）、`CustomerDetail`（含联系人与跟进）。

> 经验：**列表和详情分开建模**。列表是"宽表"（聚合字段），详情是"深树"（关联集合），揉在一起两边都难受。

### 3. Repository（`repositories/crm_repo.py`）——多表联查的标准写法

本案例的核心技术点，值得细看 `search_stmt()`：

```sql
SELECT c.*, u.nickname AS owner_name,
       COALESCE(ct.cnt,0) AS contact_count,
       COALESCE(fu.cnt,0) AS follow_up_count, fu.last_at
FROM crm_customer c
JOIN sys_user u            ON u.id = c.owner_id
LEFT JOIN (SELECT customer_id, COUNT(*) cnt
           FROM crm_contact GROUP BY customer_id) ct ON ct.customer_id = c.id
LEFT JOIN (SELECT customer_id, COUNT(*) cnt, MAX(followed_at) last_at
           FROM crm_follow_up GROUP BY customer_id) fu ON fu.customer_id = c.id
WHERE c.is_deleted = false
```

为什么这样写而不是直接 JOIN 三张表？
- 直接 JOIN 联系人和跟进会造成**行数膨胀**（1 客户 × 3 联系人 × 5 跟进 = 15 行），count 全错；
- **聚合子查询先把子表压成每客户一行**，再 LEFT JOIN，数量与时间都正确；
- 关键字搜索要求"客户名 OR 联系人名"命中：用 `EXISTS` 子查询而不是 JOIN + DISTINCT（不膨胀、可走索引）。

统计接口 `stats_by_owner()` 演示：JOIN + GROUP BY + 条件聚合（`SUM(CASE WHEN status='won' ...)`，跨 PG/MySQL/SQLite 可移植）+ 关联标量子查询。

### 4. Service（`services/crm_service.py`）——业务规则的家

R1~R6 每条规则都能在这里找到对应代码。注意模式：

- 所有写操作先过 `_get_writable()`（存在性 + 软删除 + 数据权限三合一）；
- 状态机用**集合声明**非法流转，比 if/else 树好维护；
- `create` 里客户与联系人一次 commit（事务边界在 Service 的直接体现）。

### 5. API（`api/v1/crm.py`）——纯声明

每个端点 ≤ 3 行：声明权限点 → 调 Service → `ok()` 包装。嵌套资源用子路径表达：`POST /customers/{id}/follow-ups`。

最后三件事：路由注册（`api/v1/router.py`）、权限点入种子（`scripts/seed.py` 的 `PERMISSIONS`）、写测试（`tests/test_crm.py` 覆盖 R1/R2/R3/联查字段）。

## 四、前端实现

| 文件 | 内容 |
|---|---|
| `src/api/crm.js` | 8 个接口函数，参数注释标明后端契约 |
| `src/views/crm/customer/constants.js` | 状态/等级/跟进方式映射（与后端枚举对齐，注明出处） |
| `src/views/crm/customer/list.vue` | 统计卡片 + 筛选区 + 联查字段表格 + 分页 + 新建对话框 |
| `src/views/crm/customer/detail.vue` | 描述列表 + 状态流转按钮 + 联系人表格 + 跟进时间线 + 两个表单对话框 |
| `src/router/modules/crm.ts` | 路由模块，`meta.roles: ['admin','editor']` |

要点：
- 列表页的 `owner_name / contact_count / last_followed_at` 直接消费后端联查字段，**前端不做二次请求拼装**；
- 状态流转按钮不在前端判断合法性——点了非法流转由后端状态机拒绝并提示（单一事实来源）；
- 时间显示 `new Date(value + 'Z')`：后端存 UTC，前端转本地时区。

## 五、验收清单（本模块已全部通过）

- [x] admin 看到 4+ 客户，editor 只看到自己名下 3 个（R1）
- [x] 搜索联系人名"张伟"能命中所属客户（跨表搜索）
- [x] 列表联查字段与详情数据一致
- [x] won 客户改 lead 被拒绝，提示可读（R2）
- [x] 给 lead 客户写跟进后状态自动变 following（R3）
- [x] editor 转移负责人被拒绝（R4）
- [x] 删除后列表不可见，数据库记录仍在（R5）
- [x] 创建客户+联系人原子成功（R6）
- [x] 全部写操作出现在审计日志中
- [x] pytest 用例覆盖上述规则

## 六、举一反三：开发你自己的模块

把"客户"换成你的聚合根（订单/工单/合同…），复制这个流程：

1. 用一段话写清业务流，**提炼成编号的业务规则表**；
2. 画 ER 图定表结构（前缀、索引、软删除策略）；
3. 按 Model → Schema → Repository → Service → API 顺序开发（每层只做自己的事）；
4. 权限点入种子数据，测试覆盖每条业务规则；
5. 前端 api → constants → 页面 → 路由模块。

一个中等复杂度模块（3~5 张表）按此流程约 2~3 人日。
