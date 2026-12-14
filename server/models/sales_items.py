from extensions import db


class SaleItem(db.Model):
    """
       One line on a receipt (2 x bread @ 60).

       Name and price are copied at sale time, so later price changes
       never rewrite history.
    """

    __tablename__ = "sale_items"
    
    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="ck_saleitem_qty_pos"),
        db.CheckConstraint("unit_price >= 0", name="ck_saleitem_price_nonneg"),
    )

    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False, index=True)

    product_name = db.Column(db.String(200), nullable=False)  # snapshot
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)  # snapshot, from Product.price
    quantity = db.Column(db.Integer, nullable=False)
    line_total = db.Column(db.Numeric(12, 2), nullable=False)

    sale = db.relationship("Sale", back_populates="items")
    product = db.relationship("Product")

    def __repr__(self):
        return f"<SaleItem {self.id} {self.product_name} x{self.quantity}>"
