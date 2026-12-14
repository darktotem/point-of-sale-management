from extensions import db
from models.mixins import utcnow


class AuditLog(db.Model):
    """Append-only record of who did what. Never updated or deleted."""

    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False, index=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)

    action = db.Column(db.String(60), nullable=False, index=True)  # e.g. "price_changed"
    entity_type = db.Column(db.String(40), nullable=False)  # e.g. "product"
    entity_id = db.Column(db.Integer)

    before = db.Column(db.JSON)
    after = db.Column(db.JSON)

    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = db.relationship("User")

    def __repr__(self):
        return f"<AuditLog {self.id} {self.action} {self.entity_type}:{self.entity_id}>"
