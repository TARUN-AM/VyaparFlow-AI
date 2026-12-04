import os
from datetime import date, timedelta
from decimal import Decimal
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models import Category, InventoryBatch, Product, Store

os.environ.setdefault("JWT_SECRET", "test-only-secret-that-is-at-least-32-characters")

@pytest.fixture
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()

@pytest.fixture
def inventory_records(db_session):
    store = Store(name="Inventory test store")
    db_session.add(store)
    db_session.flush()
    category = Category(store_id=store.id, name="Oil")
    db_session.add(category)
    db_session.flush()
    primary = Product(store_id=store.id, category_id=category.id, name="Oil A", aliases=["oil"], unit="L", price_paise=10000, gst_percent=Decimal("5"), min_stock=Decimal("3"))
    alternative = Product(store_id=store.id, category_id=category.id, name="Oil B", aliases=["oil b"], unit="L", price_paise=10500, gst_percent=Decimal("5"), min_stock=Decimal("1"))
    db_session.add_all([primary, alternative])
    db_session.flush()
    today = date.today()
    db_session.add_all([
        InventoryBatch(product_id=primary.id, batch_no="SOON", qty=Decimal("2"), purchase_date=today, expiry_date=today + timedelta(days=1)),
        InventoryBatch(product_id=primary.id, batch_no="LATER", qty=Decimal("3"), purchase_date=today, expiry_date=today + timedelta(days=4)),
        InventoryBatch(product_id=primary.id, batch_no="NO-EXPIRY", qty=Decimal("5"), purchase_date=today, expiry_date=None),
        InventoryBatch(product_id=primary.id, batch_no="EXPIRED", qty=Decimal("20"), purchase_date=today, expiry_date=today - timedelta(days=1)),
        InventoryBatch(product_id=alternative.id, batch_no="ALT", qty=Decimal("6"), purchase_date=today, expiry_date=None),
    ])
    db_session.flush()
    return {"store": store, "category": category, "primary": primary, "alternative": alternative}
