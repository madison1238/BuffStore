import os
from decimal import Decimal

import pytest

from app import create_app
from app.extensions import db
from app.models import ROLE_ADMIN, ROLE_CUSTOMER, Cart, Product, User


@pytest.fixture
def app(tmp_path):
    """Create a Flask app configured with an isolated temporary SQLite database."""
    test_db_path = tmp_path / "test_buff_shop.db"
    application = create_app(
        config_name="testing",
        test_config={
            "SECRET_KEY": os.urandom(24).hex(),
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{test_db_path}",
        },
    )

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Return a Flask test client for the isolated test app."""
    return app.test_client()


@pytest.fixture
def db_session(app):
    """Provide the active SQLAlchemy session."""
    return db.session


@pytest.fixture
def customer(app):
    """Create and return a standard active customer with a shopping cart."""
    user = User(
        name="Test Customer",
        email="customer@campus.edu",
        role=ROLE_CUSTOMER,
        is_active=True,
    )
    user.set_password("Password123!")
    cart = Cart(user=user)
    db.session.add_all([user, cart])
    db.session.commit()
    return user


@pytest.fixture
def other_customer(app):
    """Create and return a second active customer with a shopping cart."""
    user = User(
        name="Other Customer",
        email="other@campus.edu",
        role=ROLE_CUSTOMER,
        is_active=True,
    )
    user.set_password("Password123!")
    cart = Cart(user=user)
    db.session.add_all([user, cart])
    db.session.commit()
    return user


@pytest.fixture
def admin(app):
    """Create and return an active administrator account."""
    user = User(
        name="Test Admin",
        email="admin@campus.edu",
        role=ROLE_ADMIN,
        is_active=True,
    )
    user.set_password("AdminPass123!")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def sample_products(app):
    """Create products representing In Stock, Low Stock, and Out of Stock levels."""
    in_stock = Product(
        name="Calculus Textbook",
        description="Official calculus textbook",
        price=Decimal("85.00"),
        category="Textbooks",
        inventory_quantity=10,
        is_active=True,
    )
    low_stock = Product(
        name="Buffs Hoodie",
        description="Campus fleece hoodie",
        price=Decimal("49.50"),
        category="Buff Apparel",
        inventory_quantity=3,
        is_active=True,
    )
    out_of_stock = Product(
        name="USB-C Adapter",
        description="Multiport USB-C hub",
        price=Decimal("29.99"),
        category="Devices",
        inventory_quantity=0,
        is_active=True,
    )
    db.session.add_all([in_stock, low_stock, out_of_stock])
    db.session.commit()
    return {
        "in_stock": in_stock,
        "low_stock": low_stock,
        "out_of_stock": out_of_stock,
    }


@pytest.fixture
def login_as(client):
    """Return a helper function to log in via the /auth/login endpoint."""

    def _login(email, password):
        return client.post(
            "/auth/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )

    return _login
