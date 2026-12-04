"""Initial foundation schema.

Revision ID: 0001_foundation
Revises:
Create Date: 2026-12-04
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_foundation"
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    role = sa.Enum("OWNER", "STAFF", name="user_role")
    role.create(op.get_bind(), checkfirst=True)
    op.create_table("stores", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(160), nullable=False), sa.Column("timezone", sa.String(64), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("users", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("store_id", sa.Integer(), sa.ForeignKey("stores.id", ondelete="CASCADE"), nullable=False), sa.Column("email", sa.String(320), nullable=False), sa.Column("full_name", sa.String(160), nullable=False), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("role", role, nullable=False), sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.UniqueConstraint("email", name="uq_users_email"))
    op.create_index("ix_users_store_id", "users", ["store_id"])
    op.create_index("ix_users_email", "users", ["email"])
    op.create_table("categories", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("store_id", sa.Integer(), sa.ForeignKey("stores.id", ondelete="CASCADE"), nullable=False), sa.Column("name", sa.String(100), nullable=False), sa.UniqueConstraint("store_id", "name", name="uq_category_store_name"))
    op.create_index("ix_categories_store_id", "categories", ["store_id"])
    op.create_table("products", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("store_id", sa.Integer(), sa.ForeignKey("stores.id", ondelete="CASCADE"), nullable=False), sa.Column("category_id", sa.Integer(), sa.ForeignKey("categories.id", ondelete="SET NULL")), sa.Column("name", sa.String(180), nullable=False), sa.Column("aliases", postgresql.ARRAY(sa.String()), nullable=False), sa.Column("unit", sa.String(32), nullable=False), sa.Column("price_paise", sa.Integer(), nullable=False), sa.Column("gst_percent", sa.Numeric(5, 2), nullable=False), sa.Column("min_stock", sa.Numeric(12, 3), nullable=False), sa.CheckConstraint("price_paise >= 0", name="ck_product_price_nonnegative"), sa.CheckConstraint("gst_percent >= 0", name="ck_product_gst_nonnegative"), sa.CheckConstraint("min_stock >= 0", name="ck_product_min_stock_nonnegative"))
    op.create_index("ix_products_store_id", "products", ["store_id"])
    op.create_table("inventory_batches", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("product_id", sa.Integer(), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False), sa.Column("batch_no", sa.String(80), nullable=False), sa.Column("qty", sa.Numeric(12, 3), nullable=False), sa.Column("purchase_date", sa.Date(), nullable=False), sa.Column("expiry_date", sa.Date()), sa.CheckConstraint("qty >= 0", name="ck_inventory_batch_qty_nonnegative"), sa.UniqueConstraint("product_id", "batch_no", name="uq_batch_product_number"))
    op.create_index("ix_inventory_batches_product_id", "inventory_batches", ["product_id"])
    op.create_table("customers", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("store_id", sa.Integer(), sa.ForeignKey("stores.id", ondelete="CASCADE"), nullable=False), sa.Column("name", sa.String(160), nullable=False), sa.Column("phone", sa.String(32)), sa.Column("preferred_language", sa.String(16), nullable=False))
    op.create_index("ix_customers_store_id", "customers", ["store_id"])
    op.create_table("suppliers", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("store_id", sa.Integer(), sa.ForeignKey("stores.id", ondelete="CASCADE"), nullable=False), sa.Column("name", sa.String(160), nullable=False), sa.Column("phone", sa.String(32)), sa.UniqueConstraint("store_id", "name", name="uq_supplier_store_name"))
    op.create_index("ix_suppliers_store_id", "suppliers", ["store_id"])
    op.create_table("supplier_products", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("supplier_id", sa.Integer(), sa.ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False), sa.Column("product_id", sa.Integer(), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False), sa.Column("price_paise", sa.Integer(), nullable=False), sa.Column("lead_time_days", sa.Integer(), nullable=False), sa.CheckConstraint("price_paise >= 0", name="ck_supplier_product_price_nonnegative"), sa.CheckConstraint("lead_time_days >= 0", name="ck_supplier_product_lead_nonnegative"), sa.UniqueConstraint("supplier_id", "product_id", name="uq_supplier_product"))
    op.create_index("ix_supplier_products_supplier_id", "supplier_products", ["supplier_id"])
    op.create_index("ix_supplier_products_product_id", "supplier_products", ["product_id"])
    op.create_table("sales", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("store_id", sa.Integer(), sa.ForeignKey("stores.id", ondelete="CASCADE"), nullable=False), sa.Column("product_id", sa.Integer(), sa.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False), sa.Column("reference", sa.String(100), nullable=False), sa.Column("qty", sa.Numeric(12, 3), nullable=False), sa.Column("unit_price_paise", sa.Integer(), nullable=False), sa.Column("total_paise", sa.Integer(), nullable=False), sa.Column("sold_at", sa.DateTime(timezone=True), nullable=False), sa.CheckConstraint("qty > 0", name="ck_sale_qty_positive"), sa.CheckConstraint("unit_price_paise >= 0", name="ck_sale_unit_price_nonnegative"), sa.CheckConstraint("total_paise >= 0", name="ck_sale_total_nonnegative"), sa.UniqueConstraint("reference", name="uq_sales_reference"))
    op.create_index("ix_sales_store_id", "sales", ["store_id"])
    op.create_index("ix_sales_product_id", "sales", ["product_id"])
    op.create_index("ix_sales_sold_at", "sales", ["sold_at"])

def downgrade() -> None:
    op.drop_index("ix_sales_sold_at", table_name="sales")
    op.drop_index("ix_sales_product_id", table_name="sales")
    op.drop_index("ix_sales_store_id", table_name="sales")
    op.drop_table("sales")
    op.drop_index("ix_supplier_products_product_id", table_name="supplier_products")
    op.drop_index("ix_supplier_products_supplier_id", table_name="supplier_products")
    op.drop_table("supplier_products")
    op.drop_index("ix_suppliers_store_id", table_name="suppliers")
    op.drop_table("suppliers")
    op.drop_index("ix_customers_store_id", table_name="customers")
    op.drop_table("customers")
    op.drop_index("ix_inventory_batches_product_id", table_name="inventory_batches")
    op.drop_table("inventory_batches")
    op.drop_index("ix_products_store_id", table_name="products")
    op.drop_table("products")
    op.drop_index("ix_categories_store_id", table_name="categories")
    op.drop_table("categories")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_store_id", table_name="users")
    op.drop_table("users")
    op.drop_table("stores")
    sa.Enum(name="user_role").drop(op.get_bind(), checkfirst=True)
