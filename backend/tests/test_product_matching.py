from app.models import Product
from app.services.product_matching import match_product

def test_exact_alias_selects_one_store_product(db_session, inventory_records):
    result = match_product(db_session, inventory_records["store"].id, "oil a")
    assert result["status"] == "matched"
    assert result["candidates"][0]["product_id"] == inventory_records["primary"].id

def test_shared_alias_returns_all_ambiguous_candidates(db_session, inventory_records):
    alternative = inventory_records["alternative"]
    alternative.aliases = ["oil"]
    db_session.flush()
    result = match_product(db_session, inventory_records["store"].id, "oil")
    assert result["status"] == "ambiguous"
    assert {candidate["product_id"] for candidate in result["candidates"]} == {inventory_records["primary"].id, alternative.id}

def test_matching_never_returns_products_from_another_store(db_session, inventory_records):
    other = Product(store_id=999, name="Rice", aliases=["rice"], unit="kg", price_paise=100, gst_percent=0, min_stock=0)
    # The second store is created so the row obeys its foreign key.
    from app.models import Store
    store = Store(name="Other store")
    db_session.add(store)
    db_session.flush()
    other.store_id = store.id
    db_session.add(other)
    db_session.flush()
    result = match_product(db_session, inventory_records["store"].id, "rice")
    assert result["status"] == "unmatched"
