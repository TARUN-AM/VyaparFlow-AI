from io import BytesIO
from secrets import token_urlsafe
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import ApprovalRequest, Customer, Order, OrderItem, Product, Quotation, Store, User, UserRole
from app.services.approvals import ApprovalError, create_order_approval
from app.services.inventory import inventory_snapshot

router = APIRouter(prefix="/public", tags=["customer shop"])


class ShopOrderItem(BaseModel):
    product_id: int = Field(gt=0)
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)


class ShopOrderIn(BaseModel):
    customer_name: str = Field(min_length=1, max_length=160)
    phone: str = Field(min_length=7, max_length=32)
    preferred_language: str = Field(default="en", max_length=16)
    items: list[ShopOrderItem] = Field(min_length=1, max_length=30)


def get_store(db: Session, slug: str) -> Store:
    store = db.scalar(select(Store).where(Store.slug == slug))
    if store is None:
        raise HTTPException(status_code=404, detail="Shop not found")
    return store


@router.get("/stores/{slug}")
def public_catalog(slug: str, db: Session = Depends(get_db)):
    store = get_store(db, slug)
    stock = {row["product"].id: row["available_qty"] for row in inventory_snapshot(db, store.id)}
    products = db.scalars(select(Product).where(Product.store_id == store.id).order_by(Product.name)).all()
    return {
        "store": {"name": store.name, "slug": store.slug, "whatsapp_business_phone": store.whatsapp_business_phone},
        "products": [
            {
                "id": product.id,
                "name": product.name,
                "unit": product.unit,
                "price_paise": product.price_paise,
                "gst_percent": str(product.gst_percent),
                "available_qty": str(stock.get(product.id, Decimal("0"))),
            }
            for product in products
        ],
    }


@router.post("/stores/{slug}/orders", status_code=201)
def submit_customer_order(slug: str, payload: ShopOrderIn, db: Session = Depends(get_db)):
    store = get_store(db, slug)
    owner = db.scalar(
        select(User).where(User.store_id == store.id, User.role == UserRole.OWNER, User.is_active.is_(True)).order_by(User.id)
    )
    if owner is None:
        raise HTTPException(status_code=503, detail="This shop is not ready to accept orders")

    phone = payload.phone.strip()
    customer = db.scalar(select(Customer).where(Customer.store_id == store.id, Customer.phone == phone))
    if customer is None:
        customer = Customer(
            store_id=store.id,
            name=payload.customer_name.strip(),
            phone=phone,
            preferred_language=payload.preferred_language,
        )
        db.add(customer)
        db.flush()
    else:
        customer.name = payload.customer_name.strip()
        customer.preferred_language = payload.preferred_language

    request_key = "public-" + token_urlsafe(36)
    try:
        approval, quote = create_order_approval(
            db,
            user=owner,
            customer_id=customer.id,
            items=[{"product_id": item.product_id, "quantity": str(item.quantity)} for item in payload.items],
            idempotency_key=request_key,
        )
        approval.payload = {**approval.payload, "source": "customer_shop", "customer_name": customer.name, "customer_phone": customer.phone}
        quote.payload = approval.payload
        db.commit()
    except ApprovalError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {
        "request_token": request_key,
        "status": approval.status,
        "quote_no": quote.quote_no,
        "subtotal_paise": quote.subtotal_paise,
        "gst_paise": quote.gst_paise,
        "total_paise": quote.total_paise,
        "items": quote.payload["items"],
    }


def get_public_approval(db: Session, request_token: str) -> tuple[ApprovalRequest, Quotation]:
    approval = db.scalar(select(ApprovalRequest).where(ApprovalRequest.idempotency_key == request_token, ApprovalRequest.type == "ORDER"))
    if approval is None or not request_token.startswith("public-"):
        raise HTTPException(status_code=404, detail="Customer order not found")
    quote = db.scalar(select(Quotation).where(Quotation.approval_id == approval.id))
    if quote is None:
        raise HTTPException(status_code=404, detail="Quotation not found")
    return approval, quote


@router.get("/orders/{request_token}")
def public_order_status(request_token: str, db: Session = Depends(get_db)):
    approval, quote = get_public_approval(db, request_token)
    order = db.scalar(select(Order).where(Order.approval_id == approval.id))
    return {
        "store_name": db.get(Store, approval.store_id).name,
        "store_slug": db.get(Store, approval.store_id).slug,
        "customer_name": approval.payload.get("customer_name", "Customer"),
        "status": approval.status,
        "execution_status": approval.execution_status,
        "failure_reason": approval.failure_reason,
        "quote_no": quote.quote_no,
        "order_id": order.id if order else None,
        "invoice_number": f"VF-INV-{order.id:06d}" if order else None,
        "total_paise": quote.total_paise,
        "items": quote.payload["items"],
        "payment_status": "Not recorded",
    }


