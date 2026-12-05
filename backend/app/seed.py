from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import os
from sqlalchemy import select
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import Category, Customer, InventoryBatch, Product, Sale, Store, Supplier, SupplierProduct, User, UserRole

def seed() -> None:
    today = date.today()
    with SessionLocal.begin() as db:
        store = db.scalar(select(Store).where(Store.name == "VyaparFlow Demo Store"))
        if store is None:
            store = Store(name="VyaparFlow Demo Store", slug="vyaparflow-demo")
            db.add(store)
            db.flush()
        elif not store.slug:
            store.slug = "vyaparflow-demo"
        demo_users = (
            ("owner@vyaparflow.local", "Demo Owner", UserRole.OWNER, os.getenv("DEMO_OWNER_PASSWORD", "ChangeMe123!")),
            ("staff@vyaparflow.local", "Demo Staff", UserRole.STAFF, os.getenv("DEMO_STAFF_PASSWORD", "ChangeMe123!")),
        )
        for email, name, role, password in demo_users:
            if db.scalar(select(User).where(User.email == email)) is None:
                db.add(User(store_id=store.id, email=email, full_name=name, password_hash=hash_password(password), role=role))
        category = db.scalar(select(Category).where(Category.store_id == store.id, Category.name == "Groceries"))
        if category is None:
            category = Category(store_id=store.id, name="Groceries")
            db.add(category)
            db.flush()

        product_specs = [
            ("Sona Masoori Rice", ["rice", "akki", "chawal", "ಅಕ್ಕಿ", "चावल"], "kg", 16000, Decimal("5"), Decimal("5"), [("OPENING-001", Decimal("50"), 90)]),
            ("Sunflower Oil Brand A", ["oil", "enne", "tel", "ಎಣ್ಣೆ", "तेल"], "L", 115000, Decimal("5"), Decimal("8"), [("OPENING-001", Decimal("3"), 60)]),
            ("Sunflower Oil Brand B", ["oil brand b"], "L", 116500, Decimal("5"), Decimal("5"), [("OPENING-001", Decimal("6"), 60)]),
            ("Sugar", ["sugar", "cheeni", "शक्कर", "चीनी", "ಸಕ್ಕರೆ"], "kg", 4500, Decimal("5"), Decimal("10"), [("OPENING-001", Decimal("20"), 45)]),
            ("Toor Dal", ["dal", "toor dal", "ತೊಗರಿ ಬೇಳೆ", "अरहर दाल", "तूर दाल"], "kg", 12000, Decimal("5"), Decimal("15"), [("OPENING-001", Decimal("12"), 60)]),
            ("Milk packets", ["milk", "doodh", "haalu", "ಹಾಲು", "दूध"], "pack", 3000, Decimal("5"), Decimal("20"), [("MILK-EXP-02", Decimal("10"), 2), ("MILK-EXP-10", Decimal("12"), 10)]),
            ("Biscuits", ["biscuit", "biscuits", "ಬಿಸ್ಕಟ್", "बिस्कुट"], "pack", 1000, Decimal("5"), Decimal("10"), [("BISCUIT-EXP-03", Decimal("18"), 3)]),
        ]
        products: dict[str, Product] = {}
        for name, aliases, unit, price, gst, minimum, batches in product_specs:
            product = db.scalar(select(Product).where(Product.store_id == store.id, Product.name == name))
            if product is None:
                product = Product(store_id=store.id, category_id=category.id, name=name, aliases=aliases, unit=unit, price_paise=price, gst_percent=gst, min_stock=minimum)
                db.add(product)
                db.flush()
            elif product.aliases != aliases:
                product.aliases = aliases
            products[name] = product
            for batch_no, qty, expiry_days in batches:
                if db.scalar(select(InventoryBatch).where(InventoryBatch.product_id == product.id, InventoryBatch.batch_no == batch_no)) is None:
                    db.add(InventoryBatch(product_id=product.id, batch_no=batch_no, qty=qty, purchase_date=today - timedelta(days=30), expiry_date=today + timedelta(days=expiry_days)))

        supplier_specs = [
            ("Mysuru Wholesale Foods", {"Sona Masoori Rice": (15400, 2), "Sunflower Oil Brand A": (111000, 3), "Toor Dal": (11600, 2)}),
            ("Bengaluru Grocery Supply", {"Sona Masoori Rice": (15800, 1), "Sunflower Oil Brand A": (113000, 1), "Toor Dal": (11900, 1)}),
        ]
        for supplier_name, items in supplier_specs:
            supplier = db.scalar(select(Supplier).where(Supplier.store_id == store.id, Supplier.name == supplier_name))
            if supplier is None:
                supplier = Supplier(store_id=store.id, name=supplier_name)
                db.add(supplier)
                db.flush()
            for product_name, (price, lead_days) in items.items():
                if db.scalar(select(SupplierProduct).where(SupplierProduct.supplier_id == supplier.id, SupplierProduct.product_id == products[product_name].id)) is None:
                    db.add(SupplierProduct(supplier_id=supplier.id, product_id=products[product_name].id, price_paise=price, lead_time_days=lead_days))

        for name, phone, language in (("Ravi Stores", "+919900000101", "kn"), ("Lakshmi Mart", "+919900000102", "hi")):
            if db.scalar(select(Customer).where(Customer.store_id == store.id, Customer.name == name)) is None:
                db.add(Customer(store_id=store.id, name=name, phone=phone, preferred_language=language))

        rice = products["Sona Masoori Rice"]
        for day in range(30):
            sold_date = today - timedelta(days=29 - day)
            for slot, qty in ((0, Decimal(4 + (day % 4))), (1, Decimal(2 + (day % 3)))):
                reference = f"DEMO-{sold_date:%Y%m%d}-{slot}"
                if db.scalar(select(Sale).where(Sale.reference == reference)) is None:
                    total = int(qty * rice.price_paise)
                    db.add(Sale(store_id=store.id, product_id=rice.id, reference=reference, qty=qty, unit_price_paise=rice.price_paise, total_paise=total, sold_at=datetime.combine(sold_date, time(10 + slot * 5), tzinfo=timezone.utc)))

if __name__ == "__main__":
    seed()
    print("VyaparFlow demo seed is ready.")
