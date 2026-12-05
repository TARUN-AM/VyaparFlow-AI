from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import require_owner
from app.db.session import get_db
from app.models import (
    AgentRun,
    AgentRunStep,
    ApprovalRequest,
    AuditLog,
    Category,
    Customer,
    Expense,
    InventoryBatch,
    Order,
    OrderItem,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    Quotation,
    Sale,
    StockMovement,
    Store,
    Supplier,
    SupplierProduct,
    User,
    WhatsAppMessage,
)

router = APIRouter(tags=["demo"])


@router.post("/demo/reset")
def reset_demo(db: Session = Depends(get_db), user: User = Depends(require_owner)):
    store = db.get(Store, user.store_id)
    if store is None or store.slug != "vyaparflow-demo":
        raise HTTPException(status_code=404, detail="Demo reset is only available for the seeded demo store")

    product_ids = select(Product.id).where(Product.store_id == store.id)
    supplier_ids = select(Supplier.id).where(Supplier.store_id == store.id)
    order_ids = select(Order.id).where(Order.store_id == store.id)
    purchase_order_ids = select(PurchaseOrder.id).where(PurchaseOrder.store_id == store.id)
    agent_run_ids = select(AgentRun.id).where(AgentRun.store_id == store.id)

    # Clear dependent records first. Keep the demo store and its owner accounts.
    db.execute(delete(WhatsAppMessage).where(WhatsAppMessage.store_id == store.id))
    db.execute(delete(AuditLog).where(AuditLog.store_id == store.id))
    db.execute(delete(AgentRunStep).where(AgentRunStep.agent_run_id.in_(agent_run_ids)))
    db.execute(delete(AgentRun).where(AgentRun.store_id == store.id))
    db.execute(delete(OrderItem).where(OrderItem.order_id.in_(order_ids)))
    db.execute(delete(Order).where(Order.store_id == store.id))
    db.execute(delete(Quotation).where(Quotation.store_id == store.id))
    db.execute(delete(PurchaseOrderItem).where(PurchaseOrderItem.purchase_order_id.in_(purchase_order_ids)))
    db.execute(delete(PurchaseOrder).where(PurchaseOrder.store_id == store.id))
    db.execute(delete(ApprovalRequest).where(ApprovalRequest.store_id == store.id))
    db.execute(delete(Sale).where(Sale.store_id == store.id))
    db.execute(delete(StockMovement).where(StockMovement.product_id.in_(product_ids)))
    db.execute(delete(InventoryBatch).where(InventoryBatch.product_id.in_(product_ids)))
    db.execute(delete(SupplierProduct).where(SupplierProduct.supplier_id.in_(supplier_ids)))
    db.execute(delete(SupplierProduct).where(SupplierProduct.product_id.in_(product_ids)))
    db.execute(delete(Expense).where(Expense.store_id == store.id))
    db.execute(delete(Customer).where(Customer.store_id == store.id))
    db.execute(delete(Supplier).where(Supplier.store_id == store.id))
    db.execute(delete(Product).where(Product.store_id == store.id))
    db.execute(delete(Category).where(Category.store_id == store.id))

    # Seed lookup uses the demo store's original name. Preserve its identity and
    # settings while restoring the known judge scenario and sample inventory.
    store.name = "VyaparFlow Demo Store"
    db.commit()

    from app.seed import seed

    seed()
    return {"message": "Demo data restored. Your owner account and sign-in remain unchanged."}
