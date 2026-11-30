import os
import unittest
from decimal import Decimal

from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from app.models import (
    Cart,
    CartItem,
    Notification,
    Order,
    OrderItem,
    ORDER_STATUS_PLACED,
    Product,
    ROLE_ADMIN,
    ROLE_CUSTOMER,
    User,
)


class ModelsTestCase(unittest.TestCase):
    """Tests for Phase 2 SQLAlchemy database models, constraints, and relationships."""

    def setUp(self):
        self.app = create_app(
            config_name="testing",
            test_config={
                "SECRET_KEY": os.urandom(24).hex(),
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            },
        )
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _create_user(self, email="buff@example.edu", role=ROLE_CUSTOMER):
        user = User(name="Buff Student", email=email, role=role)
        user.set_password("StrongPass123!")
        db.session.add(user)
        db.session.commit()
        return user

    def _create_product(self, name="Calculus Textbook", price="79.99", qty=10):
        product = Product(
            name=name,
            description="Official course textbook",
            price=Decimal(price),
            category="Textbooks",
            inventory_quantity=qty,
        )
        db.session.add(product)
        db.session.commit()
        return product

    def test_all_tables_created(self):
        tables = set(inspect(db.engine).get_table_names())
        expected = {
            "users",
            "products",
            "carts",
            "cart_items",
            "orders",
            "order_items",
            "notifications",
        }
        self.assertTrue(expected.issubset(tables))

    def test_user_creation_password_and_unique_email(self):
        user = self._create_user(email="student@example.edu", role=ROLE_CUSTOMER)
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_admin)
        self.assertTrue(user.check_password("StrongPass123!"))
        self.assertFalse(user.check_password("WrongPass"))
        self.assertIsNotNone(user.created_at)
        self.assertIsNotNone(user.updated_at)

        admin = self._create_user(email="admin@example.edu", role=ROLE_ADMIN)
        self.assertTrue(admin.is_admin)

        duplicate = User(name="Dup", email="student@example.edu", role=ROLE_CUSTOMER)
        duplicate.set_password("Another123!")
        db.session.add(duplicate)
        with self.assertRaises(IntegrityError):
            db.session.commit()
        db.session.rollback()

    def test_product_decimal_price_and_non_negative_inventory(self):
        product = self._create_product(price="49.50", qty=3)
        self.assertIsInstance(product.price, Decimal)
        self.assertEqual(product.price, Decimal("49.50"))
        self.assertEqual(product.stock_status, "Low Stock")
        self.assertTrue(product.is_active)

        product.inventory_quantity = -1
        with self.assertRaises(IntegrityError):
            db.session.commit()
        db.session.rollback()

    def test_cart_and_cart_item_relationships_and_uniqueness(self):
        user = self._create_user()
        product = self._create_product()

        cart = Cart(user=user)
        db.session.add(cart)
        db.session.commit()

        item = CartItem(cart=cart, product=product, quantity=2)
        db.session.add(item)
        db.session.commit()

        self.assertEqual(user.cart.id, cart.id)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0].product.name, product.name)

        duplicate_item = CartItem(cart=cart, product=product, quantity=1)
        db.session.add(duplicate_item)
        with self.assertRaises(IntegrityError):
            db.session.commit()
        db.session.rollback()

    def test_order_snapshots_unique_codes_and_preserves_history(self):
        user = self._create_user()
        product = self._create_product(name="Lab Coat", price="29.95", qty=5)

        order = Order(
            order_number="ORD-2026-0001",
            customer=user,
            pickup_code="BUFF-1234",
            status=ORDER_STATUS_PLACED,
            total_amount=Decimal("59.90"),
        )
        db.session.add(order)
        order_item = OrderItem(
            order=order,
            product=product,
            product_name=product.name,
            unit_price=product.price,
            quantity=2,
            subtotal=Decimal("59.90"),
        )
        db.session.add(order_item)
        db.session.commit()

        # Updating/deactivating the product must not alter historical OrderItem snapshots.
        product.name = "Updated Lab Coat"
        product.price = Decimal("39.95")
        product.is_active = False
        db.session.commit()

        saved_item = db.session.get(OrderItem, order_item.id)
        self.assertEqual(saved_item.product_name, "Lab Coat")
        self.assertEqual(saved_item.unit_price, Decimal("29.95"))
        self.assertEqual(saved_item.subtotal, Decimal("59.90"))

        # Deleting a user who has orders must be blocked by RESTRICT.
        db.session.delete(user)
        with self.assertRaises(IntegrityError):
            db.session.commit()
        db.session.rollback()

        # Duplicate order_number or pickup_code must fail.
        dup_order = Order(
            order_number="ORD-2026-0001",
            customer=user,
            pickup_code="BUFF-9999",
            status=ORDER_STATUS_PLACED,
            total_amount=Decimal("10.00"),
        )
        db.session.add(dup_order)
        with self.assertRaises(IntegrityError):
            db.session.commit()
        db.session.rollback()

    def test_notification_model(self):
        notif = Notification(
            notification_type="new_order",
            message="New order ORD-2026-0001 placed.",
        )
        db.session.add(notif)
        db.session.commit()

        self.assertFalse(notif.is_read)
        self.assertIsNotNone(notif.created_at)


if __name__ == "__main__":
    unittest.main()
