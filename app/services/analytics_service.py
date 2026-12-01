from decimal import Decimal

from sqlalchemy import func

from app.extensions import db
from app.models import ORDER_STATUS_CANCELLED, Order, OrderItem, Product


def calculate_total_revenue():
    """Calculate total revenue from non-cancelled orders.

    Isolated here so the revenue definition (non-cancelled vs. Picked Up only)
    can be changed in one place if requirements are updated.
    """
    result = (
        db.session.query(func.coalesce(func.sum(Order.total_amount), 0))
        .filter(Order.status != ORDER_STATUS_CANCELLED)
        .scalar()
    )
    return Decimal(result).quantize(Decimal("0.01"))


def get_total_order_count():
    """Return total number of orders placed in the system."""
    return Order.query.count()


def get_top_selling_products(limit=5):
    """Return the top best-selling products by quantity sold across non-cancelled orders."""
    rows = (
        db.session.query(
            OrderItem.product_name,
            func.sum(OrderItem.quantity).label("units_sold"),
            func.sum(OrderItem.subtotal).label("revenue"),
        )
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.status != ORDER_STATUS_CANCELLED)
        .group_by(OrderItem.product_id, OrderItem.product_name)
        .order_by(func.sum(OrderItem.quantity).desc(), OrderItem.product_name.asc())
        .limit(limit)
        .all()
    )
    max_units = max((int(row.units_sold) for row in rows), default=0)
    return [
        {
            "product_name": row.product_name,
            "units_sold": int(row.units_sold),
            "revenue": Decimal(row.revenue).quantize(Decimal("0.01")),
            "bar_percent": int((int(row.units_sold) / max_units) * 100) if max_units else 0,
        }
        for row in rows
    ]


def get_low_stock_products(threshold=5):
    """Return active products with inventory strictly below the threshold."""
    return (
        Product.query.filter(
            Product.is_active.is_(True),
            Product.inventory_quantity < threshold,
        )
        .order_by(Product.inventory_quantity.asc(), Product.name.asc())
        .all()
    )


def get_dashboard_analytics():
    """Aggregate all administrator dashboard analytics."""
    return {
        "total_revenue": calculate_total_revenue(),
        "total_orders": get_total_order_count(),
        "top_products": get_top_selling_products(limit=5),
        "low_stock_products": get_low_stock_products(threshold=5),
    }
