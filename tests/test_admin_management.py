import os
import unittest
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import (
    ORDER_STATUS_CANCELLED,
    ORDER_STATUS_PICKED_UP,
    ORDER_STATUS_PLACED,
    ORDER_STATUS_PREPARING,
    ORDER_STATUS_READY,
    ROLE_ADMIN,
    ROLE_CUSTOMER,
    Order,
    OrderItem,
    Product,
    User,
)
from app.services.admin_service import update_order_status


class AdminManagementTestCase(unittest.TestCase):
    """Tests for Phase 6 administrator inventory, order, and customer management."""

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

        self.admin = self._create_user("Admin User", "admin@campus.edu", ROLE_ADMIN)
        self.customer = self._create_user("Jane Buff", "jane@campus.edu", ROLE_CUSTOMER)

        self.product = Product(
            name="Chemistry Lab Manual",
            description="Required lab manual",
            price=Decimal("35.00"),
            category="Textbooks",
            inventory_quantity=10,
            is_active=True,
        )
        db.session.add(self.product)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _create_user(self, name, email, role):
        user = User(name=name, email=email, role=role, is_active=True)
        user.set_password("Password123!")
        db.session.add(user)
        db.session.commit()
        return user

    def _login(self, email):
        return self.client.post(
            "/auth/login",
            data={"email": email, "password": "Password123!"},
            follow_redirects=True,
        )

    def _create_order(self, status=ORDER_STATUS_PLACED, qty=2):
        order = Order(
            order_number="ORD-2026-TEST1",
            user_id=self.customer.id,
            pickup_code="BUFF-TEST1",
            status=status,
            total_amount=Decimal("70.00"),
        )
        db.session.add(order)
        item = OrderItem(
            order=order,
            product_id=self.product.id,
            product_name=self.product.name,
            unit_price=Decimal("35.00"),
            quantity=qty,
            subtotal=Decimal("70.00"),
        )
        self.product.inventory_quantity -= qty
        db.session.add(item)
        db.session.commit()
        return order

    def test_inventory_crud_and_deactivation_preserves_order_history(self):
        order = self._create_order(qty=2)
        self._login("admin@campus.edu")

        # Add new product (including 0 inventory test)
        add_resp = self.client.post(
            "/admin/inventory/new",
            data={
                "name": "Lab Apron",
                "description": "Protective apron",
                "price": "18.50",
                "category": "Lab Supplies",
                "inventory_quantity": "0",
                "is_active": "y",
            },
            follow_redirects=True,
        )
        self.assertEqual(add_resp.status_code, 200)
        self.assertIn(b"Lab Apron", add_resp.data)
        self.assertIn(b"Out of Stock", add_resp.data)

        # Edit existing product
        edit_resp = self.client.post(
            f"/admin/inventory/{self.product.id}/edit",
            data={
                "name": "Chemistry Lab Manual (Revised)",
                "description": "Updated edition",
                "price": "45.00",
                "category": "Textbooks",
                "inventory_quantity": "15",
                "is_active": "y",
            },
            follow_redirects=True,
        )
        self.assertEqual(edit_resp.status_code, 200)
        db.session.refresh(self.product)
        self.assertEqual(self.product.price, Decimal("45.00"))
        self.assertEqual(self.product.inventory_quantity, 15)

        # Deactivate product
        deact_resp = self.client.post(
            f"/admin/inventory/{self.product.id}/deactivate",
            follow_redirects=True,
        )
        self.assertEqual(deact_resp.status_code, 200)
        db.session.refresh(self.product)
        self.assertFalse(self.product.is_active)

        # Historical order item snapshot remains unchanged
        db.session.refresh(order)
        self.assertEqual(order.items[0].product_name, "Chemistry Lab Manual")
        self.assertEqual(order.items[0].unit_price, Decimal("35.00"))

    def test_order_filtering_and_valid_invalid_status_transitions(self):
        order = self._create_order(status=ORDER_STATUS_PLACED, qty=2)
        self._login("admin@campus.edu")

        # Filter by status
        placed_resp = self.client.get("/admin/orders?status=Placed")
        self.assertIn(order.order_number.encode(), placed_resp.data)
        prep_resp = self.client.get("/admin/orders?status=Preparing")
        self.assertNotIn(order.order_number.encode(), prep_resp.data)

        # Invalid transition: Placed -> Picked Up
        bad_resp = self.client.post(
            f"/admin/orders/{order.id}/status",
            data={"status": ORDER_STATUS_PICKED_UP},
            follow_redirects=True,
        )
        self.assertIn(b"Cannot transition", bad_resp.data)
        db.session.refresh(order)
        self.assertEqual(order.status, ORDER_STATUS_PLACED)

        # Valid transitions: Placed -> Preparing -> Ready for Pick Up -> Picked Up
        for next_status in (
            ORDER_STATUS_PREPARING,
            ORDER_STATUS_READY,
            ORDER_STATUS_PICKED_UP,
        ):
            resp = self.client.post(
                f"/admin/orders/{order.id}/status",
                data={"status": next_status},
                follow_redirects=True,
            )
            self.assertEqual(resp.status_code, 200)
            db.session.refresh(order)
            self.assertEqual(order.status, next_status)

        # Picked Up order cannot be cancelled or processed further
        after_pickup = self.client.post(
            f"/admin/orders/{order.id}/status",
            data={"status": ORDER_STATUS_CANCELLED},
            follow_redirects=True,
        )
        self.assertIn(b"Cannot transition", after_pickup.data)
        db.session.refresh(order)
        self.assertEqual(order.status, ORDER_STATUS_PICKED_UP)

    def test_order_cancellation_restores_inventory_exactly_once(self):
        order = self._create_order(status=ORDER_STATUS_PREPARING, qty=3)
        db.session.refresh(self.product)
        self.assertEqual(self.product.inventory_quantity, 7)

        self._login("admin@campus.edu")
        cancel_resp = self.client.post(
            f"/admin/orders/{order.id}/status",
            data={"status": ORDER_STATUS_CANCELLED},
            follow_redirects=True,
        )
        self.assertEqual(cancel_resp.status_code, 200)

        db.session.refresh(order)
        db.session.refresh(self.product)
        self.assertEqual(order.status, ORDER_STATUS_CANCELLED)
        self.assertTrue(order.inventory_restored)
        self.assertEqual(self.product.inventory_quantity, 10)

        # Attempting to cancel again must be rejected and must not restore inventory twice
        success, _ = update_order_status(order, ORDER_STATUS_CANCELLED)
        self.assertFalse(success)
        db.session.refresh(self.product)
        self.assertEqual(self.product.inventory_quantity, 10)

    def test_customer_account_enable_and_disable(self):
        self._login("admin@campus.edu")

        cust_list = self.client.get("/admin/customers")
        self.assertEqual(cust_list.status_code, 200)
        self.assertIn(b"jane@campus.edu", cust_list.data)

        # Disable customer
        self.client.post(
            f"/admin/customers/{self.customer.id}/disable",
            follow_redirects=True,
        )
        db.session.refresh(self.customer)
        self.assertFalse(self.customer.is_active)

        # Disabled customer cannot log in
        self.client.post("/auth/logout")
        login_resp = self._login("jane@campus.edu")
        self.assertIn(b"Your account is disabled", login_resp.data)

        # Re-enable customer as admin
        self._login("admin@campus.edu")
        self.client.post(
            f"/admin/customers/{self.customer.id}/enable",
            follow_redirects=True,
        )
        db.session.refresh(self.customer)
        self.assertTrue(self.customer.is_active)

        self.client.post("/auth/logout")
        re_login = self._login("jane@campus.edu")
        self.assertIn(b"Customer Dashboard", re_login.data)

    def test_admin_routes_require_admin_role(self):
        # Unauthenticated redirects to login
        for path in ("/admin/inventory", "/admin/orders", "/admin/customers"):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 302)

        # Customer receives 403 Forbidden
        self._login("jane@campus.edu")
        for path in ("/admin/inventory", "/admin/inventory/new", "/admin/orders", "/admin/customers"):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 403)


if __name__ == "__main__":
    unittest.main()
