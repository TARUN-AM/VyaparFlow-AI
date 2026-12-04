from decimal import Decimal
import pytest
from sqlalchemy import select
from app.models import ApprovalRequest, AuditLog, InventoryBatch, Order, User, UserRole
from app.services.approvals import ApprovalError, create_order_approval, decide_approval

def owner(db, store):
    user=User(store_id=store.id,email="owner@example.test",full_name="Owner",password_hash="unused",role=UserRole.OWNER)
    db.add(user); db.flush(); return user

def test_quote_calculates_integer_paise_gst_and_approval_executes_once(db_session, inventory_records):
    user=owner(db_session,inventory_records["store"])
    approval,quote=create_order_approval(db_session,user=user,items=[{"product_id":inventory_records["primary"].id,"quantity":"2"}])
    db_session.commit()
    assert (quote.subtotal_paise,quote.gst_paise,quote.total_paise)==(20000,1000,21000)
    first=decide_approval(db_session,approval.id,user,approve=True)
    second=decide_approval(db_session,approval.id,user,approve=True)
    assert first==second
    assert db_session.scalar(select(Order).where(Order.approval_id==approval.id)) is not None
    assert db_session.scalar(select(InventoryBatch.qty).where(InventoryBatch.batch_no=="SOON"))==Decimal("0.000")
    assert len(db_session.scalars(select(AuditLog).where(AuditLog.action=="order_executed")).all())==1

def test_stock_changed_before_approval_fails_without_partial_order(db_session, inventory_records):
    user=owner(db_session,inventory_records["store"])
    approval,_=create_order_approval(db_session,user=user,items=[{"product_id":inventory_records["primary"].id,"quantity":"6"}])
    db_session.commit()
    for batch in db_session.scalars(select(InventoryBatch).where(InventoryBatch.product_id==inventory_records["primary"].id)).all():
        batch.qty=Decimal("0")
    db_session.commit()
    with pytest.raises(ApprovalError,match="No order or stock changes"):
        decide_approval(db_session,approval.id,user,approve=True)
    assert db_session.scalar(select(Order).where(Order.approval_id==approval.id)) is None
    assert db_session.scalar(select(InventoryBatch.qty).where(InventoryBatch.batch_no=="LATER"))==Decimal("0.000")
    persisted=db_session.get(ApprovalRequest,approval.id)
    assert persisted.execution_status=="FAILED"
