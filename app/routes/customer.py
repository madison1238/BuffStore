from urllib.parse import urlsplit

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.routes.decorators import customer_required
from app.services.cart_service import (
    add_to_cart,
    get_cart_summary,
    remove_from_cart,
    update_cart_item_quantity,
)
from app.services.catalog_service import (
    CATALOG_CATEGORIES,
    get_active_product,
    list_active_products,
)
from app.services.order_service import (
    get_customer_order,
    get_customer_orders,
    place_order,
)

customer_bp = Blueprint("customer", __name__, url_prefix="/customer")


def _parse_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_next_url(target, fallback):
    if target and target.startswith("/") and not target.startswith("//"):
        parsed = urlsplit(target)
        if parsed.scheme == "" and parsed.netloc == "":
            return target
    return fallback


@customer_bp.route("/dashboard")
@customer_required
def dashboard():
    """Render the customer landing page."""
    return render_template("customer/dashboard.html")


@customer_bp.route("/catalog")
@customer_required
def catalog():
    """Display active products with optional name search and category filter."""
    search_query = request.args.get("q", "").strip()
    selected_category = request.args.get("category", "").strip()

    products = list_active_products(
        search_query=search_query,
        category=selected_category if selected_category in CATALOG_CATEGORIES else None,
    )
    return render_template(
        "customer/catalog.html",
        products=products,
        categories=CATALOG_CATEGORIES,
        search_query=search_query,
        selected_category=selected_category,
    )


@customer_bp.route("/products/<int:product_id>")
@customer_required
def product_detail(product_id):
    """Display details for a single active product."""
    product = get_active_product(product_id)
    if product is None:
        abort(404)
    return render_template("customer/product_detail.html", product=product)


@customer_bp.route("/cart")
@customer_required
def view_cart():
    """Display the authenticated customer's shopping cart."""
    summary = get_cart_summary(current_user)
    return render_template("customer/cart.html", **summary)


@customer_bp.route("/cart/add/<int:product_id>", methods=["POST"])
@customer_required
def cart_add(product_id):
    """Add a product to the customer's shopping cart."""
    quantity = _parse_int(request.form.get("quantity", 1))
    if quantity is None:
        flash("Please enter a valid whole number quantity.", "danger")
        return redirect(_safe_next_url(request.form.get("next"), url_for("customer.catalog")))

    success, message = add_to_cart(current_user, product_id, quantity)
    flash(message, "success" if success else "danger")
    return redirect(_safe_next_url(request.form.get("next"), url_for("customer.catalog")))


@customer_bp.route("/cart/update/<int:item_id>", methods=["POST"])
@customer_required
def cart_update(item_id):
    """Update the quantity of an item in the customer's shopping cart."""
    quantity = _parse_int(request.form.get("quantity"))
    if quantity is None:
        flash("Please enter a valid whole number quantity.", "danger")
        return redirect(url_for("customer.view_cart"))

    success, message = update_cart_item_quantity(current_user, item_id, quantity)
    flash(message, "success" if success else "danger")
    return redirect(url_for("customer.view_cart"))


@customer_bp.route("/cart/remove/<int:item_id>", methods=["POST"])
@customer_required
def cart_remove(item_id):
    """Remove an item from the customer's shopping cart."""
    success, message = remove_from_cart(current_user, item_id)
    flash(message, "info" if success else "danger")
    return redirect(url_for("customer.view_cart"))


@customer_bp.route("/checkout", methods=["GET", "POST"])
@customer_required
def checkout():
    """Review cart and submit an order for in-person pickup."""
    summary = get_cart_summary(current_user)
    if not summary["items"]:
        flash("Your shopping cart is empty. Add items before checking out.", "info")
        return redirect(url_for("customer.view_cart"))

    if request.method == "POST":
        try:
            order, error = place_order(current_user)
        except Exception:
            flash(
                "An unexpected error occurred while placing your order. No changes were saved.",
                "danger",
            )
            return redirect(url_for("customer.view_cart"))

        if error:
            flash(error, "danger")
            return redirect(url_for("customer.view_cart"))

        flash(
            f"Order {order.order_number} placed successfully! Present pickup code {order.pickup_code} at the bookstore.",
            "success",
        )
        return redirect(url_for("customer.order_detail", order_id=order.id))

    return render_template("customer/checkout.html", **summary)


@customer_bp.route("/orders")
@customer_required
def orders():
    """Display the authenticated customer's order history."""
    customer_orders = get_customer_orders(current_user)
    return render_template("customer/orders.html", orders=customer_orders)


@customer_bp.route("/orders/<int:order_id>")
@customer_required
def order_detail(order_id):
    """Display details and pickup verification code for a single customer order."""
    order = get_customer_order(current_user, order_id)
    if order is None:
        abort(404)
    return render_template("customer/order_detail.html", order=order)
