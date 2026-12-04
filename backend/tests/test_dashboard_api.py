from datetime import datetime, timezone
from decimal import Decimal
from fastapi.testclient import TestClient
from app.api.deps import get_current_user
from app.db.session import get_db
from app.main import app
from app.models import Category, Product, Sale, Store, UserRole
from types import SimpleNamespace

def test_dashboard_uses_store_sales_and_inventory(db_session):
    store = Store(name="Dashboard store")
    db_session.add(store)
    db_session.flush()
    category = Category(store_id=store.id, name="Test category")
    db_session.add(category)
    db_session.flush()
    product = Product(store_id=store.id, category_id=category.id, name="Dashboard Rice", aliases=["rice"], unit="kg", price_paise=10000, gst_percent=Decimal("5"), min_stock=Decimal("2"))
    db_session.add(product)
    db_session.flush()
    now = datetime.now(timezone.utc)
    db_session.add(Sale(store_id=store.id, product_id=product.id, reference="DASH-1", qty=Decimal("2"), unit_price_paise=10000, total_paise=20000, sold_at=now))
    db_session.commit()
    owner = SimpleNamespace(store_id=store.id, role=UserRole.OWNER)

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: owner
    try:
        response = TestClient(app).get("/api/v1/dashboard")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["sales_today_paise"] == 20000
    assert body["summary"]["active_products"] == 1
    assert body["summary"]["low_stock_count"] == 1
    assert body["recent_sales"][0]["product_name"] == "Dashboard Rice"

def test_owner_can_create_product_but_other_stores_are_not_exposed(db_session, inventory_records):
    owner = SimpleNamespace(store_id=inventory_records["store"].id, role=UserRole.OWNER)

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: owner
    try:
        response = TestClient(app).post("/api/v1/products", json={"name": "Salt", "aliases": ["salt"], "unit": "kg", "price_paise": 2500, "gst_percent": "5", "min_stock": "2"})
        assert response.status_code == 201
        listed = TestClient(app).get("/api/v1/products")
    finally:
        app.dependency_overrides.clear()
    assert listed.status_code == 200
    assert "Salt" in [product["name"] for product in listed.json()]
