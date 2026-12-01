from decimal import Decimal

from app.extensions import db
from app.models import Cart, CartItem, Product


def get_or_create_cart(user):
    """Return the customer's shopping cart, creating one if needed."""
    if user.cart is not None:
        return user.cart

    cart = Cart(user_id=user.id)
    db.session.add(cart)
    db.session.commit()
    return cart


def add_to_cart(user, product_id, quantity=1):
    """Add a quantity of an active, in-stock product to the customer's cart.

    Returns (success: bool, message: str).
    """
    if quantity is None or quantity < 1:
        return False, "Quantity must be at least 1."

    product = db.session.get(Product, product_id)
    if product is None or not product.is_active:
        return False, "This product is not available for purchase."

    if product.inventory_quantity < 1:
        return False, f"'{product.name}' is currently out of stock."

    cart = get_or_create_cart(user)
    existing_item = CartItem.query.filter_by(
        cart_id=cart.id, product_id=product.id
    ).first()

    new_quantity = quantity + (existing_item.quantity if existing_item else 0)
    if new_quantity > product.inventory_quantity:
        return (
            False,
            f"Only {product.inventory_quantity} unit(s) of '{product.name}' available in stock.",
        )

    if existing_item:
        existing_item.quantity = new_quantity
    else:
        db.session.add(CartItem(cart_id=cart.id, product_id=product.id, quantity=quantity))

    db.session.commit()
    return True, f"Added {quantity} x '{product.name}' to your cart."


def update_cart_item_quantity(user, item_id, quantity):
    """Update the quantity of a cart item owned by the user.

    If quantity <= 0, the item is removed. Returns (success: bool, message: str).
    """
    cart = get_or_create_cart(user)
    item = CartItem.query.filter_by(id=item_id, cart_id=cart.id).first()
    if item is None:
        return False, "Cart item not found."

    if quantity <= 0:
        product_name = item.product.name
        db.session.delete(item)
        db.session.commit()
        return True, f"Removed '{product_name}' from your cart."

    if not item.product.is_active or item.product.inventory_quantity < 1:
        return False, f"'{item.product.name}' is no longer available."

    if quantity > item.product.inventory_quantity:
        return (
            False,
            f"Only {item.product.inventory_quantity} unit(s) of '{item.product.name}' available in stock.",
        )

    item.quantity = quantity
    db.session.commit()
    return True, f"Updated '{item.product.name}' quantity to {quantity}."


def remove_from_cart(user, item_id):
    """Remove a cart item owned by the user. Returns (success: bool, message: str)."""
    cart = get_or_create_cart(user)
    item = CartItem.query.filter_by(id=item_id, cart_id=cart.id).first()
    if item is None:
        return False, "Cart item not found."

    product_name = item.product.name
    db.session.delete(item)
    db.session.commit()
    return True, f"Removed '{product_name}' from your cart."


def get_cart_summary(user):
    """Build cart line items, total item count, and Decimal subtotal."""
    cart = get_or_create_cart(user)
    items = []
    subtotal = Decimal("0.00")
    total_items = 0

    for cart_item in cart.items:
        product = cart_item.product
        unit_price = Decimal(product.price)
        line_total = unit_price * cart_item.quantity
        subtotal += line_total
        total_items += cart_item.quantity
        items.append(
            {
                "id": cart_item.id,
                "product": product,
                "quantity": cart_item.quantity,
                "unit_price": unit_price,
                "line_total": line_total,
            }
        )

    return {
        "items": items,
        "subtotal": subtotal,
        "total_items": total_items,
    }
