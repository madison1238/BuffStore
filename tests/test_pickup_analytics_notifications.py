import os
import unittest
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models import (
    ORDER_STATUS_CANCELLED,
    ORDER_STATUS_PICKED_UP,
    ORDER_STATUS_PLACED,
    ORDER_STATUS_READY,
    ROLE_ADMIN,
    ROLE_CUSTOMER,
    Notification,
    Order,
    OrderItem,
    Product,
    User,
)
from app.services.analytics_service import get_dashboard_analytics
from app.services.notification_service import (
    create_low_stock_notification,
    create_new_order_notification,
)


class PickupAnalyticsNotificationsTestCase(unittest.TestCase):
    """Tests for Phase 7 pickup verification, analytics, and notifications."""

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

        self.admin = self._create_user("Admin", "admin@campus.edu", ROLE_ADMIN)
        self.customer = self._create_user("Customer", "cust@campus.edu", ROLE_CUSTOMER)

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

    def _create_product(self, name, price, qty, is_active=True):
        product = Product(
            name=name,
            description=f"{name} desc",
            price=Decimal(price),
            category="Textbooks",
            inventory_quantity=qty,
            is_active=is_active,
        )
        db.session.add(product)
        db.session.commit()
        return product

    def _create_order(self, order_num, pickup_code, status, items):
        total = sum(Decimal(p.price) * qty for p, qty in items)
        order = Order(
            order_number=order_num,
            user_id=self.customer.id,
            pickup_code=pickup_code,
            status=status,
            total_amount=total,
        )
        db.session.add(order)
        for product, qty in items:
            db.session.add(
                OrderItem(
                    order=order,
                    product_id=product.id,
                    product_name=product.name,
                    unit_price=Decimal(product.price),
                    quantity=qty,
                    subtotal=Decimal(product.price) * qty,
                )
            )
        db.session.commit()
        return order

    def _login(self, email):
        return self.client.post(
            "/auth/login",
            data={"email": email, "password": "Password123!"},
            follow_redirects=True,
        )

    def test_pickup_verification_and_reuse_prevention(self):
        p = self._create_product("Book A", "20.00", 10)
        ready_order = self._create_order("ORD-READY", "BUFF-AAA111", ORDER_STATUS_READY, [(p, 1)])
        placed_order = self._create_order("ORD-PLACED", "BUFF-BBB222", ORDER_STATUS_PLACED, [(p, 1)])
        cancelled_order = self._create_order("ORD-CANCEL", "BUFF-CCC333", ORDER_STATUS_CANCELLED, [(p, 1)])

        # Customer cannot access pickup verification
        self._login("cust@campus.edu")
        self.assertEqual(self.client.get("/admin/pickup").status_code, 403)
        self.assertEqual(
            self.client.post("/admin/pickup", data={"pickup_code": "BUFF-AAA111"}).status_code,
            403,
        )
        self.client.post("/auth/logout")

        # Admin verifies Ready order (case-insensitive input)
        self._login("admin@campus.edu")
        ok_resp = self.client.post(
            "/admin/pickup",
            data={"pickup_code": " buff-aaa111 "},
            follow_redirects=True,
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertIn(b"Pickup verified!", ok_resp.data)
        db.session.refresh(ready_order)
        self.assertEqual(ready_order.status, ORDER_STATUS_PICKED_UP)

        # Reuse of same pickup code is rejected
        reuse_resp = self.client.post(
            "/admin/pickup",
            data={"pickup_code": "BUFF-AAA111"},
            follow_redirects=True,
        )
        self.assertIn(b"already been picked up", reuse_resp.data)

        # Invalid code rejected
        invalid_resp = self.client.post(
            "/admin/pickup",
            data={"pickup_code": "BUFF-NOPE"},
            follow_redirects=True,
        )
        self.assertIn(b"No order found", invalid_resp.data)

        # Placed (not ready) order rejected
        not_ready_resp = self.client.post(
            "/admin/pickup",
            data={"pickup_code": placed_order.pickup_code},
            follow_redirects=True,
        )
        self.assertIn(b"Ready for Pick Up", not_ready_resp.data)

        # Cancelled order rejected
        cancel_resp = self.client.post(
            "/admin/pickup",
            data={"pickup_code": cancelled_order.pickup_code},
            follow_redirects=True,
        )
        self.assertIn(b"was cancelled", cancel_resp.data)

    def test_analytics_and_low_stock_reporting(self):
        p1 = self._create_product("Item 1", "10.00", 2)   # low stock
        p2 = self._create_product("Item 2", "20.00", 4)   # low stock
        p3 = self._create_product("Item 3", "30.00", 5)   # in stock (not < 5)
        p4 = self._create_product("Item 4", "40.00", 10)
        p5 = self._create_product("Item 5", "50.00", 10)
        p6 = self._create_product("Item 6", "60.00", 10)
        p_inactive = self._create_product("Inactive Low", "15.00", 1, is_active=False)

        self._create_order("ORD-1", "BUFF-1", ORDER_STATUS_PICKED_UP, [(p1, 6), (p2, 5), (p3, 4)])
        self._create_order("ORD-2", "BUFF-2", ORDER_STATUS_PLACED, [(p4, 3), (p5, 2), (p6, 1)])
        # Cancelled order should NOT count toward revenue or top-selling
        self._create_order("ORD-3", "BUFF-3", ORDER_STATUS_CANCELLED, [(p6, 99)])

        analytics = get_dashboard_analytics()
        # Revenue = (6*10 + 5*20 + 4*30) + (3*40 + 2*50 + 1*60) = 280 + 280 = 560.00
        self.assertEqual(analytics["total_revenue"], Decimal("560.00"))
        self.assertEqual(analytics["total_orders"], 3)

        top_names = [row["product_name"] for row in analytics["top_products"]]
        self.assertEqual(top_names, ["Item 1", "Item 2", "Item 3", "Item 4", "Item 5"])

        low_stock_names = [p.name for p in analytics["low_stock_products"]]
        self.assertEqual(low_stock_names, ["Item 1", "Item 2"])
        self.assertNotIn(p_inactive.name, low_stock_names)

        # Dashboard renders analytics
        self._login("admin@campus.edu")
        dash = self.client.get("/admin/dashboard")
        self.assertEqual(dash.status_code, 200)
        self.assertIn(b"$560.00", dash.data)
        self.assertIn(b"Item 1", dash.data)

    def test_notifications_deduplication_and_mark_read(self):
        p = self._create_product("Low Stock Item", "15.00", 2)
        order = self._create_order("ORD-NOTIF", "BUFF-N1", ORDER_STATUS_PLACED, [(p, 1)])

        # Calling twice must not create duplicate unread low-stock or new-order notifications
        create_new_order_notification(order, self.customer.name)
        create_new_order_notification(order, self.customer.name)
        create_low_stock_notification(p)
        create_low_stock_notification(p)
        db.session.commit()

        self.assertEqual(Notification.query.filter_by(notification_type="new_order").count(), 1)
        self.assertEqual(Notification.query.filter_by(notification_type="low_stock").count(), 1)

        self._login("admin@campus.edu")
        dash = self.client.get("/admin/dashboard")
        self.assertIn(b"ORD-NOTIF", dash.data)
        self.assertIn(b"Low Stock Item", dash.data)

        self.client.post("/admin/notifications/read-all", follow_redirects=True)
        self.assertEqual(Notification.query.filter_by(is_read=False).count(), 0)


if __name__ == "__main__":
    unittest.main()
