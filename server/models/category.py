from extensions import db
from models.mixins import TimestampMixin


class Category(TimestampMixin, db.Model):
    """Product category. Supports nesting: Bakery > Bread > Sliced Bread."""

    __tablename__ = "categories"
    __table_args__ = (
        db.UniqueConstraint("organization_id", "parent_id", "name", name="uq_category_org_parent_name"),
    )

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False, index=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("categories.id"))
    name = db.Column(db.String(100), nullable=False)

    organization = db.relationship("Organization", back_populates="categories")
    parent = db.relationship("Category", remote_side=[id], backref="children")
    products = db.relationship("Product", back_populates="category")

    def __repr__(self):
        return f"<Category {self.id} {self.name}>"
