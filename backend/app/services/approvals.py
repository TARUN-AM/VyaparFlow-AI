from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import ApprovalRequest, AuditLog, Order, OrderItem, Product, Quotation, User, PurchaseOrder, PurchaseOrderItem
from app.services.inventory import InsufficientStock, check_stock, deduct_fefo

class ApprovalError(ValueError): pass

def calculate_quote(db: Session, store_id: int, items: list[dict]) -> dict:
    lines=[]; subtotal=0; gst_total=0
    for entry in items:
        product=db.scalar(select(Product).where(Product.id==int(entry["product_id"]), Product.store_id==store_id))
        if product is None: raise ApprovalError("A selected product is unavailable")
        qty=Decimal(str(entry["quantity"]))
        if qty <= 0 or qty != qty.quantize(Decimal("0.001")): raise ApprovalError("Quantity must be positive with at most three decimal places")
        line_sub=int((qty*product.price_paise).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        line_gst=int((Decimal(line_sub)*product.gst_percent/100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        subtotal+=line_sub; gst_total+=line_gst
        lines.append({"product_id":product.id,"product_name":product.name,"quantity":str(qty),"unit":product.unit,"unit_price_paise":product.price_paise,"gst_percent":str(product.gst_percent),"subtotal_paise":line_sub,"gst_paise":line_gst,"total_paise":line_sub+line_gst})
    return {"items":lines,"subtotal_paise":subtotal,"gst_paise":gst_total,"total_paise":subtotal+gst_total}

def create_order_approval(db: Session, *, user: User, items: list[dict], customer_id: int|None=None, idempotency_key: str|None=None) -> tuple[ApprovalRequest, Quotation]:
    key=idempotency_key or str(uuid4())
    existing=db.scalar(select(ApprovalRequest).where(ApprovalRequest.idempotency_key==key))
    if existing:
        quote=db.scalar(select(Quotation).where(Quotation.approval_id==existing.id))
        if quote is None: raise ApprovalError("An approval with this key already exists")
        return existing,quote
    quote_data=calculate_quote(db,user.store_id,items)
    for line in quote_data["items"]:
        facts=check_stock(db,line["product_id"],Decimal(line["quantity"]))
        if facts["short_by"]>0: raise ApprovalError(f"Insufficient stock for {line['product_name']}; select a recovery option first")
    payload={**quote_data,"customer_id":customer_id}
    approval=ApprovalRequest(store_id=user.store_id,type="ORDER",payload=payload,status="PENDING",requested_by=user.id,idempotency_key=key)
    db.add(approval); db.flush()
    quote=Quotation(store_id=user.store_id,approval_id=approval.id,quote_no=f"VF-{approval.id:06d}",payload=payload,subtotal_paise=quote_data["subtotal_paise"],gst_paise=quote_data["gst_paise"],total_paise=quote_data["total_paise"])
    db.add(quote)
    db.add(AuditLog(store_id=user.store_id,actor_id=user.id,action="approval_requested",entity_type="approval_request",entity_id=str(approval.id),details={"total_paise":quote_data["total_paise"]}))
    db.flush()
    return approval,quote

def edit_approval(db: Session, approval: ApprovalRequest, items: list[dict], actor: User) -> Quotation:
    if approval.status!="PENDING": raise ApprovalError("Only pending approvals can be edited")
    data=calculate_quote(db,approval.store_id,items)
    for line in data["items"]:
        facts=check_stock(db,line["product_id"],Decimal(line["quantity"]))
        if facts["short_by"]>0: raise ApprovalError(f"Insufficient stock for {line['product_name']}")
    approval.payload={**data,"customer_id":approval.payload.get("customer_id")}
    quote=db.scalar(select(Quotation).where(Quotation.approval_id==approval.id))
    quote.payload=approval.payload; quote.subtotal_paise=data["subtotal_paise"]; quote.gst_paise=data["gst_paise"]; quote.total_paise=data["total_paise"]
    db.add(AuditLog(store_id=approval.store_id,actor_id=actor.id,action="approval_edited",entity_type="approval_request",entity_id=str(approval.id),details={"total_paise":data["total_paise"]}))
    return quote

def decide_approval(db: Session, approval_id: int, actor: User, *, approve: bool) -> dict:
    try:
        approval=db.scalar(select(ApprovalRequest).where(ApprovalRequest.id==approval_id,ApprovalRequest.store_id==actor.store_id).with_for_update())
        if approval is None: raise ApprovalError("Approval request not found")
        if approval.execution_status=="APPROVED" and approval.type=="PURCHASE_ORDER":
            po=db.scalar(select(PurchaseOrder).where(PurchaseOrder.approval_id==approval.id)); return {"status":"APPROVED","purchase_order_id":po.id,"supplier_delivery":"Simulated; no supplier was contacted."}
        if approval.execution_status=="EXECUTED":
            order=db.scalar(select(Order).where(Order.approval_id==approval.id)); return {"status":"EXECUTED","order_id":order.id,"total_paise":order.total_paise}
        if approval.status!="PENDING": raise ApprovalError(f"Approval is already {approval.status.lower()}")
        approval.decided_by=actor.id
        from datetime import datetime, timezone
        approval.decided_at=datetime.now(timezone.utc)
        if not approve:
            approval.status="REJECTED"; db.add(AuditLog(store_id=approval.store_id,actor_id=actor.id,action="approval_rejected",entity_type="approval_request",entity_id=str(approval.id),details={})); db.commit(); return {"status":"REJECTED"}
        if actor.role.value!="OWNER": raise ApprovalError("Owner role required")
        approval.status="APPROVED"
        if approval.type=="PURCHASE_ORDER":
            po=PurchaseOrder(store_id=approval.store_id,supplier_id=approval.payload["supplier_id"],approval_id=approval.id,status="DRAFT",total_paise=approval.payload["total_paise"])
            db.add(po); db.flush()
            for item in approval.payload["items"]:
                db.add(PurchaseOrderItem(purchase_order_id=po.id,product_id=item["product_id"],quantity=Decimal(item["quantity"]),unit_cost_paise=item["unit_cost_paise"]))
            approval.execution_status="APPROVED"
            db.add(AuditLog(store_id=approval.store_id,actor_id=actor.id,action="purchase_order_approved",entity_type="purchase_order",entity_id=str(po.id),details={"supplier_id":po.supplier_id,"simulated_delivery":True}))
            db.commit(); return {"status":"APPROVED","purchase_order_id":po.id,"supplier_delivery":"Simulated; no supplier was contacted."}
        lines=approval.payload["items"]
        # Acquire all batch locks in product order and validate every line before changing any rows.
        for line in sorted(lines,key=lambda row:row["product_id"]):
            facts=check_stock(db,line["product_id"],Decimal(line["quantity"]))
            if facts["short_by"]>0: raise InsufficientStock(Decimal(line["quantity"]),facts["available"])
        order=Order(store_id=approval.store_id,customer_id=approval.payload.get("customer_id"),approval_id=approval.id,subtotal_paise=approval.payload["subtotal_paise"],gst_paise=approval.payload["gst_paise"],total_paise=approval.payload["total_paise"])
        db.add(order); db.flush()
        for line in lines:
            qty=Decimal(line["quantity"])
            deduct_fefo(db,line["product_id"],qty,reason="approved_order",ref_type="order",ref_id=str(order.id))
            db.add(OrderItem(order_id=order.id,product_id=line["product_id"],quantity=qty,unit_price_paise=line["unit_price_paise"],gst_paise=line["gst_paise"],total_paise=line["total_paise"]))
        approval.execution_status="EXECUTED"
        db.add(AuditLog(store_id=approval.store_id,actor_id=actor.id,action="order_executed",entity_type="order",entity_id=str(order.id),details={"approval_id":approval.id,"total_paise":order.total_paise}))
        db.commit(); return {"status":"EXECUTED","order_id":order.id,"total_paise":order.total_paise}
    except InsufficientStock as exc:
        db.rollback()
        approval=db.scalar(select(ApprovalRequest).where(ApprovalRequest.id==approval_id,ApprovalRequest.store_id==actor.store_id).with_for_update())
        if approval and approval.execution_status!="EXECUTED":
            approval.status="APPROVED"; approval.execution_status="FAILED"; approval.failure_reason=f"Stock changed before approval execution; available {exc.available}, requested {exc.requested}"
            approval.decided_by=actor.id
            db.add(AuditLog(store_id=approval.store_id,actor_id=actor.id,action="order_execution_failed",entity_type="approval_request",entity_id=str(approval.id),details={"reason":approval.failure_reason}))
            db.commit()
        raise ApprovalError("Stock changed before execution. No order or stock changes were committed.") from exc
    except Exception:
        db.rollback(); raise
