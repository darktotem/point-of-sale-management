from extensions import db
from models.mixins import TimestampMixin


class PaymentMethod:
    CASH = "cash"
    MPESA = "mpesa"
    AIRTEL_MONEY = "airtel_money"


class PaymentStatus:
    PENDING = "pending"  # STK push sent, waiting
    CONFIRMED = "confirmed"
    FAILED = "failed"


class Payment(TimestampMixin, db.Model):
    """A sale can have several payments (split tender: part cash, part M-Pesa)."""

    __tablename__ = "payments"
    __table_args__ = (
        db.CheckConstraint("amount > 0", name="ck_payment_amount_pos"),
        db.CheckConstraint("method IN ('cash','mpesa','airtel_money')", name="ck_payment_method"),
        db.CheckConstraint(
            "status IN ('pending','confirmed','failed')", name="ck_payment_status"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.id"), nullable=False, index=True)

    method = db.Column(db.String(10), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(db.String(10), nullable=False, default=PaymentStatus.CONFIRMED)

    # M-Pesa. Unique, so one transaction code can never pay for two sales.
    # NULLs are allowed (cash, or STK push still pending).
    mpesa_code = db.Column(db.String(20), unique=True)
    mpesa_phone = db.Column(db.String(20))
    checkout_request_id = db.Column(db.String(100), index=True)  # Daraja STK reference

    sale = db.relationship("Sale", back_populates="payments")

    def __repr__(self):
        return f"<Payment {self.id} {self.method} {self.amount}>"
