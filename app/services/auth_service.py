from app.extensions import db
from app.models import ROLE_CUSTOMER, Cart, User


def normalize_email(email):
    """Normalize email address for consistent lookup and storage."""
    return email.strip().lower()


def register_customer(name, email, password):
    """Register a new customer account if the email is not already in use.

    Returns (user, None) on success or (None, error_message) on failure.
    """
    normalized_email = normalize_email(email)
    existing_user = User.query.filter_by(email=normalized_email).first()
    if existing_user is not None:
        return None, "An account with that email address already exists."

    user = User(
        name=name.strip(),
        email=normalized_email,
        role=ROLE_CUSTOMER,
        is_active=True,
    )
    user.set_password(password)
    cart = Cart(user=user)

    db.session.add_all([user, cart])
    db.session.commit()
    return user, None


def authenticate_user(email, password):
    """Authenticate an existing user by email and password.

    Returns (user, None) on success or (None, error_message) on failure.
    """
    normalized_email = normalize_email(email)
    user = User.query.filter_by(email=normalized_email).first()

    if user is None or not user.check_password(password):
        return None, "Invalid email or password."

    if not user.is_active:
        return None, "Your account is disabled. Please contact an administrator."

    return user, None
