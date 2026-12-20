"""Add customer ledger, shifts, counts, and stock transfers."""
from alembic import op
import sqlalchemy as sa


revision = "e93d1c70af42"
down_revision = "9f14d2e3b6a1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=True),
        sa.Column("email", sa.String(length=120), nullable=True),
        sa.Column("credit_limit", sa.Numeric(12, 2), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("credit_limit IS NULL OR credit_limit >= 0", name="ck_customer_credit_limit"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "phone", name="uq_customer_org_phone"),
    )
    op.create_index("ix_customers_organization_id", "customers", ["organization_id"])

    op.create_table(
        "credit_entries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=False),
        sa.Column("direction", sa.String(length=10), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("reference", sa.String(length=100), nullable=True),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("direction IN ('charge','payment')", name="ck_credit_entry_direction"),
        sa.CheckConstraint("amount > 0", name="ck_credit_entry_amount_pos"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_credit_entries_customer_id", "credit_entries", ["customer_id"])

    op.create_table(
        "cashier_shifts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("branch_id", sa.Integer(), nullable=False),
        sa.Column("cashier_id", sa.Integer(), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("opening_cash", sa.Numeric(12, 2), nullable=False),
        sa.Column("closing_cash", sa.Numeric(12, 2), nullable=True),
        sa.Column("expected_cash", sa.Numeric(12, 2), nullable=True),
        sa.Column("difference", sa.Numeric(12, 2), nullable=True),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("opening_cash >= 0", name="ck_shift_opening_cash_nonneg"),
        sa.CheckConstraint("closing_cash IS NULL OR closing_cash >= 0", name="ck_shift_closing_cash_nonneg"),
        sa.ForeignKeyConstraint(["branch_id"], ["branches.id"]),
        sa.ForeignKeyConstraint(["cashier_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cashier_shifts_branch_id", "cashier_shifts", ["branch_id"])
    op.create_index("ix_cashier_shifts_cashier_id", "cashier_shifts", ["cashier_id"])
    op.create_index(
        "uq_open_shift_cashier",
        "cashier_shifts",
        ["cashier_id"],
        unique=True,
        sqlite_where=sa.text("closed_at IS NULL"),
        postgresql_where=sa.text("closed_at IS NULL"),
    )
    with op.batch_alter_table("sales") as batch_op:
        batch_op.add_column(sa.Column("shift_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key("fk_sales_shift_id", "cashier_shifts", ["shift_id"], ["id"])
        batch_op.create_index("ix_sales_shift_id", ["shift_id"])

    op.create_table(
        "stock_counts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("branch_id", sa.Integer(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=False),
        sa.Column("finalized_by_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('in_progress','finalized','cancelled')", name="ck_stock_count_status"),
        sa.ForeignKeyConstraint(["branch_id"], ["branches.id"]),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["finalized_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_stock_counts_branch_id", "stock_counts", ["branch_id"])
    op.create_index("ix_stock_counts_status", "stock_counts", ["status"])
    op.create_table(
        "stock_count_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("stock_count_id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("system_quantity", sa.Integer(), nullable=False),
        sa.Column("counted_quantity", sa.Integer(), nullable=True),
        sa.CheckConstraint("system_quantity >= 0", name="ck_count_system_qty_nonneg"),
        sa.CheckConstraint("counted_quantity IS NULL OR counted_quantity >= 0", name="ck_counted_qty_nonneg"),
        sa.ForeignKeyConstraint(["batch_id"], ["stock_batches.id"]),
        sa.ForeignKeyConstraint(["stock_count_id"], ["stock_counts.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("stock_count_id", "batch_id", name="uq_stock_count_item_batch"),
    )
    op.create_index("ix_stock_count_items_stock_count_id", "stock_count_items", ["stock_count_id"])
    op.create_index("ix_stock_count_items_batch_id", "stock_count_items", ["batch_id"])

    op.create_table(
        "stock_transfers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("source_branch_id", sa.Integer(), nullable=False),
        sa.Column("destination_branch_id", sa.Integer(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=False),
        sa.Column("dispatched_by_id", sa.Integer(), nullable=True),
        sa.Column("received_by_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('requested','dispatched','received','cancelled')", name="ck_stock_transfer_status"),
        sa.CheckConstraint("source_branch_id != destination_branch_id", name="ck_transfer_distinct_branches"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["destination_branch_id"], ["branches.id"]),
        sa.ForeignKeyConstraint(["dispatched_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["received_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["source_branch_id"], ["branches.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    for column in ("organization_id", "source_branch_id", "destination_branch_id", "status"):
        op.create_index(f"ix_stock_transfers_{column}", "stock_transfers", [column])
    op.create_table(
        "stock_transfer_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("transfer_id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_cost", sa.Numeric(12, 2), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.CheckConstraint("quantity > 0", name="ck_transfer_item_qty_pos"),
        sa.ForeignKeyConstraint(["batch_id"], ["stock_batches.id"]),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"]),
        sa.ForeignKeyConstraint(["transfer_id"], ["stock_transfers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_stock_transfer_items_transfer_id", "stock_transfer_items", ["transfer_id"])
    op.create_index("ix_stock_transfer_items_product_id", "stock_transfer_items", ["product_id"])


def downgrade():
    op.drop_index("ix_stock_transfer_items_product_id", table_name="stock_transfer_items")
    op.drop_index("ix_stock_transfer_items_transfer_id", table_name="stock_transfer_items")
    op.drop_table("stock_transfer_items")
    for column in ("status", "destination_branch_id", "source_branch_id", "organization_id"):
        op.drop_index(f"ix_stock_transfers_{column}", table_name="stock_transfers")
    op.drop_table("stock_transfers")
    op.drop_index("ix_stock_count_items_batch_id", table_name="stock_count_items")
    op.drop_index("ix_stock_count_items_stock_count_id", table_name="stock_count_items")
    op.drop_table("stock_count_items")
    op.drop_index("ix_stock_counts_status", table_name="stock_counts")
    op.drop_index("ix_stock_counts_branch_id", table_name="stock_counts")
    op.drop_table("stock_counts")
    with op.batch_alter_table("sales") as batch_op:
        batch_op.drop_index("ix_sales_shift_id")
        batch_op.drop_constraint("fk_sales_shift_id", type_="foreignkey")
        batch_op.drop_column("shift_id")
    op.drop_index("uq_open_shift_cashier", table_name="cashier_shifts")
    op.drop_index("ix_cashier_shifts_cashier_id", table_name="cashier_shifts")
    op.drop_index("ix_cashier_shifts_branch_id", table_name="cashier_shifts")
    op.drop_table("cashier_shifts")
    op.drop_index("ix_credit_entries_customer_id", table_name="credit_entries")
    op.drop_table("credit_entries")
    op.drop_index("ix_customers_organization_id", table_name="customers")
    op.drop_table("customers")
