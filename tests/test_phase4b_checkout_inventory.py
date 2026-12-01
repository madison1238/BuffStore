from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (
    ORDER_STATUS_CANCELLED,
    ORDER_STATUS_PICKED_UP,
    ORDER_STATUS_PLACED,
    ORDER_STATUS_PREPARING,
    ORDER_STATUS_READY,
    CartItem,
    Order,
    Product,
)
from app.services.admin_service import update_order_status, verify_pickup_code
from app.services.cart_service import add_to_cart
from app.services.order_service import place_order


def test_successful_checkout_creates_order_items_totals_snapshots_and_clears_cart(
    app, client, customer, sample_products, login_as
):
    in_stock = sample_products["in_stock"]  # $85.00, qty 10
    low_stock = sample_products["low_stock"]  # $49.50, qty 3

    login_as(customer.email, "Password123!")
    client.post(f"/customer/cart/add/{in_stock.id}", data={"quantity": "2"})
    client.post(f"/customer/cart/add/{low_stock.id}", data={"quantity": "1"})

    resp = client.post("/customer/checkout", follow_redirects=True)
    assert resp.status_code == 200

    order = Order.query.filter_by(user_id=customer.id).first()
    assert order is not None
    assert order.status == ORDER_STATUS_PLACED
    assert order.total_amount == Decimal("219.50")  # (85.00 * 2) + 49.50
    assert len(order.items) == 2

    # Cart is cleared
    assert CartItem.query.filter_by(cart_id=customer.cart.id).count() == 0

    # Inventory decreased by exact purchased quantities
    db.session.refresh(in_stock)
    db.session.refresh(low_stock)
    assert in_stock.inventory_quantity == 8
    assert low_stock.inventory_quantity == 2

    # Price and name snapshots preserved after product edits
    in_stock.name = "Calculus Textbook (New Edition)"
    in_stock.price = Decimal("120.00")
    db.session.commit()

    db.session.refresh(order)
    book_item = next(i for i in order.items if i.product_id == in_stock.id)
    assert book_item.product_name == "Calculus Textbook"
    assert book_item.unit_price == Decimal("85.00")
    assert book_item.subtotal == Decimal("170.00")
    assert order.total_amount == Decimal("219.50")


def test_checkout_fails_when_cart_is_empty(app, client, customer, login_as):
    login_as(customer.email, "Password123!")
    resp = client.post("/customer/checkout", follow_redirects=True)
    assert resp.status_code == 200
    assert b"empty" in resp.data.lower()
    assert Order.query.count() == 0


def test_checkout_fails_on_insufficient_inventory_without_partial_changes(
    app, customer, sample_products
):
    in_stock = sample_products["in_stock"]  # qty 10
    low_stock = sample_products["low_stock"]  # qty 3

    add_to_cart(customer, in_stock.id, 2)
    add_to_cart(customer, low_stock.id, 3)

    # Simulate concurrent purchase reducing low_stock before checkout
    low_stock.inventory_quantity = 1
    db.session.commit()

    order, error = place_order(customer)
    assert order is None
    assert "Insufficient inventory" in error

    # Verify atomic rollback: no order created, in_stock untouched, cart intact
    assert Order.query.count() == 0
    db.session.refresh(in_stock)
    db.session.refresh(low_stock)
    assert in_stock.inventory_quantity == 10
    assert low_stock.inventory_quantity == 1
    assert CartItem.query.filter_by(cart_id=customer.cart.id).count() == 2


def test_customer_cannot_submit_or_access_another_customers_cart_or_order(
    app, client, customer, other_customer, sample_products, login_as
):
    in_stock = sample_products["in_stock"]

    # Customer 1 adds item and checks out
    add_to_cart(customer, in_stock.id, 1)
    cust_item = CartItem.query.filter_by(cart_id=customer.cart.id).first()

    # Customer 2 logs in: their checkout fails (empty cart), cannot modify Customer 1's cart item
    login_as(other_customer.email, "Password123!")
    empty_checkout = client.post("/customer/checkout", follow_redirects=True)
    assert b"empty" in empty_checkout.data.lower()
    assert Order.query.count() == 0

    update_other = client.post(
        f"/customer/cart/update/{cust_item.id}",
        data={"quantity": "5"},
        follow_redirects=True,
    )
    assert b"Cart item not found" in update_other.data
    db.session.refresh(cust_item)
    assert cust_item.quantity == 1

    # Customer 1 places order; Customer 2 cannot view it
    order, _ = place_order(customer)
    assert client.get(f"/customer/orders/{order.id}").status_code == 404


