from extensions import db
from models.mixins import TimestampMixin, utcnow


class VoidStatus:
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ApprovalMethod:
    TOTP = "totp"  # supervisor nearby, 6-digit code
    REMOTE = "remote"  # approved from their phone elsewhere


class VoidRequest(TimestampMixin, db.Model):
    """Cashier asks to reverse a sale; supervisor or GM approves.

    Records who asked, who approved, why, and when.
    """

    __tablename__ = "void_requests"
    __table_args__ = (
        db.CheckConstraint(
            "status IN ('pending','approved','rejected')", name="ck_void_status"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.id"), nullable=False, index=True)

    requested_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    reason = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(10), nullable=False, default=VoidStatus.PENDING, index=True)
    approval_method = db.Column(db.String(10))
    resolved_at = db.Column(db.DateTime(timezone=True))

    sale = db.relationship("Sale", back_populates="void_requests")
    requested_by = db.relationship("User", foreign_keys=[requested_by_id])
    approved_by = db.relationship("User", foreign_keys=[approved_by_id])

    def resolve(self, status, approver_id, method):
        self.status = status
        self.approved_by_id = approver_id
        self.approval_method = method
        self.resolved_at = utcnow()

    def __repr__(self):
        return f"<VoidRequest {self.id} sale={self.sale_id} {self.status}>"
