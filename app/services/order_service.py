import secrets
from datetime import datetime, timezone
from decimal import Decimal

from app.extensions import db
from app.models import (
    ORDER_STATUS_PLACED,
    ROLE_CUSTOMER,
    CartItem,
    Notification,
    Order,
    OrderItem,
    Product,
)
from app.services.cart_service import get_or_create_cart


def _generate_unique_order_number():
    """Generate a unique human-readable order number."""
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    while True:
        candidate = f"ORD-{date_part}-{secrets.token_hex(3).upper()}"
        if Order.query.filter_by(order_number=candidate).first() is None:
            return candidate


def _generate_unique_pickup_code():
    """Generate a unique pickup verification code."""
    while True:
        candidate = f"BUFF-{secrets.token_hex(3).upper()}"
        if Order.query.filter_by(pickup_code=candidate).first() is None:
            return candidate


def place_order(user):
    """Submit an order from the customer's cart as an atomic transaction.

    Returns (order, None) on success or (None, error_message) on failure.
    """
    if user is None or not user.is_authenticated or not user.is_active:
        return None, "Your account is not eligible to place orders."

    if user.role != ROLE_CUSTOMER:
        return None, "Only customer accounts can place orders."

    cart = get_or_create_cart(user)
    cart_items = CartItem.query.filter_by(cart_id=cart.id).all()
    if not cart_items:
        return None, "Your shopping cart is empty."

    try:
        total_amount = Decimal("0.00")
        prepared_items = []

        for cart_item in cart_items:
            product = db.session.get(Product, cart_item.product_id)
            if product is None or not product.is_active:
                db.session.rollback()
                product_label = product.name if product else "An item in your cart"
                return None, f"'{product_label}' is no longer available for purchase."

            if cart_item.quantity < 1:
                db.session.rollback()
                return None, f"Invalid quantity for '{product.name}'."

            if cart_item.quantity > product.inventory_quantity:
                db.session.rollback()
                return (
                    None,
                    f"Insufficient inventory for '{product.name}'. "
                    f"Requested {cart_item.quantity}, but only {product.inventory_quantity} available.",
                )

            unit_price = Decimal(product.price)
            subtotal = unit_price * cart_item.quantity
            total_amount += subtotal

            prepared_items.append((product, cart_item.quantity, unit_price, subtotal))

        order = Order(
            order_number=_generate_unique_order_number(),
            user_id=user.id,
            pickup_code=_generate_unique_pickup_code(),
            status=ORDER_STATUS_PLACED,
            total_amount=total_amount,
        )
        db.session.add(order)

        for product, quantity, unit_price, subtotal in prepared_items:
            new_inventory = product.inventory_quantity - quantity
            if new_inventory < 0:
                raise ValueError(f"Inventory cannot become negative for {product.name}.")
            product.inventory_quantity = new_inventory

            order_item = OrderItem(
                order=order,
                product_id=product.id,
                product_name=product.name,
                unit_price=unit_price,
                quantity=quantity,
                subtotal=subtotal,
            )
            db.session.add(order_item)

            if new_inventory < 5:
                db.session.add(
                    Notification(
                        notification_type="low_stock",
                        message=(
                            f"Low inventory alert: '{product.name}' has "
                            f"{new_inventory} unit(s) remaining."
                        ),
                    )
                )

        db.session.add(
            Notification(
                notification_type="new_order",
                message=(
                    f"New order {order.order_number} placed by {user.name} "
                    f"(${order.total_amount:.2f})."
                ),
            )
        )

        CartItem.query.filter_by(cart_id=cart.id).delete()
        db.session.commit()
        return order, None
    except Exception:
        db.session.rollback()
        raise


def get_customer_orders(user):
    """Return all orders belonging to the given customer, newest first."""
    return (
        Order.query.filter_by(user_id=user.id)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .all()
    )


def get_customer_order(user, order_id):
    """Return a single order belonging to the given customer, or None."""
    return Order.query.filter_by(id=order_id, user_id=user.id).first()
