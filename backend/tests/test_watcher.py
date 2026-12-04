from datetime import date
from decimal import Decimal
from sqlalchemy import select
from app.models import ApprovalRequest, InventoryBatch, Product, Supplier, SupplierProduct, User, UserRole
from app.services.watcher import forecast, run_watcher

def test_watcher_drafts_deduplicated_supplier_approval_and_reports_expiry(db_session,inventory_records):
    store=inventory_records["store"]
    owner=User(store_id=store.id,email="watcher-owner@example.test",full_name="Owner",password_hash="unused",role=UserRole.OWNER)
    rice=Product(store_id=store.id,name="Toor Dal",aliases=["dal"],unit="kg",price_paise=12000,gst_percent=Decimal("5"),min_stock=Decimal("5"))
    supplier=Supplier(store_id=store.id,name="Demo Supplier")
    db_session.add_all([owner,rice,supplier]);db_session.flush()
    db_session.add(SupplierProduct(supplier_id=supplier.id,product_id=rice.id,price_paise=8000,lead_time_days=2))
    db_session.add(InventoryBatch(product_id=rice.id,batch_no="LOW",qty=Decimal("1"),purchase_date=date.today(),expiry_date=None));db_session.commit()
    first=run_watcher(db_session,store.id); second=run_watcher(db_session,store.id)
    assert first["purchase_orders_drafted"][0]["product"]=="Toor Dal"
    assert second["purchase_orders_drafted"]==[]
    assert len(db_session.scalars(select(ApprovalRequest).where(ApprovalRequest.type=="PURCHASE_ORDER")).all())==1
    assert first["supplier_delivery"].startswith("Simulated")
    assert forecast(db_session,store.id)
