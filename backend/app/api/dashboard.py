from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models import Product, Sale, Store, User
from app.services.inventory import expiring_batches, inventory_snapshot

router = APIRouter(tags=["dashboard"])

@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    store = db.get(Store, user.store_id)
    store_timezone = ZoneInfo(store.timezone if store else "Asia/Kolkata")
    today = datetime.now(timezone.utc).astimezone(store_timezone).date()
    first_day = today - timedelta(days=6)
    start_utc = datetime.combine(first_day, time.min, store_timezone).astimezone(timezone.utc)
    end_utc = datetime.combine(today + timedelta(days=1), time.min, store_timezone).astimezone(timezone.utc)
    sales = db.scalars(
        select(Sale)
        .where(Sale.store_id == user.store_id, Sale.sold_at >= start_utc, Sale.sold_at < end_utc)
        .order_by(Sale.sold_at.desc())
    ).all()
    product_names = {product.id: product.name for product in db.scalars(select(Product).where(Product.store_id == user.store_id)).all()}

    daily_totals = {first_day + timedelta(days=offset): 0 for offset in range(7)}
    for sale in sales:
        sold_at = sale.sold_at
        if sold_at.tzinfo is None:
            sold_at = sold_at.replace(tzinfo=timezone.utc)
        local_date = sold_at.astimezone(store_timezone).date()
        if local_date in daily_totals:
            daily_totals[local_date] += sale.total_paise
    today_sales = 0
    for sale in sales:
        sold_at = sale.sold_at
        if sold_at.tzinfo is None:
            sold_at = sold_at.replace(tzinfo=timezone.utc)
        if sold_at.astimezone(store_timezone).date() == today:
            today_sales += sale.total_paise

    inventory = inventory_snapshot(db, user.store_id)
    low_stock = [row for row in inventory if row["is_low_stock"]]
    expiring = expiring_batches(db, user.store_id, days=7)
    inventory_value = sum(int(row["total_qty"] * row["product"].price_paise) for row in inventory)
    attention = [
        {"kind": "low_stock", "product_id": row["product"].id, "product_name": row["product"].name, "qty": str(row["available_qty"]), "unit": row["product"].unit, "detail": f"Minimum {row['product'].min_stock} {row['product'].unit}"}
        for row in low_stock
    ] + [
        {"kind": "expiring", "product_id": row["product"].id, "product_name": row["product"].name, "qty": str(row["batch"].qty), "unit": row["product"].unit, "detail": f"Batch {row['batch'].batch_no} expires {row['batch'].expiry_date.isoformat()}"}
        for row in expiring
    ]
    recent_sales = [
        {"id": sale.id, "reference": sale.reference, "product_name": product_names.get(sale.product_id, "Product"), "qty": str(sale.qty), "total_paise": sale.total_paise, "sold_at": sale.sold_at.isoformat()}
        for sale in sales[:8]
    ]
    return {
        "summary": {
            "sales_today_paise": today_sales,
            "active_products": len(inventory),
            "low_stock_count": len(low_stock),
            "expiring_soon_count": len(expiring),
            "inventory_value_paise": inventory_value,
            "sales_7d_paise": sum(daily_totals.values()),
        },
        "weekly_sales": [{"date": day.isoformat(), "total_paise": total} for day, total in daily_totals.items()],
        "attention": attention[:10],
        "recent_sales": recent_sales,
        "llm_provider": settings.llm_provider,
        "llm_status": "Offline parser (no LLM key)" if settings.llm_provider == "offline" else f"LLM provider: {settings.llm_provider}",
    }