def test_inventory_cannot_become_negative_and_zero_stock_cannot_be_purchased(
    app, customer, sample_products
):
    out_of_stock = sample_products["out_of_stock"]
    low_stock = sample_products["low_stock"]  # qty 3

    # Zero inventory cannot be added or purchased
    ok_zero, msg_zero = add_to_cart(customer, out_of_stock.id, 1)
    assert ok_zero is False
    assert "out of stock" in msg_zero.lower()

    # Insufficient inventory cannot be added
    ok_over, msg_over = add_to_cart(customer, low_stock.id, 4)
    assert ok_over is False
    assert "Only 3 unit(s)" in msg_over

    # Database CheckConstraint enforces non-negative inventory
    low_stock.inventory_quantity = -1
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_cancellation_restores_inventory_exactly_once(app, customer, sample_products):
    in_stock = sample_products["in_stock"]  # qty 10
    add_to_cart(customer, in_stock.id, 4)
    order, error = place_order(customer)
    assert error is None

    db.session.refresh(in_stock)
    assert in_stock.inventory_quantity == 6

    # First cancellation restores inventory
    ok, _ = update_order_status(order, ORDER_STATUS_CANCELLED)
    assert ok is True
    db.session.refresh(in_stock)
    assert in_stock.inventory_quantity == 10
    assert order.inventory_restored is True

    # Second cancellation attempt is rejected and does not restore again
    ok_again, _ = update_order_status(order, ORDER_STATUS_CANCELLED)
    assert ok_again is False
    db.session.refresh(in_stock)
    assert in_stock.inventory_quantity == 10


@pytest.mark.parametrize(
    "quantity,expected_status",
    [
        (0, "Out of Stock"),
        (1, "Low Stock"),
        (4, "Low Stock"),
        (5, "In Stock"),
        (12, "In Stock"),
    ],
)
def test_low_stock_classification_boundaries(app, quantity, expected_status):
    product = Product(
        name=f"Boundary Product {quantity}",
        description="Boundary check",
        price=Decimal("10.00"),
        category="Textbooks",
        inventory_quantity=quantity,
        is_active=True,
    )
    assert product.stock_status == expected_status


def test_order_status_transitions_pickup_verification_and_role_restrictions(
    app, client, customer, admin, sample_products, login_as
):
    in_stock = sample_products["in_stock"]
    add_to_cart(customer, in_stock.id, 1)
    order, _ = place_order(customer)

    # Invalid direct jump Placed -> Picked Up
    ok_bad, _ = update_order_status(order, ORDER_STATUS_PICKED_UP)
    assert ok_bad is False
    assert order.status == ORDER_STATUS_PLACED

    # Customer cannot access admin routes or pickup verification
    login_as(customer.email, "Password123!")
    assert client.get("/admin/dashboard").status_code == 403
    assert client.post("/admin/pickup", data={"pickup_code": order.pickup_code}).status_code == 403
    client.post("/auth/logout")

    # Admin cannot access customer ordering routes
    login_as(admin.email, "AdminPass123!")
    assert client.get("/customer/catalog").status_code == 403
    assert client.get("/customer/cart").status_code == 403
    assert client.post("/customer/checkout").status_code == 403

    # Valid progression: Placed -> Preparing -> Ready for Pick Up
    assert update_order_status(order, ORDER_STATUS_PREPARING)[0] is True
    assert update_order_status(order, ORDER_STATUS_READY)[0] is True

    # Pickup verification marks Ready order as Picked Up
    verified_order, msg = verify_pickup_code(order.pickup_code)
    assert verified_order is not None
    assert order.status == ORDER_STATUS_PICKED_UP

    # Reuse of pickup code is prevented
    reused_order, reuse_msg = verify_pickup_code(order.pickup_code)
    assert reused_order is None
    assert "already been picked up" in reuse_msg

    # Picked Up order cannot transition to Cancelled
    assert update_order_status(order, ORDER_STATUS_CANCELLED)[0] is False
