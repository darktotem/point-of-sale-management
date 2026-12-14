from extensions import db
from models.mixins import TimestampMixin


class Organization(TimestampMixin, db.Model):
    """The business (tenant). Owns branches, users, products and categories."""

    __tablename__ = "organizations"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)

    # Feature toggles, e.g. {"expiry": true, "deni": false}
    enabled_modules = db.Column(db.JSON, nullable=False, default=lambda: {"expiry": True})

    # Expiry tier thresholds, in days
    expiry_yellow_days = db.Column(db.Integer, nullable=False, default=30)
    expiry_orange_days = db.Column(db.Integer, nullable=False, default=7)

    branches = db.relationship("Branch", back_populates="organization", cascade="all, delete-orphan")
    users = db.relationship("User", back_populates="organization")
    categories = db.relationship("Category", back_populates="organization")
    products = db.relationship("Product", back_populates="organization")

    def __repr__(self):
        return f"<Organization {self.id} {self.name}>"
