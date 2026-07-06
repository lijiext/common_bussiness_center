"""测试夹具：内存 SQLite + 独立种子数据，测试之间完全隔离。"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from scripts.seed import seed_crm, seed_system


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # 内存库在多连接间共享
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)
    with TestingSession() as session:
        admin, editor = seed_system(session)
        seed_crm(session, admin, editor)
        session.commit()
        yield session


@pytest.fixture()
def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_headers(client):
    res = client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123456"})
    return {"Authorization": f"Bearer {res.json()['data']['token']}"}


@pytest.fixture()
def editor_headers(client):
    res = client.post("/api/v1/auth/login", json={"username": "editor", "password": "editor123456"})
    return {"Authorization": f"Bearer {res.json()['data']['token']}"}
