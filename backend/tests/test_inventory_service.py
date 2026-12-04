from datetime import timedelta
from decimal import Decimal
import pytest
from sqlalchemy import select
from app.models import InventoryBatch, StockMovement
from app.services.inventory import InsufficientStock, check_stock, deduct_fefo, expiring_batches, find_alternatives, inventory_snapshot

def test_stock_uses_unexpired_batches_and_reports_shortage(db_session, inventory_records):
    result = check_stock(db_session, inventory_records["primary"].id, Decimal("12"))
    assert result == {"requested": Decimal("12"), "available": Decimal("10"), "short_by": Decimal("2")}

def test_stock_quantities_are_limited_to_three_decimal_places(db_session, inventory_records):
    with pytest.raises(ValueError, match="three decimal places"):
        check_stock(db_session, inventory_records["primary"].id, Decimal("1.0001"))

def test_deduct_fefo_uses_earliest_expiry_first_and_writes_movements(db_session, inventory_records):
    result = deduct_fefo(db_session, inventory_records["primary"].id, Decimal("6"), reason="test sale", ref_type="test", ref_id="sale-1")
    assert result == [{"batch_no": "SOON", "qty": Decimal("2")}, {"batch_no": "LATER", "qty": Decimal("3")}, {"batch_no": "NO-EXPIRY", "qty": Decimal("1")}]
    db_session.commit()
    movements = db_session.scalars(select(StockMovement).order_by(StockMovement.id)).all()
    assert [movement.delta for movement in movements] == [Decimal("-2"), Decimal("-3"), Decimal("-1")]
    assert all(movement.reason == "test sale" for movement in movements)

def test_oversell_fails_without_partial_batch_changes(db_session, inventory_records):
    with pytest.raises(InsufficientStock):
        deduct_fefo(db_session, inventory_records["primary"].id, Decimal("11"), reason="test sale")
    batches = db_session.scalars(select(InventoryBatch).where(InventoryBatch.product_id == inventory_records["primary"].id)).all()
    assert {batch.batch_no: batch.qty for batch in batches}["SOON"] == Decimal("2")
    assert db_session.scalars(select(StockMovement)).all() == []

def test_alternatives_require_same_category_unit_and_sufficient_stock(db_session, inventory_records):
    result = find_alternatives(db_session, inventory_records["primary"].id, Decimal("5"))
    assert [item["name"] for item in result] == ["Oil B"]

def test_inventory_snapshot_and_expiry_alerts(db_session, inventory_records):
    snapshot = inventory_snapshot(db_session, inventory_records["store"].id)
    primary = next(row for row in snapshot if row["product"].id == inventory_records["primary"].id)
    assert primary["available_qty"] == Decimal("10")
    assert primary["total_qty"] == Decimal("30")
    alerts = expiring_batches(db_session, inventory_records["store"].id, 7)
    assert [row["batch"].batch_no for row in alerts] == ["SOON", "LATER"]
