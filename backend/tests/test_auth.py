"""认证与权限测试（作为测试写法示例）。"""


def test_login_success(client):
    res = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123456"})
    body = res.json()
    assert res.status_code == 200
    assert body["code"] == 0
    assert body["data"]["token"]
    assert body["data"]["refresh_token"]


def test_login_wrong_password(client):
    res = client.post("/api/v1/auth/login", json={"username": "admin", "password": "nope-nope"})
    assert res.json()["code"] == 2004


def test_get_info_requires_token(client):
    res = client.get("/api/v1/auth/info")
    assert res.status_code == 401
    assert res.json()["code"] == 2001


def test_get_info(client, admin_headers):
    data = client.get("/api/v1/auth/info", headers=admin_headers).json()["data"]
    assert "admin" in data["roles"]
    assert "system:user:list" in data["perms"]


def test_editor_cannot_manage_users(client, editor_headers):
    res = client.get("/api/v1/users", headers=editor_headers)
    assert res.status_code == 403
    assert res.json()["code"] == 2003
