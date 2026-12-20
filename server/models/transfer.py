from extensions import db
from models.mixins import TimestampMixin


class StockTransfer(TimestampMixin, db.Model):
    __tablename__ = "stock_transfers"
    __table_args__ = (
        db.CheckConstraint("status IN ('requested','dispatched','received','cancelled')", name="ck_stock_transfer_status"),
        db.CheckConstraint("source_branch_id != destination_branch_id", name="ck_transfer_distinct_branches"),
    )

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False, index=True)
    source_branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), nullable=False, index=True)
    destination_branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), nullable=False, index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    dispatched_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    received_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    status = db.Column(db.String(20), nullable=False, default="requested", index=True)
    dispatched_at = db.Column(db.DateTime(timezone=True))
    received_at = db.Column(db.DateTime(timezone=True))
    notes = db.Column(db.String(255))

    source_branch = db.relationship("Branch", foreign_keys=[source_branch_id])
    destination_branch = db.relationship("Branch", foreign_keys=[destination_branch_id])
    created_by = db.relationship("User", foreign_keys=[created_by_id])
    dispatched_by = db.relationship("User", foreign_keys=[dispatched_by_id])
    received_by = db.relationship("User", foreign_keys=[received_by_id])
    items = db.relationship("StockTransferItem", back_populates="transfer", cascade="all, delete-orphan")


class StockTransferItem(db.Model):
    __tablename__ = "stock_transfer_items"
    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="ck_transfer_item_qty_pos"),
    )

    id = db.Column(db.Integer, primary_key=True)
    transfer_id = db.Column(db.Integer, db.ForeignKey("stock_transfers.id"), nullable=False, index=True)
    batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    quantity = db.Column(db.Integer, nullable=False)
    unit_cost = db.Column(db.Numeric(12, 2))
    expiry_date = db.Column(db.Date)

    transfer = db.relationship("StockTransfer", back_populates="items")
    batch = db.relationship("StockBatch")
    product = db.relationship("Product")
