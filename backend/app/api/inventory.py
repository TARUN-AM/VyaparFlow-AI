from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, require_owner
from app.db.session import get_db
from app.models import Category, InventoryBatch, Product, StockMovement, User
from app.services.inventory import check_stock, expiring_batches, find_alternatives, inventory_snapshot

router = APIRouter(tags=["inventory"])

class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    aliases: list[str] = Field(default_factory=list, max_length=30)
    unit: str = Field(min_length=1, max_length=32)
    price_paise: int = Field(ge=0)
    gst_percent: Decimal = Field(ge=0, le=100)
    min_stock: Decimal = Field(ge=0)
    category_id: int | None = None

class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=180)
    aliases: list[str] | None = Field(default=None, max_length=30)
    unit: str | None = Field(default=None, min_length=1, max_length=32)
    price_paise: int | None = Field(default=None, ge=0)
    gst_percent: Decimal | None = Field(default=None, ge=0, le=100)
    min_stock: Decimal | None = Field(default=None, ge=0)
    category_id: int | None = None

class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    aliases: list[str]
    unit: str
    price_paise: int
    gst_percent: Decimal
    min_stock: Decimal
    category_id: int | None

class InventoryItemOut(ProductOut):
    available_qty: Decimal
    total_qty: Decimal
    is_low_stock: bool

class BatchOut(BaseModel):
    id: int
    product_id: int
    product_name: str
    batch_no: str
    qty: Decimal
    purchase_date: date
    expiry_date: date | None

class MovementOut(BaseModel):
    id: int
    product_id: int
    product_name: str
    delta: Decimal
    reason: str
    ref_type: str | None
    ref_id: str | None
    created_at: str

@router.get("/products", response_model=list[ProductOut])
def list_products(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(select(Product).where(Product.store_id == user.store_id).order_by(Product.name)).all()

@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db), user: User = Depends(require_owner)):
    if db.scalar(select(Product.id).where(Product.store_id == user.store_id, Product.name == payload.name)) is not None:
        raise HTTPException(status_code=409, detail="A product with this name already exists")
    if payload.category_id is not None:
        category = db.get(Category, payload.category_id)
        if category is None or category.store_id != user.store_id:
            raise HTTPException(status_code=422, detail="Category not found")
    product = Product(store_id=user.store_id, **payload.model_dump())
    db.add(product)
    db.flush()
    return product

@router.patch("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db), user: User = Depends(require_owner)):
    product = db.scalar(select(Product).where(Product.id == product_id, Product.store_id == user.store_id))
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates and db.scalar(select(Product.id).where(Product.store_id == user.store_id, Product.name == updates["name"], Product.id != product_id)) is not None:
        raise HTTPException(status_code=409, detail="A product with this name already exists")
    if updates.get("category_id") is not None:
        category = db.get(Category, updates["category_id"])
        if category is None or category.store_id != user.store_id:
            raise HTTPException(status_code=422, detail="Category not found")
    for key, value in updates.items():
        setattr(product, key, value)
    db.flush()
    return product

@router.get("/inventory", response_model=list[InventoryItemOut])
def list_inventory(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [
        {**row["product"].__dict__, "available_qty": row["available_qty"], "total_qty": row["total_qty"], "is_low_stock": row["is_low_stock"]}
        for row in inventory_snapshot(db, user.store_id)
    ]

@router.get("/inventory/batches", response_model=list[BatchOut])
def list_batches(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.execute(
        select(InventoryBatch, Product.name)
        .join(Product, Product.id == InventoryBatch.product_id)
        .where(Product.store_id == user.store_id)
        .order_by(Product.name, InventoryBatch.expiry_date, InventoryBatch.purchase_date)
    ).all()
    return [{**batch.__dict__, "product_name": name} for batch, name in rows]

@router.get("/inventory/low-stock", response_model=list[InventoryItemOut])
def low_stock(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [
        {**row["product"].__dict__, "available_qty": row["available_qty"], "total_qty": row["total_qty"], "is_low_stock": True}
        for row in inventory_snapshot(db, user.store_id) if row["is_low_stock"]
    ]

@router.get("/inventory/expiring", response_model=list[BatchOut])
def expiring(db: Session = Depends(get_db), user: User = Depends(get_current_user), days: int = Query(default=7, ge=1, le=90)):
    return [{**row["batch"].__dict__, "product_name": row["product"].name} for row in expiring_batches(db, user.store_id, days)]

@router.get("/inventory/movements", response_model=list[MovementOut])
def movements(db: Session = Depends(get_db), user: User = Depends(get_current_user), limit: int = Query(default=50, ge=1, le=200)):
    rows = db.execute(
        select(StockMovement, Product.name)
        .join(Product, Product.id == StockMovement.product_id)
        .where(Product.store_id == user.store_id)
        .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        .limit(limit)
    ).all()
    return [{**movement.__dict__, "product_name": name, "created_at": movement.created_at.isoformat()} for movement, name in rows]

@router.get("/inventory/{product_id}/stock-check")
def stock_check(product_id: int, qty: Decimal = Query(gt=0, decimal_places=3), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    product = db.scalar(select(Product).where(Product.id == product_id, Product.store_id == user.store_id))
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    result = check_stock(db, product_id, qty)
    return {"product_id": product_id, "product_name": product.name, "unit": product.unit, **{key: str(value) for key, value in result.items()}}

@router.get("/inventory/{product_id}/alternatives")
def product_alternatives(product_id: int, qty: Decimal = Query(gt=0, decimal_places=3), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    product = db.scalar(select(Product).where(Product.id == product_id, Product.store_id == user.store_id))
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return find_alternatives(db, product_id, qty)
