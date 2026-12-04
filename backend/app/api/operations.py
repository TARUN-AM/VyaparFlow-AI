from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Customer, Order, OrderItem, Product, PurchaseOrder, PurchaseOrderItem, Supplier, SupplierProduct, User
router=APIRouter(tags=["operations"])
class CustomerIn(BaseModel):
    name:str=Field(min_length=1,max_length=160)
    phone:str|None=Field(default=None,max_length=32)
    preferred_language:str=Field(default="en",max_length=16)
@router.get("/customers")
def customers(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    return [{"id":c.id,"name":c.name,"phone":c.phone,"preferred_language":c.preferred_language} for c in db.scalars(select(Customer).where(Customer.store_id==user.store_id).order_by(Customer.name)).all()]
@router.post("/customers",status_code=201)
def add_customer(payload:CustomerIn,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    customer=Customer(store_id=user.store_id,**payload.model_dump());db.add(customer);db.flush();return {"id":customer.id,**payload.model_dump()}
@router.get("/suppliers")
def suppliers(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    rows=db.scalars(select(Supplier).where(Supplier.store_id==user.store_id).order_by(Supplier.name)).all();result=[]
    for supplier in rows:
        products=db.execute(select(SupplierProduct,Product).join(Product,Product.id==SupplierProduct.product_id).where(SupplierProduct.supplier_id==supplier.id).order_by(Product.name)).all()
        result.append({"id":supplier.id,"name":supplier.name,"phone":supplier.phone,"products":[{"product_id":p.id,"product":p.name,"unit":p.unit,"price_paise":sp.price_paise,"lead_time_days":sp.lead_time_days} for sp,p in products]})
    return result
@router.get("/orders")
def orders(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    rows=db.scalars(select(Order).where(Order.store_id==user.store_id).order_by(Order.created_at.desc()).limit(100)).all();result=[]
    for order in rows:
        items=db.execute(select(OrderItem,Product.name).join(Product,Product.id==OrderItem.product_id).where(OrderItem.order_id==order.id)).all()
        result.append({"id":order.id,"status":order.status,"subtotal_paise":order.subtotal_paise,"gst_paise":order.gst_paise,"total_paise":order.total_paise,"created_at":order.created_at.isoformat(),"items":[{"product":name,"quantity":str(item.quantity),"unit_price_paise":item.unit_price_paise,"total_paise":item.total_paise} for item,name in items]})
    return result
@router.get("/purchase-orders")
def purchase_orders(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    rows=db.scalars(select(PurchaseOrder).where(PurchaseOrder.store_id==user.store_id).order_by(PurchaseOrder.created_at.desc()).limit(100)).all();result=[]
    for po in rows:
        supplier=db.get(Supplier,po.supplier_id);items=db.execute(select(PurchaseOrderItem,Product.name).join(Product,Product.id==PurchaseOrderItem.product_id).where(PurchaseOrderItem.purchase_order_id==po.id)).all()
        result.append({"id":po.id,"supplier":supplier.name if supplier else "Unknown","status":po.status,"total_paise":po.total_paise,"created_at":po.created_at.isoformat(),"delivery":"Simulated; no supplier was contacted.","items":[{"product":name,"quantity":str(item.quantity),"unit_cost_paise":item.unit_cost_paise} for item,name in items]})
    return result
