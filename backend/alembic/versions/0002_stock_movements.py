"""Add inventory stock movement ledger.

Revision ID: 0002_stock_movements
Revises: 0001_foundation
Create Date: 2026-12-04
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_stock_movements"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_unique_constraint("uq_product_store_name", "products", ["store_id", "name"])
    op.create_table(
        "stock_movements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("product_id", sa.Integer(), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("delta", sa.Numeric(12, 3), nullable=False),
        sa.Column("reason", sa.String(160), nullable=False),
        sa.Column("ref_type", sa.String(40)),
        sa.Column("ref_id", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("delta != 0", name="ck_stock_movement_nonzero"),
    )
    op.create_index("ix_stock_movements_product_id", "stock_movements", ["product_id"])
    op.create_index("ix_stock_movements_created_at", "stock_movements", ["created_at"])

def downgrade() -> None:
    op.drop_index("ix_stock_movements_created_at", table_name="stock_movements")
    op.drop_index("ix_stock_movements_product_id", table_name="stock_movements")
    op.drop_table("stock_movements")
    op.drop_constraint("uq_product_store_name", "products", type_="unique")
