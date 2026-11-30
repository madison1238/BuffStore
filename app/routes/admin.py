from flask import Blueprint, render_template

from app.routes.decorators import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Render the administrator landing page."""
    return render_template("admin/dashboard.html")
