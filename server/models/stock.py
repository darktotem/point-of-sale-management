from datetime import date

from extensions import db
from models.mixins import TimestampMixin


class MovementType:
    RECEIVED = "received"
    SOLD = "sold"
    RETURNED = "returned"
    WRITE_OFF_EXPIRED = "write_off_expired"
    WRITE_OFF_DAMAGED = "write_off_damaged"
    COUNT_ADJUSTMENT = "count_adjustment"
    TRANSFER_OUT = "transfer_out"
    TRANSFER_IN = "transfer_in"


class StockBatch(TimestampMixin, db.Model):
    __tablename__ = "stock_batches"

    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    initial_quantity = db.Column(db.Integer, nullable=False)
    unit_cost = db.Column(db.Numeric(12, 2))
    expiry_date = db.Column(db.Date)
    received_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    branch = db.relationship("Branch", back_populates="stock_batches")
    product = db.relationship("Product", back_populates="batches")
    received_by = db.relationship("User", foreign_keys=[received_by_id])

    def expiry_tier(self, yellow_days, orange_days):
        if self.expiry_date is None:
            return "none"
        days = (self.expiry_date - date.today()).days
        if days < 0:
            return "red"
        if days <= orange_days:
            return "orange"
        if days <= yellow_days:
            return "yellow"
        return "green"


class StockMovement(TimestampMixin, db.Model):
    __tablename__ = "stock_movements"

    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)
    batch_id = db.Column(db.Integer, db.ForeignKey("stock_batches.id"), index=True)
    movement_type = db.Column(db.String(30), nullable=False)
    quantity_change = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(255))
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.id"), index=True)
    void_request_id = db.Column(db.Integer, db.ForeignKey("void_requests.id"), index=True)

    branch = db.relationship("Branch")
    product = db.relationship("Product")
    batch = db.relationship("StockBatch")
    user = db.relationship("User", foreign_keys=[user_id])
