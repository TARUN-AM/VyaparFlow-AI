import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from fastapi import HTTPException
from app.api.operations import order_bill_pdf
from app.models import ApprovalRequest, Order, OrderItem, User, UserRole

def test_approved_order_bill_pdf_contains_invoice_filename_and_pdf_header(db_session,inventory_records):
    owner=User(store_id=inventory_records["store"].id,email="bill-owner@example.test",full_name="Owner",password_hash="unused",role=UserRole.OWNER)
    db_session.add(owner);db_session.flush()
    approval=ApprovalRequest(store_id=owner.store_id,type="ORDER",payload={"items":[]},status="APPROVED",requested_by=owner.id,idempotency_key="bill-pdf-test",execution_status="EXECUTED")
    db_session.add(approval);db_session.flush()
    order=Order(store_id=owner.store_id,approval_id=approval.id,status="COMPLETED",subtotal_paise=10000,gst_paise=500,total_paise=10500,created_at=datetime.now(timezone.utc))
    db_session.add(order);db_session.flush()
    db_session.add(OrderItem(order_id=order.id,product_id=inventory_records["primary"].id,quantity=Decimal("1"),unit_price_paise=10000,gst_paise=500,total_paise=10500));db_session.commit()
    response=order_bill_pdf(order.id,db_session,owner)
    body=asyncio.run(_read_body(response))
    assert body.startswith(b"%PDF-")
    assert response.headers["content-disposition"].endswith(f'"VF-INV-{order.id:06d}.pdf"')

async def _read_body(response):
    return b"".join([chunk async for chunk in response.body_iterator])

