"""初始化种子数据：建表 + 角色/权限点/用户 + CRM 示例数据。

用法（在 backend 目录下）：
    python -m scripts.seed

幂等：已存在的数据不会重复插入，可反复执行。
开发环境直接 create_all 建表；生产环境请使用 Alembic 迁移（见 docs/02-工程规范）。
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.crm import Contact, Customer, FollowUp
from app.models.system import Permission, Role, User

PERMISSIONS = [
    # (code, name, module)
    ("system:user:list", "用户-查询", "system"),
    ("system:user:create", "用户-新增", "system"),
    ("system:user:update", "用户-修改", "system"),
    ("system:user:delete", "用户-删除", "system"),
    ("system:role:list", "角色-查询", "system"),
    ("system:role:create", "角色-新增", "system"),
    ("system:role:update", "角色-修改", "system"),
    ("system:role:delete", "角色-删除", "system"),
    ("system:audit:list", "审计日志-查询", "system"),
    ("common:file:upload", "文件-上传", "common"),
    ("common:file:download", "文件-下载", "common"),
    ("crm:customer:list", "客户-查询列表", "crm"),
    ("crm:customer:read", "客户-查看详情", "crm"),
    ("crm:customer:create", "客户-新增", "crm"),
    ("crm:customer:update", "客户-修改", "crm"),
    ("crm:customer:delete", "客户-删除", "crm"),
    ("crm:customer:follow", "客户-写跟进", "crm"),
]

# editor 角色的权限：文件 + CRM 全部（但无系统管理）
EDITOR_PERMS = [c for c, _, m in PERMISSIONS if m in ("common", "crm")]


def get_or_create(db: Session, model, defaults: dict | None = None, **kwargs):
    obj = db.query(model).filter_by(**kwargs).first()
    if obj:
        return obj, False
    obj = model(**kwargs, **(defaults or {}))
    db.add(obj)
    db.flush()
    return obj, True


def seed_system(db: Session) -> tuple[User, User]:
    perms = {}
    for code, name, module in PERMISSIONS:
        perm, _ = get_or_create(db, Permission, defaults={"name": name, "module": module}, code=code)
        perms[code] = perm

    admin_role, created = get_or_create(
        db, Role, defaults={"name": "系统管理员", "description": "拥有全部权限"}, code="admin"
    )
    if created:
        admin_role.permissions = list(perms.values())

    editor_role, created = get_or_create(
        db, Role, defaults={"name": "业务人员", "description": "CRM 业务操作，无系统管理权限"}, code="editor"
    )
    if created:
        editor_role.permissions = [perms[c] for c in EDITOR_PERMS]

    admin, created = get_or_create(
        db, User,
        defaults={
            "password_hash": hash_password("admin123456"),
            "nickname": "超级管理员",
            "email": "admin@example.com",
        },
        username="admin",
    )
    if created:
        admin.roles = [admin_role]

    editor, created = get_or_create(
        db, User,
        defaults={
            "password_hash": hash_password("editor123456"),
            "nickname": "销售小王",
            "email": "editor@example.com",
        },
        username="editor",
    )
    if created:
        editor.roles = [editor_role]

    return admin, editor


def seed_crm(db: Session, admin: User, editor: User) -> None:
    if db.query(Customer).count() > 0:
        return

    # 时间统一存 UTC（与业务代码一致），展示时由前端转本地时区
    now = datetime.now(timezone.utc)
    samples = [
        {
            "name": "杭州云启科技有限公司", "industry": "互联网", "level": "A",
            "status": "following", "source": "展会", "annual_revenue": 5000,
            "address": "杭州市余杭区未来科技城", "owner": editor,
            "contacts": [
                Contact(name="张伟", title="CTO", phone="13800000001", email="zhangwei@yunqi.com", is_primary=True),
                Contact(name="李娜", title="采购经理", phone="13800000002"),
            ],
            "follow_ups": [
                ("visit", "上门演示了系统 Demo，对权限模块很感兴趣", "下周出报价方案", now - timedelta(days=3)),
                ("phone", "电话确认预算范围 50-80 万", "约上门拜访", now - timedelta(days=10)),
            ],
        },
        {
            "name": "苏州精工制造股份有限公司", "industry": "制造业", "level": "B",
            "status": "won", "source": "老客户转介绍", "annual_revenue": 12000,
            "address": "苏州工业园区", "owner": editor,
            "contacts": [Contact(name="王强", title="信息部主任", phone="13800000003", is_primary=True)],
            "follow_ups": [
                ("visit", "签署年度框架合同", "安排项目启动会", now - timedelta(days=1)),
                ("email", "发送合同初稿", "等待法务审核", now - timedelta(days=7)),
                ("phone", "初次接触，介绍公司产品线", "发送产品资料", now - timedelta(days=30)),
            ],
        },
        {
            "name": "上海蓝海贸易有限公司", "industry": "贸易", "level": "C",
            "status": "lead", "source": "官网表单", "annual_revenue": 800,
            "address": "上海市浦东新区", "owner": admin,
            "contacts": [Contact(name="赵敏", title="总经理", phone="13800000004", is_primary=True)],
            "follow_ups": [],
        },
        {
            "name": "北京慧策咨询有限公司", "industry": "咨询", "level": "B",
            "status": "lost", "source": "电话陌拜", "annual_revenue": 300,
            "address": "北京市朝阳区", "owner": editor,
            "contacts": [],
            "follow_ups": [("phone", "预算不足，今年暂不采购", "半年后回访", now - timedelta(days=15))],
        },
    ]

    for item in samples:
        customer = Customer(
            name=item["name"], industry=item["industry"], level=item["level"],
            status=item["status"], source=item["source"],
            annual_revenue=item["annual_revenue"], address=item["address"],
            owner_id=item["owner"].id, contacts=item["contacts"],
        )
        db.add(customer)
        db.flush()
        for type_, content, next_plan, followed_at in item["follow_ups"]:
            db.add(FollowUp(
                customer_id=customer.id, user_id=item["owner"].id,
                type=type_, content=content, next_plan=next_plan, followed_at=followed_at,
            ))


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        admin, editor = seed_system(db)
        seed_crm(db, admin, editor)
        db.commit()
    print("种子数据初始化完成：")
    print("  管理员  admin  / admin123456   （角色 admin，全部权限）")
    print("  业务员  editor / editor123456  （角色 editor，仅 CRM + 文件）")


if __name__ == "__main__":
    main()
