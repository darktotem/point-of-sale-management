from extensions import db
from models.mixins import TimestampMixin


class Branch(TimestampMixin, db.Model):
    __tablename__ = "branches"
    __table_args__ = (db.UniqueConstraint("organization_id", "name", name="uq_branch_org_name"),)

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    # Optional per-branch override of the organization's modules. NULL = inherit.
    enabled_modules = db.Column(db.JSON)

    organization = db.relationship("Organization", back_populates="branches")
    users = db.relationship("User", back_populates="branch")
    stock_batches = db.relationship("StockBatch", back_populates="branch")
    sales = db.relationship("Sale", back_populates="branch")

    def __repr__(self):
        return f"<Branch {self.id} {self.name}>"
