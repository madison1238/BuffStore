import os
import unittest
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import ROLE_ADMIN, ROLE_CUSTOMER, CartItem, Product, User


class CatalogAndCartTestCase(unittest.TestCase):
    """Tests for Phase 4 customer product catalog and shopping cart."""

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

        self.textbook = self._create_product(
            "Intro to Algorithms", "79.99", "Textbooks", 10, is_active=True
        )
        self.hoodie = self._create_product(
            "Buffs Hoodie", "45.00", "Clothing", 3, is_active=True
        )
        self.goggles = self._create_product(
            "Safety Goggles", "12.50", "Lab Supplies", 0, is_active=True
        )
        self.inactive_book = self._create_product(
            "Discontinued Guide", "19.99", "Textbooks", 5, is_active=False
        )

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

    def _create_product(self, name, price, category, qty, is_active=True):
        product = Product(
            name=name,
            description=f"Description for {name}",
            price=Decimal(price),
            category=category,
            inventory_quantity=qty,
            is_active=is_active,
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

    def test_catalog_displays_only_active_products_and_stock_statuses(self):
        self._login("cust@campus.edu")
        resp = self.client.get("/customer/catalog")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Intro to Algorithms", resp.data)
        self.assertIn(b"Buffs Hoodie", resp.data)
        self.assertIn(b"Safety Goggles", resp.data)
        self.assertNotIn(b"Discontinued Guide", resp.data)
        self.assertIn(b"In Stock", resp.data)
        self.assertIn(b"Low Stock", resp.data)
        self.assertIn(b"Out of Stock", resp.data)

    def test_catalog_search_and_category_filter(self):
        self._login("cust@campus.edu")

        search_resp = self.client.get("/customer/catalog?q=Hoodie")
        self.assertEqual(search_resp.status_code, 200)
        self.assertIn(b"Buffs Hoodie", search_resp.data)
        self.assertNotIn(b"Intro to Algorithms", search_resp.data)

        cat_resp = self.client.get("/customer/catalog?category=Lab+Supplies")
        self.assertEqual(cat_resp.status_code, 200)
        self.assertIn(b"Safety Goggles", cat_resp.data)
        self.assertNotIn(b"Buffs Hoodie", cat_resp.data)

        # Verify Buff Apparel and Devices options are present and filterable
        self.assertIn(b'<option value="Buff Apparel"', cat_resp.data)
        self.assertIn(b'<option value="Devices"', cat_resp.data)

        apparel = self._create_product("Campus Cap", "24.50", "Buff Apparel", 5)
        apparel_resp = self.client.get("/customer/catalog?category=Buff+Apparel")
        self.assertEqual(apparel_resp.status_code, 200)
        self.assertIn(apparel.name.encode(), apparel_resp.data)
        self.assertNotIn(b"Intro to Algorithms", apparel_resp.data)

    def test_product_detail_and_inactive_returns_404(self):
        self._login("cust@campus.edu")

        resp = self.client.get(f"/customer/products/{self.textbook.id}")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Intro to Algorithms", resp.data)
        self.assertIn(b"$79.99", resp.data)

        inactive_resp = self.client.get(f"/customer/products/{self.inactive_book.id}")
        self.assertEqual(inactive_resp.status_code, 404)

    def test_add_update_remove_cart_and_subtotal_calculation(self):
        self._login("cust@campus.edu")

        # Add 2 textbooks ($79.99 * 2 = $159.98) and 1 hoodie ($45.00)
        resp1 = self.client.post(
            f"/customer/cart/add/{self.textbook.id}",
            data={"quantity": "2"},
            follow_redirects=True,
        )
        self.assertEqual(resp1.status_code, 200)
        self.assertIn(b"Added 2 x", resp1.data)

        self.client.post(
            f"/customer/cart/add/{self.hoodie.id}",
            data={"quantity": "1"},
            follow_redirects=True,
        )

        cart_resp = self.client.get("/customer/cart")
        self.assertEqual(cart_resp.status_code, 200)
        self.assertIn(b"$159.98", cart_resp.data)
        self.assertIn(b"$204.98", cart_resp.data)

        # Update textbook quantity to 1 -> subtotal becomes $79.99 + $45.00 = $124.99
        textbook_item = CartItem.query.filter_by(product_id=self.textbook.id).first()
        update_resp = self.client.post(
            f"/customer/cart/update/{textbook_item.id}",
            data={"quantity": "1"},
            follow_redirects=True,
        )
        self.assertEqual(update_resp.status_code, 200)
        self.assertIn(b"$124.99", update_resp.data)

        # Remove hoodie -> subtotal becomes $79.99
        hoodie_item = CartItem.query.filter_by(product_id=self.hoodie.id).first()
        remove_resp = self.client.post(
            f"/customer/cart/remove/{hoodie_item.id}",
            follow_redirects=True,
        )
        self.assertEqual(remove_resp.status_code, 200)
        self.assertIn(b"Removed &#39;Buffs Hoodie&#39; from your cart.", remove_resp.data)
        self.assertIn(b"$79.99", remove_resp.data)

        after_remove = self.client.get("/customer/cart")
        self.assertNotIn(b"Buffs Hoodie", after_remove.data)

    def test_inventory_and_inactive_product_restrictions(self):
        self._login("cust@campus.edu")

        # Cannot add out-of-stock product
        oos_resp = self.client.post(
            f"/customer/cart/add/{self.goggles.id}",
            data={"quantity": "1"},
            follow_redirects=True,
        )
        self.assertIn(b"currently out of stock", oos_resp.data)

        # Cannot add inactive product
        inactive_resp = self.client.post(
            f"/customer/cart/add/{self.inactive_book.id}",
            data={"quantity": "1"},
            follow_redirects=True,
        )
        self.assertIn(b"not available for purchase", inactive_resp.data)

        # Cannot exceed inventory (hoodie has 3)
        over_resp = self.client.post(
            f"/customer/cart/add/{self.hoodie.id}",
            data={"quantity": "4"},
            follow_redirects=True,
        )
        self.assertIn(b"Only 3 unit(s)", over_resp.data)

        # Add 2, then try updating to 4
        self.client.post(
            f"/customer/cart/add/{self.hoodie.id}",
            data={"quantity": "2"},
        )
        item = CartItem.query.filter_by(product_id=self.hoodie.id).first()
        update_over = self.client.post(
            f"/customer/cart/update/{item.id}",
            data={"quantity": "4"},
            follow_redirects=True,
        )
        self.assertIn(b"Only 3 unit(s)", update_over.data)
        db.session.refresh(item)
        self.assertEqual(item.quantity, 2)

    def test_customer_access_restrictions(self):
        # Unauthenticated users redirect to login
        self.assertEqual(self.client.get("/customer/catalog").status_code, 302)
        self.assertEqual(self.client.get("/customer/cart").status_code, 302)

        # Admin cannot access customer catalog/cart
        self._login("admin@campus.edu")
        self.assertEqual(self.client.get("/customer/catalog").status_code, 403)
        self.assertEqual(self.client.get("/customer/cart").status_code, 403)
        self.client.post("/auth/logout")

        # One customer cannot modify another customer's cart item
        self._login("cust@campus.edu")
        self.client.post(f"/customer/cart/add/{self.textbook.id}", data={"quantity": "1"})
        cust_item = CartItem.query.filter_by(product_id=self.textbook.id).first()
        self.client.post("/auth/logout")

        self._login("other@campus.edu")
        other_remove = self.client.post(
            f"/customer/cart/remove/{cust_item.id}",
            follow_redirects=True,
        )
        self.assertIn(b"Cart item not found", other_remove.data)
        self.assertIsNotNone(db.session.get(CartItem, cust_item.id))


if __name__ == "__main__":
    unittest.main()
