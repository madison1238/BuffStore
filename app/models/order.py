from datetime import datetime, timezone

from app.extensions import db

ORDER_STATUS_PLACED = "Placed"
ORDER_STATUS_PREPARING = "Preparing"
ORDER_STATUS_READY = "Ready for Pick Up"
ORDER_STATUS_PICKED_UP = "Picked Up"
ORDER_STATUS_CANCELLED = "Cancelled"

VALID_ORDER_STATUSES = (
    ORDER_STATUS_PLACED,
    ORDER_STATUS_PREPARING,
    ORDER_STATUS_READY,
    ORDER_STATUS_PICKED_UP,
    ORDER_STATUS_CANCELLED,
)


def _utc_now():
    return datetime.now(timezone.utc)


class Order(db.Model):
    """Customer order for in-person bookstore pickup."""

    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(32), unique=True, nullable=False, index=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    pickup_code = db.Column(db.String(16), unique=True, nullable=False, index=True)
    status = db.Column(
        db.String(32), nullable=False, default=ORDER_STATUS_PLACED, index=True
    )
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    inventory_restored = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    customer = db.relationship("User", back_populates="orders")
    items = db.relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('Placed', 'Preparing', 'Ready for Pick Up', 'Picked Up', 'Cancelled')",
            name="ck_orders_valid_status",
        ),
        db.CheckConstraint(
            "total_amount >= 0", name="ck_orders_non_negative_total"
        ),
    )

    def __repr__(self):
        return f"<Order {self.order_number} ({self.status})>"


class OrderItem(db.Model):
    """Snapshot of a purchased product line item within an order."""

    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    product_name = db.Column(db.String(150), nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)

    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product", back_populates="order_items")

    __table_args__ = (
        db.CheckConstraint(
            "unit_price >= 0", name="ck_order_items_non_negative_unit_price"
        ),
        db.CheckConstraint("quantity > 0", name="ck_order_items_positive_quantity"),
        db.CheckConstraint(
            "subtotal >= 0", name="ck_order_items_non_negative_subtotal"
        ),
    )

    def __repr__(self):
        return f"<OrderItem {self.id} {self.product_name} x{self.quantity}>"
