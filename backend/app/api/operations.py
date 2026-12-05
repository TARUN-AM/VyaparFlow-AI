from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import ApprovalRequest, Customer, Order, OrderItem, Product, PurchaseOrder, PurchaseOrderItem, Quotation, Store, Supplier, SupplierProduct, User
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
        approval=db.get(ApprovalRequest,order.approval_id)
        quote=db.scalar(select(Quotation).where(Quotation.approval_id==order.approval_id))
        result.append({"id":order.id,"status":order.status,"subtotal_paise":order.subtotal_paise,"gst_paise":order.gst_paise,"total_paise":order.total_paise,"created_at":order.created_at.isoformat(),"invoice_number":f"VF-INV-{order.id:06d}","quote_no":quote.quote_no if quote else None,"bill_pdf_url":f"/orders/{order.id}/bill/pdf","items":[{"product":name,"quantity":str(item.quantity),"unit_price_paise":item.unit_price_paise,"gst_paise":item.gst_paise,"total_paise":item.total_paise} for item,name in items]})
    return result
@router.get("/purchase-orders")
def purchase_orders(db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    rows=db.scalars(select(PurchaseOrder).where(PurchaseOrder.store_id==user.store_id).order_by(PurchaseOrder.created_at.desc()).limit(100)).all();result=[]
    for po in rows:
        supplier=db.get(Supplier,po.supplier_id);items=db.execute(select(PurchaseOrderItem,Product.name).join(Product,Product.id==PurchaseOrderItem.product_id).where(PurchaseOrderItem.purchase_order_id==po.id)).all()
        result.append({"id":po.id,"supplier":supplier.name if supplier else "Unknown","status":po.status,"total_paise":po.total_paise,"created_at":po.created_at.isoformat(),"delivery":"Simulated; no supplier was contacted.","items":[{"product":name,"quantity":str(item.quantity),"unit_cost_paise":item.unit_cost_paise} for item,name in items]})
    return result


@router.get("/orders/{order_id}/bill/pdf")
def order_bill_pdf(order_id:int,db:Session=Depends(get_db),user:User=Depends(get_current_user)):
    order=db.scalar(select(Order).where(Order.id==order_id,Order.store_id==user.store_id))
    if order is None:
        raise HTTPException(status_code=404,detail="Order bill not found")
    rows=db.execute(select(OrderItem,Product).join(Product,Product.id==OrderItem.product_id).where(OrderItem.order_id==order.id).order_by(OrderItem.id)).all()
    store=db.get(Store,user.store_id)
    customer=db.get(Customer,order.customer_id) if order.customer_id else None
    output=BytesIO(); pdf=canvas.Canvas(output,pagesize=A4); width,height=A4
    invoice_no=f"VF-INV-{order.id:06d}"
    pdf.setTitle(f"Bill {invoice_no}"); pdf.setFont("Helvetica-Bold",18); pdf.drawString(48,height-52,"TAX INVOICE / BILL")
    pdf.setFont("Helvetica-Bold",11); pdf.drawString(48,height-76,(store.name if store else "VyaparFlow Store")[:58])
    pdf.setFont("Helvetica",9); pdf.drawString(48,height-95,f"Invoice: {invoice_no}    Order: VF-ORD-{order.id:06d}")
    pdf.drawString(48,height-110,f"Date: {order.created_at.date().isoformat()}    Customer: {(customer.name if customer else 'Walk-in customer')[:45]}")
    if customer and customer.phone: pdf.drawString(48,height-124,f"Phone: {customer.phone[:32]}")
    y=height-157; pdf.setFont("Helvetica-Bold",9)
    pdf.drawString(48,y,"Item");pdf.drawString(275,y,"Qty");pdf.drawRightString(375,y,"Unit price");pdf.drawRightString(455,y,"GST");pdf.drawRightString(width-48,y,"Amount")
    y-=17;pdf.setFont("Helvetica",9)
    for item,product in rows:
        if y<82:
            pdf.showPage();y=height-55;pdf.setFont("Helvetica",9)
        pdf.drawString(48,y,product.name[:34]);pdf.drawString(275,y,f"{item.quantity} {product.unit}")
        pdf.drawRightString(375,y,f"Rs. {item.unit_price_paise/100:.2f}");pdf.drawRightString(455,y,f"Rs. {item.gst_paise/100:.2f}")
        pdf.drawRightString(width-48,y,f"Rs. {item.total_paise/100:.2f}");y-=17
    if y<115: pdf.showPage();y=height-65
    y-=10;pdf.setFont("Helvetica",9);pdf.drawRightString(width-48,y,f"Subtotal: Rs. {order.subtotal_paise/100:.2f}")
    y-=16;pdf.drawRightString(width-48,y,f"GST total: Rs. {order.gst_paise/100:.2f}")
    y-=20;pdf.setFont("Helvetica-Bold",12);pdf.drawRightString(width-48,y,f"Bill total: Rs. {order.total_paise/100:.2f}")
    y-=32;pdf.setFont("Helvetica",8);pdf.drawString(48,y,"Payment status: Not recorded")
    pdf.save();output.seek(0)
    return StreamingResponse(output,media_type="application/pdf",headers={"Content-Disposition":f'attachment; filename="{invoice_no}.pdf"'})
