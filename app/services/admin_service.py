from decimal import Decimal

from app.extensions import db
from app.models import (
    ORDER_STATUS_CANCELLED,
    ORDER_STATUS_PICKED_UP,
    ORDER_STATUS_PLACED,
    ORDER_STATUS_PREPARING,
    ORDER_STATUS_READY,
    ROLE_CUSTOMER,
    VALID_ORDER_STATUSES,
    Order,
    Product,
    User,
)
from app.services.notification_service import create_low_stock_notification

ALLOWED_STATUS_TRANSITIONS = {
    ORDER_STATUS_PLACED: (ORDER_STATUS_PREPARING, ORDER_STATUS_CANCELLED),
    ORDER_STATUS_PREPARING: (ORDER_STATUS_READY, ORDER_STATUS_CANCELLED),
    ORDER_STATUS_READY: (ORDER_STATUS_PICKED_UP, ORDER_STATUS_CANCELLED),
    ORDER_STATUS_PICKED_UP: (),
    ORDER_STATUS_CANCELLED: (),
}


def list_all_products():
    """Return all products (active and inactive) ordered by name."""
    return Product.query.order_by(Product.name.asc()).all()


def create_product(name, description, price, category, inventory_quantity, is_active=True):
    """Create a new product in the catalog."""
    product = Product(
        name=name.strip(),
        description=(description or "").strip(),
        price=Decimal(price),
        category=category.strip(),
        inventory_quantity=int(inventory_quantity),
        is_active=bool(is_active),
    )
    db.session.add(product)
    db.session.flush()
    if product.is_active and product.inventory_quantity < 5:
        create_low_stock_notification(product)
    db.session.commit()
    return product


def update_product(product, name, description, price, category, inventory_quantity, is_active):
    """Update an existing product's details, price, inventory, and active status."""
    previous_qty = product.inventory_quantity
    product.name = name.strip()
    product.description = (description or "").strip()
    product.price = Decimal(price)
    product.category = category.strip()
    product.inventory_quantity = int(inventory_quantity)
    product.is_active = bool(is_active)

    if product.is_active and product.inventory_quantity < 5 and previous_qty >= 5:
        create_low_stock_notification(product)
    db.session.commit()
    return product


def set_product_active_status(product, is_active):
    """Activate or deactivate a product without deleting historical references."""
    product.is_active = bool(is_active)
    db.session.commit()
    return product


def list_all_orders(status_filter=None):
    """Return all customer orders, optionally filtered by status."""
    query = Order.query
    if status_filter and status_filter in VALID_ORDER_STATUSES:
        query = query.filter_by(status=status_filter)
    return query.order_by(Order.created_at.desc(), Order.id.desc()).all()


def get_allowed_next_statuses(order):
    """Return valid next statuses for an order."""
    return ALLOWED_STATUS_TRANSITIONS.get(order.status, ())


def update_order_status(order, new_status):
    """Transition an order to a valid next status.

    If transitioning to Cancelled, restores inventory quantities atomically
    and only once. Returns (success: bool, message: str).
    """
    allowed = get_allowed_next_statuses(order)
    if new_status not in allowed:
        return (
            False,
            f"Cannot transition order {order.order_number} from '{order.status}' to '{new_status}'.",
        )

    try:
        if new_status == ORDER_STATUS_CANCELLED and not order.inventory_restored:
            for item in order.items:
                if item.product_id is not None:
                    product = db.session.get(Product, item.product_id)
                    if product is not None:
                        product.inventory_quantity += item.quantity
            order.inventory_restored = True

        order.status = new_status
        db.session.commit()
        return True, f"Order {order.order_number} status updated to '{new_status}'."
    except Exception:
        db.session.rollback()
        raise


def list_customer_accounts():
    """Return all registered customer accounts."""
    return (
        User.query.filter_by(role=ROLE_CUSTOMER)
        .order_by(User.created_at.desc(), User.id.desc())
        .all()
    )


def set_customer_active_status(user, is_active):
    """Enable or disable a customer account. Returns (success: bool, message: str)."""
    if user.role != ROLE_CUSTOMER:
        return False, "Only customer accounts can be modified here."

    user.is_active = bool(is_active)
    db.session.commit()
    state_label = "enabled" if user.is_active else "disabled"
    return True, f"Customer account '{user.email}' has been {state_label}."


def verify_pickup_code(pickup_code):
    """Verify a customer's pickup code and mark an eligible order as Picked Up.

    Returns (order_or_none, message).
    """
    cleaned_code = (pickup_code or "").strip().upper()
    if not cleaned_code:
        return None, "Please enter a pickup verification code."

    order = Order.query.filter_by(pickup_code=cleaned_code).first()
    if order is None:
        return None, f"No order found matching pickup code '{cleaned_code}'."

    if order.status == ORDER_STATUS_PICKED_UP:
        return None, (
            f"Order {order.order_number} has already been picked up. "
            "Pickup codes cannot be reused."
        )

    if order.status == ORDER_STATUS_CANCELLED:
        return None, (
            f"Order {order.order_number} was cancelled and cannot be picked up."
        )

    if order.status != ORDER_STATUS_READY:
        return None, (
            f"Order {order.order_number} is currently '{order.status}' and must be "
            "'Ready for Pick Up' before pickup verification."
        )

    order.status = ORDER_STATUS_PICKED_UP
    db.session.commit()
    return order, f"Pickup verified! Order {order.order_number} is now marked as Picked Up."
