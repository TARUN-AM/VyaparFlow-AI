"""Add recovery, quotations, orders, approvals and audit ledger."""
from alembic import op
from app.db.base import Base
from app.models import ApprovalRequest, Order, OrderItem, Quotation, AuditLog

revision = "0004_approvals"
down_revision = "0003_agent_runs"
branch_labels = None
depends_on = None
TABLES = [AuditLog.__table__, Quotation.__table__, OrderItem.__table__, Order.__table__, ApprovalRequest.__table__]

def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind(), tables=TABLES)

def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind(), tables=list(reversed(TABLES)))
