from functools import wraps

from flask import abort
from flask_login import current_user, login_required, logout_user

from app.models import ROLE_CUSTOMER


def admin_required(view_func):
    """Restrict route access to active, authenticated administrator accounts."""

    @wraps(view_func)
    @login_required
    def wrapped_view(*args, **kwargs):
        if not current_user.is_active:
            logout_user()
            abort(403)
        if not current_user.is_admin:
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped_view


def customer_required(view_func):
    """Restrict route access to active, authenticated customer accounts."""

    @wraps(view_func)
    @login_required
    def wrapped_view(*args, **kwargs):
        if not current_user.is_active:
            logout_user()
            abort(403)
        if current_user.role != ROLE_CUSTOMER:
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped_view
