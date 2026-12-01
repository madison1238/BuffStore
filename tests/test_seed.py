import os
import unittest
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import (
    ROLE_ADMIN,
    ROLE_CUSTOMER,
    VALID_ORDER_STATUSES,
    Order,
    Product,
    User,
)


class SeedDatabaseTestCase(unittest.TestCase):
    """Tests for Phase 4A development database seeding."""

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

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_seed_db_blocked_outside_development(self):
        runner = self.app.test_cli_runner()
        result = runner.invoke(args=["seed-db"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("only available in development mode", result.output)

    def test_seed_db_creates_expected_data_and_is_idempotent(self):
        self.app.config["DEBUG"] = True
        self.app.debug = True
        runner = self.app.test_cli_runner()

        first = runner.invoke(args=["seed-db"])
        self.assertEqual(first.exit_code, 0)
        self.assertIn("customers_created=2, products_created=6, orders_created=5", first.output)

        # Users: 1 admin + 2 active customers
        admins = User.query.filter_by(role=ROLE_ADMIN).all()
        customers = User.query.filter_by(role=ROLE_CUSTOMER).all()
        self.assertEqual(len(admins), 1)
        self.assertEqual(len(customers), 2)
        self.assertTrue(all(u.is_active for u in admins + customers))
        self.assertTrue(admins[0].check_password("admin123"))

        # Products: 6 active products across Textbooks, Buff Apparel, Devices
        products = Product.query.all()
        self.assertEqual(len(products), 6)
        self.assertTrue(all(p.is_active for p in products))
        categories = {p.category for p in products}
        self.assertEqual(categories, {"Textbooks", "Buff Apparel", "Devices"})

        low_stock = [p for p in products if p.inventory_quantity < 5]
        self.assertGreaterEqual(len(low_stock), 2)
        self.assertTrue(any(p.inventory_quantity == 0 for p in products))

        # Verify historical orders did not deduct seeded inventory
        intro_book = Product.query.filter_by(
            name="Introduction to Software Engineering"
        ).first()
        self.assertEqual(intro_book.inventory_quantity, 12)

        # Orders: 5 historical orders covering all 5 statuses
        orders = Order.query.all()
        self.assertEqual(len(orders), 5)
        self.assertEqual({o.status for o in orders}, set(VALID_ORDER_STATUSES))
        self.assertEqual(len({o.order_number for o in orders}), 5)
        self.assertEqual(len({o.pickup_code for o in orders}), 5)
        for order in orders:
            expected_total = sum(Decimal(item.subtotal) for item in order.items)
            self.assertEqual(order.total_amount, expected_total)
            self.assertGreaterEqual(len(order.items), 1)

        # Second run creates zero duplicates
        second = runner.invoke(args=["seed-db"])
        self.assertEqual(second.exit_code, 0)
        self.assertIn("customers_created=0, products_created=0, orders_created=0", second.output)
        self.assertEqual(User.query.count(), 3)
        self.assertEqual(Product.query.count(), 6)
        self.assertEqual(Order.query.count(), 5)

        # Admin dashboard displays seeded orders and low-stock products
        self.client.post(
            "/auth/login",
            data={"email": "admin@email", "password": "admin123"},
        )
        dash = self.client.get("/admin/dashboard")
        self.assertEqual(dash.status_code, 200)
        self.assertIn(b"Data Structures &amp; Algorithms", dash.data)
        self.assertIn(b"Ralphie Campus Cap", dash.data)
        self.assertIn(b"ORD-SEED-1001", dash.data)

    def test_seed_db_reuses_existing_admin(self):
        existing_admin = User(
            name="Existing Admin",
            email="existing.admin@campus.edu",
            role=ROLE_ADMIN,
            is_active=True,
        )
        existing_admin.set_password("ExistingPass123!")
        db.session.add(existing_admin)
        db.session.commit()

        self.app.config["DEBUG"] = True
        self.app.debug = True
        runner = self.app.test_cli_runner()
        result = runner.invoke(args=["seed-db"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("admin=existing.admin@campus.edu (created=False)", result.output)
        self.assertEqual(User.query.filter_by(role=ROLE_ADMIN).count(), 1)
        db.session.refresh(existing_admin)
        self.assertTrue(existing_admin.check_password("ExistingPass123!"))


if __name__ == "__main__":
    unittest.main()
