"""Add public store slugs for customer storefront links."""
from alembic import op
import sqlalchemy as sa

revision = "0006_public_storefront"
down_revision = "0005_watcher"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column("stores", sa.Column("slug", sa.String(length=80), nullable=True))
    op.create_index("ix_stores_slug", "stores", ["slug"], unique=True)
    op.execute("UPDATE stores SET slug = 'vyaparflow-demo' WHERE name = 'VyaparFlow Demo Store' AND slug IS NULL")

def downgrade() -> None:
    op.drop_index("ix_stores_slug", table_name="stores")
    op.drop_column("stores", "slug")
