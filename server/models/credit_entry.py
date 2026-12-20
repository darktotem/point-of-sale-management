from extensions import db
from models.mixins import TimestampMixin


class CreditEntry(TimestampMixin, db.Model):
    """Append-only customer ledger. Charges increase the balance; payments reduce it."""

    __tablename__ = "credit_entries"
    __table_args__ = (
        db.CheckConstraint("direction IN ('charge','payment')", name="ck_credit_entry_direction"),
        db.CheckConstraint("amount > 0", name="ck_credit_entry_amount_pos"),
    )

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False, index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    direction = db.Column(db.String(10), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    reference = db.Column(db.String(100))
    notes = db.Column(db.String(255))

    customer = db.relationship("Customer", back_populates="credit_entries")
    created_by = db.relationship("User")