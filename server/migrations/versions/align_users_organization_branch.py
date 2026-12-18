"""align users with organization and branch relationships

Revision ID: 9f14d2e3b6a1
Revises: ab4356dce932
"""
from alembic import op
import sqlalchemy as sa


revision = "9f14d2e3b6a1"
down_revision = "ab4356dce932"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("organization_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("branch_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("phone", sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column("totp_secret", sa.String(length=32), nullable=True))
        batch_op.create_foreign_key("fk_users_organization_id", "organizations", ["organization_id"], ["id"])
        batch_op.create_foreign_key("fk_users_branch_id", "branches", ["branch_id"], ["id"])
        batch_op.create_index("ix_users_organization_id", ["organization_id"], unique=False)
        batch_op.create_index("ix_users_branch_id", ["branch_id"], unique=False)
        batch_op.alter_column("branch_name", existing_type=sa.String(length=120), nullable=True)


def downgrade():
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_index("ix_users_branch_id")
        batch_op.drop_index("ix_users_organization_id")
        batch_op.drop_constraint("fk_users_branch_id", type_="foreignkey")
        batch_op.drop_constraint("fk_users_organization_id", type_="foreignkey")
        batch_op.drop_column("totp_secret")
        batch_op.drop_column("phone")
        batch_op.drop_column("branch_id")
        batch_op.drop_column("organization_id")
        batch_op.alter_column("branch_name", existing_type=sa.String(length=120), nullable=False)
