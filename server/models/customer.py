from extensions import db
from models.mixins import TimestampMixin


class Customer(TimestampMixin, db.Model):
    __tablename__ = "customers"
    __table_args__ = (
        db.UniqueConstraint("organization_id", "phone", name="uq_customer_org_phone"),
        db.CheckConstraint("credit_limit IS NULL OR credit_limit >= 0", name="ck_customer_credit_limit"),
    )

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    credit_limit = db.Column(db.Numeric(12, 2))
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    organization = db.relationship("Organization")
    credit_entries = db.relationship("CreditEntry", back_populates="customer")