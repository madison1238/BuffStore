from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.extensions import db
from app.forms.admin_forms import ProductForm
from app.models import VALID_ORDER_STATUSES, Order, Product, User
from app.routes.decorators import admin_required
from app.services.admin_service import (
    create_product,
    get_allowed_next_statuses,
    list_all_orders,
    list_all_products,
    list_customer_accounts,
    set_customer_active_status,
    set_product_active_status,
    update_order_status,
    update_product,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Render the administrator landing page."""
    return render_template("admin/dashboard.html")


@admin_bp.route("/inventory")
@admin_required
def inventory():
    """Display all products and their current inventory levels."""
    products = list_all_products()
    return render_template("admin/inventory.html", products=products)


@admin_bp.route("/inventory/new", methods=["GET", "POST"])
@admin_required
def inventory_new():
    """Add a new product to the catalog."""
    form = ProductForm()
    if form.validate_on_submit():
        product = create_product(
            name=form.name.data,
            description=form.description.data,
            price=form.price.data,
            category=form.category.data,
            inventory_quantity=form.inventory_quantity.data,
            is_active=form.is_active.data,
        )
        flash(f"Product '{product.name}' added to inventory.", "success")
        return redirect(url_for("admin.inventory"))

    return render_template(
        "admin/product_form.html",
        form=form,
        form_title="Add New Product",
        submit_label="Add Product",
    )


@admin_bp.route("/inventory/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def inventory_edit(product_id):
    """Edit an existing product's details, price, inventory, and status."""
    product = db.session.get(Product, product_id)
    if product is None:
        abort(404)

    form = ProductForm(obj=product)
    if form.validate_on_submit():
        update_product(
            product=product,
            name=form.name.data,
            description=form.description.data,
            price=form.price.data,
            category=form.category.data,
            inventory_quantity=form.inventory_quantity.data,
            is_active=form.is_active.data,
        )
        flash(f"Product '{product.name}' updated.", "success")
        return redirect(url_for("admin.inventory"))

    return render_template(
        "admin/product_form.html",
        form=form,
        product=product,
        form_title=f"Edit Product: {product.name}",
        submit_label="Save Changes",
    )


@admin_bp.route("/inventory/<int:product_id>/deactivate", methods=["POST"])
@admin_required
def inventory_deactivate(product_id):
    """Deactivate a product so it is no longer offered for sale."""
    product = db.session.get(Product, product_id)
    if product is None:
        abort(404)

    set_product_active_status(product, False)
    flash(f"Product '{product.name}' has been deactivated.", "info")
    return redirect(url_for("admin.inventory"))


@admin_bp.route("/inventory/<int:product_id>/activate", methods=["POST"])
@admin_required
def inventory_activate(product_id):
    """Reactivate a previously deactivated product."""
    product = db.session.get(Product, product_id)
    if product is None:
        abort(404)

    set_product_active_status(product, True)
    flash(f"Product '{product.name}' has been activated.", "success")
    return redirect(url_for("admin.inventory"))


@admin_bp.route("/orders")
@admin_required
def orders():
    """Display all customer orders with optional status filtering."""
    selected_status = request.args.get("status", "").strip()
    all_orders = list_all_orders(
        status_filter=selected_status if selected_status in VALID_ORDER_STATUSES else None
    )
    return render_template(
        "admin/orders.html",
        orders=all_orders,
        statuses=VALID_ORDER_STATUSES,
        selected_status=selected_status,
    )


@admin_bp.route("/orders/<int:order_id>")
@admin_required
def order_detail(order_id):
    """Display an individual customer order and available status actions."""
    order = db.session.get(Order, order_id)
    if order is None:
        abort(404)

    allowed_statuses = get_allowed_next_statuses(order)
    return render_template(
        "admin/order_detail.html",
        order=order,
        allowed_statuses=allowed_statuses,
    )


@admin_bp.route("/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def order_update_status(order_id):
    """Update an order's status, enforcing valid transitions."""
    order = db.session.get(Order, order_id)
    if order is None:
        abort(404)

    new_status = request.form.get("status", "").strip()
    success, message = update_order_status(order, new_status)
    flash(message, "success" if success else "danger")
    return redirect(url_for("admin.order_detail", order_id=order.id))


@admin_bp.route("/customers")
@admin_required
def customers():
    """Display all registered customer accounts."""
    customer_accounts = list_customer_accounts()
    return render_template("admin/customers.html", customers=customer_accounts)


@admin_bp.route("/customers/<int:user_id>/enable", methods=["POST"])
@admin_required
def customer_enable(user_id):
    """Enable a customer account."""
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)

    success, message = set_customer_active_status(user, True)
    flash(message, "success" if success else "danger")
    return redirect(url_for("admin.customers"))


@admin_bp.route("/customers/<int:user_id>/disable", methods=["POST"])
@admin_required
def customer_disable(user_id):
    """Disable a customer account."""
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)

    success, message = set_customer_active_status(user, False)
    flash(message, "info" if success else "danger")
    return redirect(url_for("admin.customers"))