@router.get("/orders/{request_token}/quotation.pdf")
def public_quotation_pdf(request_token: str, db: Session = Depends(get_db)):
    approval, quote = get_public_approval(db, request_token)
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4)
    width, height = A4
    pdf.setTitle(f"Quotation {quote.quote_no}")
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(48, height - 56, "CUSTOMER QUOTATION")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(48, height - 78, f"{db.get(Store, approval.store_id).name}    Quote: {quote.quote_no}")
    pdf.drawString(48, height - 94, f"Customer: {approval.payload.get('customer_name', 'Customer')}    Phone: {approval.payload.get('customer_phone', '')}")
    y = height - 130
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(48, y, "Product")
    pdf.drawString(285, y, "Qty")
    pdf.drawRightString(390, y, "Price")
    pdf.drawRightString(width - 48, y, "Amount")
    y -= 18
    pdf.setFont("Helvetica", 9)
    for item in quote.payload["items"]:
        if y < 90:
            pdf.showPage()
            y = height - 55
            pdf.setFont("Helvetica", 9)
        pdf.drawString(48, y, str(item["product_name"])[:38])
        pdf.drawString(285, y, f"{item['quantity']} {item['unit']}")
        pdf.drawRightString(390, y, f"Rs. {item['unit_price_paise'] / 100:.2f}")
        pdf.drawRightString(width - 48, y, f"Rs. {item['total_paise'] / 100:.2f}")
        y -= 18
    y -= 10
    pdf.setFont("Helvetica", 9)
    pdf.drawRightString(width - 48, y, f"Subtotal: Rs. {quote.subtotal_paise / 100:.2f}")
    y -= 16
    pdf.drawRightString(width - 48, y, f"GST: Rs. {quote.gst_paise / 100:.2f}")
    y -= 20
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawRightString(width - 48, y, f"Total: Rs. {quote.total_paise / 100:.2f}")
    pdf.save()
    output.seek(0)
    return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{quote.quote_no}.pdf"'})


@router.get("/orders/{request_token}/bill.pdf")
def public_bill_pdf(request_token: str, db: Session = Depends(get_db)):
    approval, _ = get_public_approval(db, request_token)
    order = db.scalar(select(Order).where(Order.approval_id == approval.id))
    if order is None:
        raise HTTPException(status_code=409, detail="The owner has not approved this order yet")
    rows = db.execute(select(OrderItem, Product).join(Product, Product.id == OrderItem.product_id).where(OrderItem.order_id == order.id).order_by(OrderItem.id)).all()
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4)
    width, height = A4
    invoice = f"VF-INV-{order.id:06d}"
    pdf.setTitle(f"Bill {invoice}")
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(48, height - 56, "TAX INVOICE / BILL")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(48, height - 78, f"{db.get(Store, approval.store_id).name}    Invoice: {invoice}")
    pdf.drawString(48, height - 94, f"Customer: {approval.payload.get('customer_name', 'Customer')}    Phone: {approval.payload.get('customer_phone', '')}")
    y = height - 130
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(48, y, "Product")
    pdf.drawString(280, y, "Qty")
    pdf.drawRightString(390, y, "GST")
    pdf.drawRightString(width - 48, y, "Amount")
    y -= 18
    pdf.setFont("Helvetica", 9)
    for item, product in rows:
        if y < 90:
            pdf.showPage()
            y = height - 55
            pdf.setFont("Helvetica", 9)
        pdf.drawString(48, y, product.name[:38])
        pdf.drawString(280, y, f"{item.quantity} {product.unit}")
        pdf.drawRightString(390, y, f"Rs. {item.gst_paise / 100:.2f}")
        pdf.drawRightString(width - 48, y, f"Rs. {item.total_paise / 100:.2f}")
        y -= 18
    y -= 10
    pdf.drawRightString(width - 48, y, f"Subtotal: Rs. {order.subtotal_paise / 100:.2f}")
    y -= 16
    pdf.drawRightString(width - 48, y, f"GST: Rs. {order.gst_paise / 100:.2f}")
    y -= 20
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawRightString(width - 48, y, f"Bill total: Rs. {order.total_paise / 100:.2f}")
    y -= 24
    pdf.setFont("Helvetica", 8)
    pdf.drawString(48, y, "Payment status: Not recorded")
    pdf.save()
    output.seek(0)
    return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{invoice}.pdf"'})

