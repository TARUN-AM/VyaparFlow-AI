from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session
from app.models import InventoryBatch, Product, StockMovement

class ProductNotFound(Exception):
    pass

class InsufficientStock(Exception):
    def __init__(self, requested: Decimal, available: Decimal):
        self.requested = requested
        self.available = available
        super().__init__(f"Requested {requested}; only {available} is available")

def _validate_quantity(requested: Decimal) -> None:
    if requested <= 0:
        raise ValueError("Requested quantity must be greater than zero")
    if requested != requested.quantize(Decimal("0.001")):
        raise ValueError("Quantity may have at most three decimal places")

def _eligible_batches(db: Session, product_id: int, *, lock: bool = False) -> list[InventoryBatch]:
    today = date.today()
    query = (
        select(InventoryBatch)
        .where(
            InventoryBatch.product_id == product_id,
            InventoryBatch.qty > 0,
            or_(InventoryBatch.expiry_date.is_(None), InventoryBatch.expiry_date >= today),
        )
        .order_by(
            case((InventoryBatch.expiry_date.is_(None), 1), else_=0),
            InventoryBatch.expiry_date,
            InventoryBatch.purchase_date,
            InventoryBatch.id,
        )
    )
    if lock:
        query = query.with_for_update()
    return list(db.scalars(query))

def check_stock(db: Session, product_id: int, requested: Decimal) -> dict[str, Decimal]:
    _validate_quantity(requested)
    if db.get(Product, product_id) is None:
        raise ProductNotFound(f"Product {product_id} was not found")
    available = sum((batch.qty for batch in _eligible_batches(db, product_id)), Decimal("0"))
    return {"requested": requested, "available": available, "short_by": max(requested - available, Decimal("0"))}

def find_alternatives(db: Session, product_id: int, requested: Decimal) -> list[dict]:
    product = db.get(Product, product_id)
    if product is None:
        raise ProductNotFound(f"Product {product_id} was not found")
    candidates = db.scalars(
        select(Product)
        .where(
            Product.store_id == product.store_id,
            Product.id != product.id,
            Product.category_id == product.category_id,
            Product.unit == product.unit,
        )
        .order_by(Product.name)
    )
    alternatives = []
    for candidate in candidates:
        stock = check_stock(db, candidate.id, requested)
        if stock["short_by"] == 0:
            alternatives.append({"product_id": candidate.id, "name": candidate.name, "unit": candidate.unit, "available": stock["available"], "price_paise": candidate.price_paise})
    return alternatives

def deduct_fefo(
    db: Session,
    product_id: int,
    requested: Decimal,
    *,
    reason: str,
    ref_type: str | None = None,
    ref_id: str | None = None,
) -> list[dict[str, Decimal | str]]:
    _validate_quantity(requested)
    if db.get(Product, product_id) is None:
        raise ProductNotFound(f"Product {product_id} was not found")
    batches = _eligible_batches(db, product_id, lock=True)
    available = sum((batch.qty for batch in batches), Decimal("0"))
    if available < requested:
        raise InsufficientStock(requested, available)

    remaining = requested
    deductions = []
    for batch in batches:
        take = min(batch.qty, remaining)
        if take <= 0:
            continue
        batch.qty -= take
        db.add(StockMovement(product_id=product_id, delta=-take, reason=reason, ref_type=ref_type, ref_id=ref_id))
        deductions.append({"batch_no": batch.batch_no, "qty": take})
        remaining -= take
        if remaining == 0:
            break
    db.flush()
    return deductions

def inventory_snapshot(db: Session, store_id: int) -> list[dict]:
    today = date.today()
    available_qty = func.coalesce(
        func.sum(case((or_(InventoryBatch.expiry_date.is_(None), InventoryBatch.expiry_date >= today), InventoryBatch.qty), else_=0)),
        0,
    )
    total_qty = func.coalesce(func.sum(InventoryBatch.qty), 0)
    rows = db.execute(
        select(Product, available_qty.label("available_qty"), total_qty.label("total_qty"))
        .outerjoin(InventoryBatch, InventoryBatch.product_id == Product.id)
        .where(Product.store_id == store_id)
        .group_by(Product.id)
        .order_by(Product.name)
    ).all()
    return [
        {
            "product": product,
            "available_qty": Decimal(available or 0),
            "total_qty": Decimal(total or 0),
            "is_low_stock": Decimal(available or 0) <= product.min_stock,
        }
        for product, available, total in rows
    ]

def expiring_batches(db: Session, store_id: int, days: int = 7) -> list[dict]:
    if not 1 <= days <= 90:
        raise ValueError("Expiry window must be between 1 and 90 days")
    today = date.today()
    rows = db.execute(
        select(InventoryBatch, Product)
        .join(Product, Product.id == InventoryBatch.product_id)
        .where(
            Product.store_id == store_id,
            InventoryBatch.qty > 0,
            InventoryBatch.expiry_date >= today,
            InventoryBatch.expiry_date <= today + timedelta(days=days),
        )
        .order_by(InventoryBatch.expiry_date, Product.name, InventoryBatch.batch_no)
    ).all()
    return [{"batch": batch, "product": product} for batch, product in rows]
