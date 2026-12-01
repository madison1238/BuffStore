import os
import unittest
from decimal import Decimal
from unittest.mock import patch

from app import create_app
from app.extensions import db
from app.models import (
    ORDER_STATUS_PLACED,
    ROLE_ADMIN,
    ROLE_CUSTOMER,
    CartItem,
    Notification,
    Order,
    Product,
    User,
)


class CheckoutAndOrdersTestCase(unittest.TestCase):
    """Tests for Phase 5 checkout, transaction integrity, and customer orders."""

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

        self.customer = self._create_user("cust@campus.edu", ROLE_CUSTOMER)
        self.other_customer = self._create_user("other@campus.edu", ROLE_CUSTOMER)
        self.admin = self._create_user("admin@campus.edu", ROLE_ADMIN)

        self.book = self._create_product("Physics 101", "85.00", "Textbooks", 6)
        self.shirt = self._create_product("Buffs T-Shirt", "25.50", "Clothing", 4)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _create_user(self, email, role):
        user = User(name="Test User", email=email, role=role, is_active=True)
        user.set_password("Password123!")
        db.session.add(user)
        db.session.commit()
        return user

    def _create_product(self, name, price, category, qty):
        product = Product(
            name=name,
            description=f"{name} description",
            price=Decimal(price),
            category=category,
            inventory_quantity=qty,
            is_active=True,
        )
        db.session.add(product)
        db.session.commit()
        return product

    def _login(self, email):
        return self.client.post(
            "/auth/login",
            data={"email": email, "password": "Password123!"},
            follow_redirects=True,
        )

    def test_successful_checkout_deducts_inventory_clears_cart_and_creates_order(self):
        self._login("cust@campus.edu")
        self.client.post(f"/customer/cart/add/{self.book.id}", data={"quantity": "2"})
        self.client.post(f"/customer/cart/add/{self.shirt.id}", data={"quantity": "1"})

        get_checkout = self.client.get("/customer/checkout")
        self.assertEqual(get_checkout.status_code, 200)
        self.assertIn(b"Pay In Person at Pickup", get_checkout.data)
        self.assertIn(b"$195.50", get_checkout.data)

        resp = self.client.post("/customer/checkout", follow_redirects=True)
        self.assertEqual(resp.status_code, 200)

        order = Order.query.filter_by(user_id=self.customer.id).first()
        self.assertIsNotNone(order)
        self.assertEqual(order.status, ORDER_STATUS_PLACED)
        self.assertEqual(order.total_amount, Decimal("195.50"))
        self.assertTrue(order.order_number.startswith("ORD-"))
        self.assertTrue(order.pickup_code.startswith("BUFF-"))
        self.assertEqual(len(order.items), 2)

        # Inventory deducted: book 6 -> 4 (triggers low stock), shirt 4 -> 3 (low stock)
        db.session.refresh(self.book)
        db.session.refresh(self.shirt)
        self.assertEqual(self.book.inventory_quantity, 4)
        self.assertEqual(self.shirt.inventory_quantity, 3)

        # Cart cleared
        self.assertEqual(CartItem.query.count(), 0)

        # Notifications created (1 new_order + 2 low_stock)
        self.assertEqual(Notification.query.filter_by(notification_type="new_order").count(), 1)
        self.assertEqual(Notification.query.filter_by(notification_type="low_stock").count(), 2)

        # Order confirmation page shows pickup code and in-person payment notice
        self.assertIn(order.order_number.encode(), resp.data)
        self.assertIn(order.pickup_code.encode(), resp.data)
        self.assertIn(b"pay in person", resp.data)

    def test_checkout_insufficient_inventory_rolls_back_and_preserves_cart(self):
        self._login("cust@campus.edu")
        self.client.post(f"/customer/cart/add/{self.book.id}", data={"quantity": "2"})
        self.client.post(f"/customer/cart/add/{self.shirt.id}", data={"quantity": "3"})

        # Inventory drops before checkout is submitted
        self.shirt.inventory_quantity = 1
        db.session.commit()

        resp = self.client.post("/customer/checkout", follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Insufficient inventory", resp.data)

        # No order created, book inventory untouched, cart items preserved
        self.assertEqual(Order.query.count(), 0)
        db.session.refresh(self.book)
        db.session.refresh(self.shirt)
        self.assertEqual(self.book.inventory_quantity, 6)
        self.assertEqual(self.shirt.inventory_quantity, 1)
        self.assertEqual(CartItem.query.count(), 2)

    def test_checkout_database_error_rolls_back_atomically(self):
        self._login("cust@campus.edu")
        self.client.post(f"/customer/cart/add/{self.book.id}", data={"quantity": "2"})

        with patch.object(db.session, "commit", side_effect=RuntimeError("DB failure")):
            resp = self.client.post("/customer/checkout", follow_redirects=True)

        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"No changes were saved", resp.data)
        self.assertEqual(Order.query.count(), 0)
        db.session.refresh(self.book)
        self.assertEqual(self.book.inventory_quantity, 6)
        self.assertEqual(CartItem.query.count(), 1)

    def test_order_preserves_price_and_name_snapshots(self):
        self._login("cust@campus.edu")
        self.client.post(f"/customer/cart/add/{self.book.id}", data={"quantity": "1"})
        self.client.post("/customer/checkout")

        order = Order.query.first()
        self.book.name = "Physics 101 (2nd Edition)"
        self.book.price = Decimal("120.00")
        db.session.commit()

        detail_resp = self.client.get(f"/customer/orders/{order.id}")
        self.assertEqual(detail_resp.status_code, 200)
        self.assertIn(b"Physics 101", detail_resp.data)
        self.assertNotIn(b"2nd Edition", detail_resp.data)
        self.assertIn(b"$85.00", detail_resp.data)

    def test_customer_order_history_and_access_restrictions(self):
        self._login("cust@campus.edu")
        self.client.post(f"/customer/cart/add/{self.book.id}", data={"quantity": "1"})
        self.client.post("/customer/checkout")
        order = Order.query.first()

        history_resp = self.client.get("/customer/orders")
        self.assertEqual(history_resp.status_code, 200)
        self.assertIn(order.order_number.encode(), history_resp.data)
        self.assertIn(order.pickup_code.encode(), history_resp.data)

        # Another customer cannot view this order
        self.client.post("/auth/logout")
        self._login("other@campus.edu")
        forbidden_detail = self.client.get(f"/customer/orders/{order.id}")
        self.assertEqual(forbidden_detail.status_code, 404)

        other_history = self.client.get("/customer/orders")
        self.assertNotIn(order.order_number.encode(), other_history.data)

        # Admin cannot access customer order routes
        self.client.post("/auth/logout")
        self._login("admin@campus.edu")
        self.assertEqual(self.client.get("/customer/orders").status_code, 403)
        self.assertEqual(self.client.get("/customer/checkout").status_code, 403)


if __name__ == "__main__":
    unittest.main()
