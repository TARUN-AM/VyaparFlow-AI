from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import select
from uuid import uuid4
from sqlalchemy.orm import Session
from app.models import ApprovalRequest, AuditLog, Product, Supplier, SupplierProduct, User, UserRole, AgentRun
from app.services.inventory import expiring_batches, inventory_snapshot

def run_watcher(db:Session,store_id:int)->dict:
    low=[row for row in inventory_snapshot(db,store_id) if row["is_low_stock"]]
    expiring=expiring_batches(db,store_id,days=10)
    owners=db.scalars(select(User).where(User.store_id==store_id,User.role==UserRole.OWNER,User.is_active.is_(True)).order_by(User.id)).all()
    drafted=[]
    if owners:
        owner=owners[0]
        for row in low:
            product=row["product"]; available=row["available_qty"]
            pending=db.scalars(select(ApprovalRequest).where(ApprovalRequest.store_id==store_id,ApprovalRequest.type=="PURCHASE_ORDER",ApprovalRequest.status=="PENDING")).all()
            if any(any(int(item.get("product_id",-1))==product.id for item in req.payload.get("items",[])) for req in pending): continue
            links=db.execute(select(SupplierProduct,Supplier).join(Supplier,Supplier.id==SupplierProduct.supplier_id).where(SupplierProduct.product_id==product.id,Supplier.store_id==store_id).order_by(SupplierProduct.price_paise,SupplierProduct.lead_time_days,Supplier.id)).all()
            if not links: continue
            link,supplier=links[0]
            target=max(product.min_stock*Decimal("2"),Decimal("1"))
            quantity=max(target-available,Decimal("0.001"))
            amount=int(quantity*link.price_paise)
            payload={"supplier_id":supplier.id,"supplier_name":supplier.name,"items":[{"product_id":product.id,"product_name":product.name,"quantity":str(quantity),"unit":product.unit,"unit_cost_paise":link.price_paise,"lead_time_days":link.lead_time_days}],"total_paise":amount,"simulated_delivery":True}
            approval=ApprovalRequest(store_id=store_id,type="PURCHASE_ORDER",payload=payload,status="PENDING",requested_by=owner.id,idempotency_key=f"watcher:{store_id}:{product.id}:{date.today().isoformat()}:{uuid4()}")
            db.add(approval); db.flush()
            db.add(AuditLog(store_id=store_id,actor_id=None,action="purchase_order_drafted",entity_type="approval_request",entity_id=str(approval.id),details={"product_id":product.id,"supplier_id":supplier.id,"total_paise":amount}))
            drafted.append({"approval_id":approval.id,"product":product.name,"supplier":supplier.name,"quantity":str(quantity),"status":"PENDING"})
    result={"low_stock":[{"product_id":r["product"].id,"product":r["product"].name,"available":str(r["available_qty"]),"minimum":str(r["product"].min_stock)} for r in low],"expiring":[{"product":r["product"].name,"batch":r["batch"].batch_no,"expiry_date":r["batch"].expiry_date.isoformat(),"qty":str(r["batch"].qty)} for r in expiring],"purchase_orders_drafted":drafted,"supplier_delivery":"Simulated; no supplier was contacted."}
    db.add(AgentRun(run_id=str(uuid4()),store_id=store_id,agent="Watcher Agent",task="scheduled_inventory_watch",status="DONE",input_payload={"trigger":"scheduler_or_run_now"},output_payload=result))
    db.commit()
    return result

def forecast(db:Session,store_id:int)->list[dict]:
    import numpy as np
    import pandas as pd
    from app.models import Sale, InventoryBatch
    since=datetime.now(timezone.utc)-timedelta(days=30)
    sales=db.scalars(select(Sale).where(Sale.store_id==store_id,Sale.sold_at>=since)).all()
    by_product={}
    for sale in sales: by_product.setdefault(sale.product_id,[]).append({"day":sale.sold_at.date(),"qty":float(sale.qty)})
    result=[]
    for product in db.scalars(select(Product).where(Product.store_id==store_id).order_by(Product.name)):
        series=pd.DataFrame(by_product.get(product.id,[]))
        if series.empty: avg=0.0; trend=0.0
        else:
            daily=series.groupby("day")["qty"].sum().reindex(pd.date_range(since,date.today(),freq="D").date,fill_value=0).astype(float).to_numpy()
            avg=float(np.mean(daily[-7:])); prior=float(np.mean(daily[-14:-7])); trend=avg-prior
        available=sum((b.qty for b in db.scalars(select(InventoryBatch).where(InventoryBatch.product_id==product.id,InventoryBatch.expiry_date.is_(None)| (InventoryBatch.expiry_date>=date.today())))),Decimal("0"))
        reorder=max(Decimal(str(round(avg*14,3)))+product.min_stock-available,Decimal("0"))
        stockout_days=None if avg<=0 else max(0,int(float(available)/avg))
        result.append({"product_id":product.id,"product":product.name,"daily_average":round(avg,3),"trend_per_day":round(trend,3),"available":str(available),"reorder_quantity":str(reorder),"estimated_stockout_days":stockout_days})
    return result
