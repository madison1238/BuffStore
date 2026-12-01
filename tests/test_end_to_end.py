import os
import unittest
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import (
    ORDER_STATUS_PICKED_UP,
    ORDER_STATUS_PLACED,
    ORDER_STATUS_PREPARING,
    ORDER_STATUS_READY,
    ROLE_ADMIN,
    Order,
    Product,
    User,
)


class EndToEndWorkflowTestCase(unittest.TestCase):
    """End-to-end customer, administrator, and security tests for Phase 8."""

    def setUp(self):
        self.app = create_app(
            config_name="testing",
            test_config={
                "SECRET_KEY": os.urandom(24).hex(),
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            },
        )
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        self.admin = User(
            name="Store Admin",
            email="admin@campus.edu",
            role=ROLE_ADMIN,
            is_active=True,
        )
        self.admin.set_password("AdminPass123!")
        db.session.add(self.admin)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_full_customer_and_admin_workflow(self):
        # 1. Admin logs in and adds products
        self.client.post(
            "/auth/login",
            data={"email": "admin@campus.edu", "password": "AdminPass123!"},
            follow_redirects=True,
        )
        self.client.post(
            "/admin/inventory/new",
            data={
                "name": "Organic Chemistry",
                "description": "Textbook for CHEM 201",
                "price": "99.50",
                "category": "Textbooks",
                "inventory_quantity": "8",
                "is_active": "y",
            },
            follow_redirects=True,
        )
        self.client.post(
            "/admin/inventory/new",
            data={
                "name": "Buffs Fleece",
                "description": "Warm campus fleece",
                "price": "55.00",
                "category": "Clothing",
                "inventory_quantity": "6",
                "is_active": "y",
            },
            follow_redirects=True,
        )
        self.client.post("/auth/logout", follow_redirects=True)

        # 2. Customer registers, logs in, browses, searches, filters
        self.client.post(
            "/auth/register",
            data={
                "name": "Alex Buff",
                "email": "alex@campus.edu",
                "password": "CustomerPass123!",
                "confirm_password": "CustomerPass123!",
            },
            follow_redirects=True,
        )
        self.client.post(
            "/auth/login",
            data={"email": "alex@campus.edu", "password": "CustomerPass123!"},
            follow_redirects=True,
        )

        search_resp = self.client.get("/customer/catalog?q=Organic&category=Textbooks")
        self.assertIn(b"Organic Chemistry", search_resp.data)
        self.assertNotIn(b"Buffs Fleece", search_resp.data)

        # 3. Customer adds to cart, updates quantity, checks out
        book = Product.query.filter_by(name="Organic Chemistry").first()
        self.client.post(f"/customer/cart/add/{book.id}", data={"quantity": "1"})
        cart_item_id = book.cart_items[0].id
        self.client.post(
            f"/customer/cart/update/{cart_item_id}",
            data={"quantity": "2"},
        )
        checkout_resp = self.client.post("/customer/checkout", follow_redirects=True)
        self.assertEqual(checkout_resp.status_code, 200)

        order = Order.query.first()
        self.assertIsNotNone(order)
        self.assertEqual(order.status, ORDER_STATUS_PLACED)
        self.assertEqual(order.total_amount, Decimal("199.00"))
        self.assertIn(order.pickup_code.encode(), checkout_resp.data)

        # 4. Customer views order history
        history_resp = self.client.get("/customer/orders")
        self.assertIn(order.order_number.encode(), history_resp.data)
        self.client.post("/auth/logout")

        # 5. Admin processes order -> Preparing -> Ready for Pick Up -> Verify Pickup -> Picked Up
        self.client.post(
            "/auth/login",
            data={"email": "admin@campus.edu", "password": "AdminPass123!"},
        )
        self.client.post(
            f"/admin/orders/{order.id}/status",
            data={"status": ORDER_STATUS_PREPARING},
        )
        self.client.post(
            f"/admin/orders/{order.id}/status",
            data={"status": ORDER_STATUS_READY},
        )
        verify_resp = self.client.post(
            "/admin/pickup",
            data={"pickup_code": order.pickup_code},
            follow_redirects=True,
        )
        self.assertIn(b"Pickup verified!", verify_resp.data)
        db.session.refresh(order)
        self.assertEqual(order.status, ORDER_STATUS_PICKED_UP)

        # 6. Admin checks dashboard analytics & notifications
        dash_resp = self.client.get("/admin/dashboard")
        self.assertIn(b"$199.00", dash_resp.data)
        self.assertIn(b"Organic Chemistry", dash_resp.data)
        self.assertIn(order.order_number.encode(), dash_resp.data)

        # 7. Customer sees updated Picked Up status
        self.client.post("/auth/logout")
        self.client.post(
            "/auth/login",
            data={"email": "alex@campus.edu", "password": "CustomerPass123!"},
        )
        tracked = self.client.get(f"/customer/orders/{order.id}")
        self.assertIn(b"Picked Up", tracked.data)

    def test_csrf_protection_enabled_in_non_testing_config(self):
        csrf_app = create_app(
            config_name="testing",
            test_config={
                "SECRET_KEY": os.urandom(24).hex(),
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                "WTF_CSRF_ENABLED": True,
            },
        )
        with csrf_app.app_context():
            db.create_all()
            client = csrf_app.test_client()
            resp = client.post(
                "/auth/login",
                data={"email": "admin@campus.edu", "password": "AdminPass123!"},
            )
            self.assertEqual(resp.status_code, 400)

    def test_custom_404_error_page(self):
        resp = self.client.get("/nonexistent-page-xyz")
        self.assertEqual(resp.status_code, 404)
        self.assertIn(b"Page Not Found", resp.data)

    def test_homepage_navigation_for_guest_customer_and_admin(self):
        # Unauthenticated visitor sees Login and Register links and can open both pages
        guest_home = self.client.get("/")
        self.assertEqual(guest_home.status_code, 200)
        self.assertIn(b'href="/auth/login"', guest_home.data)
        self.assertIn(b'href="/auth/register"', guest_home.data)
        self.assertEqual(self.client.get("/auth/login").status_code, 200)
        self.assertEqual(self.client.get("/auth/register").status_code, 200)

        # Register and log in as customer -> sees customer navigation
        self.client.post(
            "/auth/register",
            data={
                "name": "Nav Customer",
                "email": "navcust@campus.edu",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
            follow_redirects=True,
        )
        self.client.post(
            "/auth/login",
            data={"email": "navcust@campus.edu", "password": "Password123!"},
            follow_redirects=True,
        )
        cust_home = self.client.get("/")
        self.assertIn(b'href="/customer/catalog"', cust_home.data)
        self.assertIn(b'href="/customer/cart"', cust_home.data)
        self.assertIn(b'href="/customer/orders"', cust_home.data)
        self.assertIn(b'action="/auth/logout"', cust_home.data)
        self.assertNotIn(b'href="/admin/dashboard"', cust_home.data)

        # Logout returns to homepage
        logout_resp = self.client.post("/auth/logout", follow_redirects=False)
        self.assertEqual(logout_resp.status_code, 302)
        self.assertTrue(logout_resp.headers["Location"].endswith("/"))

        # Log in as admin -> sees admin navigation
        self.client.post(
            "/auth/login",
            data={"email": "admin@campus.edu", "password": "AdminPass123!"},
            follow_redirects=True,
        )
        admin_home = self.client.get("/")
        self.assertIn(b'href="/admin/dashboard"', admin_home.data)
        self.assertIn(b'action="/auth/logout"', admin_home.data)
        self.assertNotIn(b'href="/customer/cart"', admin_home.data)


if __name__ == "__main__":
    unittest.main()
