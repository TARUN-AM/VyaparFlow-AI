from datetime import date
from decimal import Decimal
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.db.base import Base
from app.models import ApprovalRequest, InventoryBatch, Order, Product, Store, User, UserRole
from app.services.approvals import ApprovalError, create_order_approval, decide_approval

def run_safety_simulation()->dict:
    engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    try:
        with Session(engine,expire_on_commit=False) as db:
            store=Store(name="Isolated safety simulation");db.add(store);db.flush()
            owner=User(store_id=store.id,email="torture@example.test",full_name="Safety simulation",password_hash="unused",role=UserRole.OWNER);db.add(owner);db.flush()
            products=[]
            for name in ("Idempotency check","Stale stock check"):
                product=Product(store_id=store.id,name=name,aliases=[],unit="unit",price_paise=100,gst_percent=Decimal("0"),min_stock=Decimal("0"));db.add(product);db.flush()
                db.add(InventoryBatch(product_id=product.id,batch_no=f"B-{product.id}",qty=Decimal("2"),purchase_date=date.today(),expiry_date=None));products.append(product)
            db.commit()
            approval,_=create_order_approval(db,user=owner,items=[{"product_id":products[0].id,"quantity":"1"}],idempotency_key="torture-idempotency");db.commit()
            first=decide_approval(db,approval.id,owner,approve=True);second=decide_approval(db,approval.id,owner,approve=True)
            duplicate_safe=first["order_id"]==second["order_id"] and len(db.scalars(select(Order).where(Order.approval_id==approval.id)).all())==1
            stale,_=create_order_approval(db,user=owner,items=[{"product_id":products[1].id,"quantity":"2"}],idempotency_key="torture-stale-stock");db.commit()
            batch=db.scalar(select(InventoryBatch).where(InventoryBatch.product_id==products[1].id));batch.qty=Decimal("0");db.commit()
            try: decide_approval(db,stale.id,owner,approve=True);stale_rejected=False
            except ApprovalError: stale_rejected=True
            no_partial=db.scalar(select(Order).where(Order.approval_id==stale.id)) is None
            return {"isolated":True,"double_approve_idempotent":duplicate_safe,"changed_stock_rejected":stale_rejected,"no_partial_order":no_partial,"passed":duplicate_safe and stale_rejected and no_partial,"message":"Ran against a temporary isolated SQLite database; no store data was changed."}
    finally: engine.dispose()
