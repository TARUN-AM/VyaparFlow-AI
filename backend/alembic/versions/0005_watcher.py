"""Add purchase order and expense tables."""
from alembic import op
from app.db.base import Base
from app.models import PurchaseOrder, PurchaseOrderItem, Expense
revision="0005_watcher"
down_revision="0004_approvals"
branch_labels=None
depends_on=None
TABLES=[PurchaseOrder.__table__,PurchaseOrderItem.__table__,Expense.__table__]
def upgrade(): Base.metadata.create_all(bind=op.get_bind(),tables=TABLES)
def downgrade(): Base.metadata.drop_all(bind=op.get_bind(),tables=TABLES)
