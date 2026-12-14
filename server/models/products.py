from extensions import db
from models.mixins import TimestampMixin


class Product(TimestampMixin, db.Model):
    """What you sell. One row per product for the whole organization.

    Price is set by the general manager only (enforced in the controller).
    Barcode is NOT the id: it is optional and unique per organization.
    """

    __tablename__ = "products"
    __table_args__ = (
        db.UniqueConstraint("organization_id", "barcode", name="uq_product_org_barcode"),
        db.CheckConstraint("price >= 0", name="ck_product_price_nonneg"),
    )

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), index=True)  # NULL = Uncategorized

    name = db.Column(db.String(200), nullable=False, index=True)
    barcode = db.Column(db.String(64), index=True)  # NULL allowed (loose items)
    price = db.Column(db.Numeric(12, 2), nullable=False, default=0)  # selling price
    cost_price = db.Column(db.Numeric(12, 2))  # for margin reports

    track_expiry = db.Column(db.Boolean, nullable=False, default=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    organization = db.relationship("Organization", back_populates="products")
    category = db.relationship("Category", back_populates="products")
    batches = db.relationship("StockBatch", back_populates="product")

    def __repr__(self):
        return f"<Product {self.id} {self.name}>"
