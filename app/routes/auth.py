from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.forms.auth_forms import LoginForm, RegistrationForm
from app.services.auth_service import authenticate_user, register_customer

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _redirect_for_role(user):
    if user.is_admin:
        return redirect(url_for("admin.dashboard"))
    return redirect(url_for("customer.dashboard"))


def _is_safe_redirect_url(target):
    if not target or not target.startswith("/") or target.startswith("//"):
        return False
    parsed = urlsplit(target)
    return parsed.scheme == "" and parsed.netloc == ""


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new customer account."""
    if current_user.is_authenticated:
        return _redirect_for_role(current_user)

    form = RegistrationForm()
    if form.validate_on_submit():
        user, error = register_customer(
            name=form.name.data,
            email=form.email.data,
            password=form.password.data,
        )
        if error:
            flash(error, "danger")
            return render_template("auth/register.html", form=form)

        flash("Account created successfully. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing customer or administrator."""
    if current_user.is_authenticated:
        return _redirect_for_role(current_user)

    form = LoginForm()
    if form.validate_on_submit():
        user, error = authenticate_user(
            email=form.email.data,
            password=form.password.data,
        )
        if error:
            flash(error, "danger")
            return render_template("auth/login.html", form=form)

        login_user(user)
        flash(f"Welcome back, {user.name}.", "success")

        next_page = request.args.get("next")
        if _is_safe_redirect_url(next_page):
            return redirect(next_page)

        return _redirect_for_role(user)

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Log out the currently authenticated user."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))
