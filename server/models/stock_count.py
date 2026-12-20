from extensions import db
from models.mixins import TimestampMixin


class StockCount(TimestampMixin, db.Model):
    __tablename__ = "stock_counts"
    __table_args__ = (
        db.CheckConstraint("status IN ('in_progress','finalized','cancelled')", name="ck_stock_count_status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), nullable=False, index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    finalized_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    status = db.Column(db.String(20), nullable=False, default="in_progress", index=True)
    notes = db.Column(db.String(255))
    finalized_at = db.Column(db.DateTime(timezone=True))

    branch = db.relationship("Branch")
    created_by = db.relationship("User", foreign_keys=[created_by_id])
    finalized_by = db.relationship("User", foreign_keys=[finalized_by_id])
    items = db.relationship("StockCountItem", back_populates="stock_count", cascade="all, delete-orphan")


class StockCountItem(db.Model):
    __tablename__ = "stock_count_items"
    __table_args__ = (
        db.UniqueConstraint("stock_count_id", "batch_id", name="uq_stock_count_item_batch"),
        db.CheckConstraint("system_quantity >= 0", name="ck_count_system_qty_nonneg"),
        db.CheckConstraint("counted_quantity IS NULL OR counted_quantity >= 0", name="ck_counted_qty_nonneg"),
    )

    id = db.Column(db.Integer, primary_key=True)
    stock_count_id = db.Column(db.Integer, db.ForeignKey("stock_counts.id"), nullable=False, index=True)
    batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), nullable=False, index=True)
    system_quantity = db.Column(db.Integer, nullable=False)
    counted_quantity = db.Column(db.Integer)

    stock_count = db.relationship("StockCount", back_populates="items")
    batch = db.relationship("StockBatch")
