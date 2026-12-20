from sqlalchemy import text

from extensions import db
from models.mixins import TimestampMixin


class CashierShift(TimestampMixin, db.Model):
    __tablename__ = "cashier_shifts"
    __table_args__ = (
        db.CheckConstraint("opening_cash >= 0", name="ck_shift_opening_cash_nonneg"),
        db.CheckConstraint("closing_cash IS NULL OR closing_cash >= 0", name="ck_shift_closing_cash_nonneg"),
        db.Index(
            "uq_open_shift_cashier",
            "cashier_id",
            unique=True,
            sqlite_where=text("closed_at IS NULL"),
            postgresql_where=text("closed_at IS NULL"),
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), nullable=False, index=True)
    cashier_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    opened_at = db.Column(db.DateTime(timezone=True), nullable=False)
    closed_at = db.Column(db.DateTime(timezone=True))
    opening_cash = db.Column(db.Numeric(12, 2), nullable=False)
    closing_cash = db.Column(db.Numeric(12, 2))
    expected_cash = db.Column(db.Numeric(12, 2))
    difference = db.Column(db.Numeric(12, 2))
    notes = db.Column(db.String(255))

    branch = db.relationship("Branch")
    cashier = db.relationship("User")
    sales = db.relationship("Sale", back_populates="shift")
