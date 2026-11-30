from datetime import datetime, timezone

from app.extensions import db


def _utc_now():
    return datetime.now(timezone.utc)


class Product(db.Model):
    """Storefront product with inventory tracking."""

    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False, default="")
    price = db.Column(db.Numeric(10, 2), nullable=False)
    category = db.Column(db.String(80), nullable=False, index=True)
    inventory_quantity = db.Column(db.Integer, nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    cart_items = db.relationship(
        "CartItem",
        back_populates="product",
        cascade="all, delete-orphan",
    )
    order_items = db.relationship(
        "OrderItem",
        back_populates="product",
    )

    __table_args__ = (
        db.CheckConstraint("price >= 0", name="ck_products_non_negative_price"),
        db.CheckConstraint(
            "inventory_quantity >= 0", name="ck_products_non_negative_inventory"
        ),
    )

    @property
    def stock_status(self):
        """Return inventory classification per store rules."""
        if self.inventory_quantity >= 5:
            return "In Stock"
        if self.inventory_quantity >= 1:
            return "Low Stock"
        return "Out of Stock"

    def __repr__(self):
        return f"<Product {self.id} {self.name} (qty={self.inventory_quantity})>"
