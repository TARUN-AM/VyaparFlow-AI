from decimal import Decimal
from sqlalchemy import select
from app.models import ApprovalRequest, PurchaseOrder, PurchaseOrderItem, Supplier, SupplierProduct, User, UserRole
from app.services.approvals import decide_approval

def test_approved_purchase_order_is_persisted_and_delivery_is_labeled_simulated(db_session,inventory_records):
    store=inventory_records["store"]
    owner=User(store_id=store.id,email="po-owner@example.test",full_name="Owner",password_hash="unused",role=UserRole.OWNER)
    supplier=Supplier(store_id=store.id,name="Supplier");db_session.add_all([owner,supplier]);db_session.flush()
    product=inventory_records["primary"]
    db_session.add(SupplierProduct(supplier_id=supplier.id,product_id=product.id,price_paise=9000,lead_time_days=3));db_session.flush()
    approval=ApprovalRequest(store_id=store.id,type="PURCHASE_ORDER",payload={"supplier_id":supplier.id,"total_paise":9000,"items":[{"product_id":product.id,"quantity":"1","unit_cost_paise":9000}]},status="PENDING",requested_by=owner.id,idempotency_key="po-request-test")
    db_session.add(approval);db_session.commit()
    result=decide_approval(db_session,approval.id,owner,approve=True)
    assert result["supplier_delivery"].startswith("Simulated")
    po=db_session.scalar(select(PurchaseOrder).where(PurchaseOrder.approval_id==approval.id))
    assert po is not None and db_session.scalar(select(PurchaseOrderItem).where(PurchaseOrderItem.purchase_order_id==po.id)).quantity==Decimal("1")
