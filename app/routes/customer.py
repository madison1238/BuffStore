from flask import Blueprint, render_template

from app.routes.decorators import customer_required

customer_bp = Blueprint("customer", __name__, url_prefix="/customer")


@customer_bp.route("/dashboard")
@customer_required
def dashboard():
    """Render the customer landing page."""
    return render_template("customer/dashboard.html")
