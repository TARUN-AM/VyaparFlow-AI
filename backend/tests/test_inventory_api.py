from fastapi.testclient import TestClient
from app.api.deps import get_current_user
from app.db.session import get_db
from app.main import app
from app.models import UserRole
from types import SimpleNamespace

def test_inventory_endpoint_is_store_scoped(db_session, inventory_records):
    owner = SimpleNamespace(store_id=inventory_records["store"].id, role=UserRole.OWNER)

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: owner
    try:
        response = TestClient(app).get("/api/v1/inventory")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    oil = next(item for item in response.json() if item["name"] == "Oil A")
    assert oil["available_qty"] == "10.000"
    assert oil["total_qty"] == "30.000"

def test_staff_cannot_create_inventory_products(db_session, inventory_records):
    staff = SimpleNamespace(store_id=inventory_records["store"].id, role=UserRole.STAFF)

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: staff
    try:
        response = TestClient(app).post("/api/v1/products", json={"name": "New item", "unit": "kg", "price_paise": 100, "gst_percent": "5", "min_stock": "2"})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 403

def test_stock_check_and_alternatives_are_store_scoped(db_session, inventory_records):
    owner = SimpleNamespace(store_id=inventory_records["store"].id, role=UserRole.OWNER)

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: owner
    try:
        client = TestClient(app)
        check = client.get(f"/api/v1/inventory/{inventory_records['primary'].id}/stock-check?qty=12")
        alternatives = client.get(f"/api/v1/inventory/{inventory_records['primary'].id}/alternatives?qty=5")
        invalid_precision = client.get(f"/api/v1/inventory/{inventory_records['primary'].id}/stock-check?qty=1.0001")
    finally:
        app.dependency_overrides.clear()
    assert check.status_code == 200
    assert check.json()["short_by"] == "2.000"
    assert [item["name"] for item in alternatives.json()] == ["Oil B"]
    assert invalid_precision.status_code == 422
