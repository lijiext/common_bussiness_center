"""CRM 业务规则测试。"""


def test_customer_list_join_fields(client, admin_headers):
    data = client.get("/api/v1/crm/customers", headers=admin_headers).json()["data"]
    assert data["total"] >= 4
    row = data["items"][0]
    # 联查出来的聚合字段
    assert {"owner_name", "contact_count", "follow_up_count", "last_followed_at"} <= row.keys()


def test_keyword_search_matches_contact_name(client, admin_headers):
    data = client.get(
        "/api/v1/crm/customers", params={"keyword": "张伟"}, headers=admin_headers
    ).json()["data"]
    assert data["total"] == 1
    assert data["items"][0]["name"] == "杭州云启科技有限公司"


def test_data_scope_editor_sees_own_only(client, editor_headers):
    data = client.get("/api/v1/crm/customers", headers=editor_headers).json()["data"]
    assert all(item["owner_name"] == "销售小王" for item in data["items"])


def test_create_with_contacts_and_follow_up_flow(client, editor_headers):
    created = client.post(
        "/api/v1/crm/customers",
        json={"name": "测试客户", "contacts": [{"name": "联系人甲", "is_primary": True}]},
        headers=editor_headers,
    ).json()["data"]
    assert created["status"] == "lead"
    assert len(created["contacts"]) == 1

    client.post(
        f"/api/v1/crm/customers/{created['id']}/follow-ups",
        json={"type": "phone", "content": "首次沟通"},
        headers=editor_headers,
    )
    detail = client.get(f"/api/v1/crm/customers/{created['id']}", headers=editor_headers).json()["data"]
    assert detail["status"] == "following"  # 写跟进后自动推进状态


def test_status_cannot_rollback(client, editor_headers):
    # 客户 2 是已成交（won），不允许回退为潜在（lead）
    res = client.put("/api/v1/crm/customers/2", json={"status": "lead"}, headers=editor_headers)
    assert res.json()["code"] == 1004
