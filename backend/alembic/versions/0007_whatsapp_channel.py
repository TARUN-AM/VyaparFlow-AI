"""Add store WhatsApp channel configuration and inbound message log."""
from alembic import op
import sqlalchemy as sa

revision = "0007_whatsapp_channel"
down_revision = "0006_public_storefront"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("stores", sa.Column("whatsapp_phone_number_id", sa.String(length=80), nullable=True))
    op.add_column("stores", sa.Column("whatsapp_business_phone", sa.String(length=32), nullable=True))
    op.add_column("stores", sa.Column("whatsapp_owner_phone", sa.String(length=32), nullable=True))
    op.create_index("ix_stores_whatsapp_phone_number_id", "stores", ["whatsapp_phone_number_id"], unique=True)
    op.create_table(
        "whatsapp_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("store_id", sa.Integer(), sa.ForeignKey("stores.id", ondelete="CASCADE"), nullable=False),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="SET NULL")),
        sa.Column("message_id", sa.String(length=180), nullable=False, unique=True),
        sa.Column("sender_phone", sa.String(length=32), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="RECEIVED"),
        sa.Column("order_approval_id", sa.Integer(), sa.ForeignKey("approval_requests.id", ondelete="SET NULL")),
        sa.Column("error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_whatsapp_messages_store_id", "whatsapp_messages", ["store_id"])
    op.create_index("ix_whatsapp_messages_created_at", "whatsapp_messages", ["created_at"])

def downgrade() -> None:
    op.drop_index("ix_whatsapp_messages_created_at", table_name="whatsapp_messages")
    op.drop_index("ix_whatsapp_messages_store_id", table_name="whatsapp_messages")
    op.drop_table("whatsapp_messages")
    op.drop_index("ix_stores_whatsapp_phone_number_id", table_name="stores")
    op.drop_column("stores", "whatsapp_owner_phone")
    op.drop_column("stores", "whatsapp_business_phone")
    op.drop_column("stores", "whatsapp_phone_number_id")
