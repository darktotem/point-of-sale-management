from extensions import db
from models.mixins import TimestampMixin


class SaleStatus:
    COMPLETED = "completed"
    VOID_PENDING = "void_pending"
    VOIDED = "voided"


class Sale(TimestampMixin, db.Model):
    """One checkout (the receipt). Never deleted: a void changes status only."""

    __tablename__ = "sales"
    __table_args__ = (
        db.CheckConstraint("total >= 0", name="ck_sale_total_nonneg"),
        db.CheckConstraint(
            "status IN ('completed','void_pending','voided')", name="ck_sale_status"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    # UUID generated on the till. Makes offline sync retries safe (no duplicates).
    client_sale_id = db.Column(db.String(64), unique=True, nullable=False)

    branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), nullable=False, index=True)
    cashier_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    shift_id = db.Column(db.Integer, db.ForeignKey("cashier_shifts.id"), index=True)

    total = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False, default=SaleStatus.COMPLETED, index=True)

    # When the sale really happened on the till (may differ from created_at if offline)
    sold_at = db.Column(db.DateTime(timezone=True), nullable=False)

    branch = db.relationship("Branch", back_populates="sales")
    cashier = db.relationship("User")
    shift = db.relationship("CashierShift", back_populates="sales")
    items = db.relationship("SaleItem", back_populates="sale", cascade="all, delete-orphan")
    payments = db.relationship("Payment", back_populates="sale", cascade="all, delete-orphan")
    void_requests = db.relationship("VoidRequest", back_populates="sale")

    def __repr__(self):
        return f"<Sale {self.id} total={self.total} {self.status}>"
