import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import main

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSession = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False)
main.Base.metadata.create_all(bind=TEST_ENGINE)


def override_db():
    session = TestSession()
    try:
        yield session
    finally:
        session.close()

main.app.dependency_overrides[main.db] = override_db
client = TestClient(main.app)


def setup_function():
    main.Base.metadata.drop_all(bind=TEST_ENGINE)
    main.Base.metadata.create_all(bind=TEST_ENGINE)
    session = TestSession()
    session.add(main.User(username="admin", password_hash=main.pwd.hash("TestAdmin@123"), role="Admin"))
    session.add(main.User(username="analyst", password_hash=main.pwd.hash("TestAnalyst@123"), role="Analyst"))
    session.add(main.Product(sku="TEST1", name="Test Runner", category="Shoes", size="9", color="Black", price=100, stock=5))
    session.commit()
    session.close()


def login(username, password):
    response = client.post("/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_analyst_cannot_create_product():
    headers = login("analyst", "TestAnalyst@123")
    response = client.post("/products", headers=headers, json={"sku":"X2","name":"Nope","category":"Shoes","price":10,"stock":1})
    assert response.status_code == 403


def test_admin_can_export_xlsx():
    headers = login("admin", "TestAdmin@123")
    response = client.get("/exports/products.xlsx", headers=headers)
    assert response.status_code == 200
    assert "spreadsheetml" in response.headers["content-type"]


def test_agent_key_required():
    response = client.get("/agent/products")
    assert response.status_code == 401


def test_agent_inventory_read_with_key(monkeypatch):
    monkeypatch.setattr(main, "AGENT_KEY", "test-agent-key")
    response = client.get("/agent/inventory", headers={"X-API-Key":"test-agent-key"})
    assert response.status_code == 200
    assert response.json()["items"][0]["sku"] == "TEST1"


def test_analyst_can_use_read_only_prompt():
    headers = login("analyst", "TestAnalyst@123")
    response = client.post("/prompt", headers=headers, json={"prompt": "show products"})
    assert response.status_code == 200
    assert response.json()["action"] == "list_products"


def test_analyst_cannot_modify_stock_through_prompt():
    headers = login("analyst", "TestAnalyst@123")
    response = client.post("/prompt", headers=headers, json={"prompt": "set stock TEST1 to 99"})
    assert response.status_code == 403
    session = TestSession()
    try:
        assert session.query(main.Product).filter_by(sku="TEST1").first().stock == 5
    finally:
        session.close()
