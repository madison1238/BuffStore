import os
import unittest

from app import create_app
from app.extensions import db
from app.models import ROLE_ADMIN, ROLE_CUSTOMER, User


class AuthAndAuthorizationTestCase(unittest.TestCase):
    """Tests for Phase 3 authentication and role-based authorization."""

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

    def _create_user(self, email, password, role=ROLE_CUSTOMER, is_active=True):
        user = User(
            name="Test User",
            email=email,
            role=role,
            is_active=is_active,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    def test_successful_customer_registration(self):
        response = self.client.post(
            "/auth/register",
            data={
                "name": "Alice Buff",
                "email": "Alice@Campus.edu",
                "password": "Password123!",
                "confirm_password": "Password123!",
                "role": ROLE_ADMIN,  # Must be ignored by public registration
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Account created successfully", response.data)

        user = User.query.filter_by(email="alice@campus.edu").first()
        self.assertIsNotNone(user)
        self.assertEqual(user.role, ROLE_CUSTOMER)
        self.assertTrue(user.is_active)
        self.assertNotEqual(user.password_hash, "Password123!")
        self.assertTrue(user.check_password("Password123!"))
        self.assertIsNotNone(user.cart)

    def test_duplicate_email_registration_rejected(self):
        self._create_user("dup@campus.edu", "Password123!")

        response = self.client.post(
            "/auth/register",
            data={
                "name": "Duplicate User",
                "email": "DUP@campus.edu",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"An account with that email address already exists", response.data)
        self.assertEqual(User.query.filter_by(email="dup@campus.edu").count(), 1)

    def test_customer_login_and_logout(self):
        self._create_user("cust@campus.edu", "Password123!", role=ROLE_CUSTOMER)

        login_resp = self.client.post(
            "/auth/login",
            data={"email": "cust@campus.edu", "password": "Password123!"},
            follow_redirects=True,
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn(b"Customer Dashboard", login_resp.data)

        logout_resp = self.client.post("/auth/logout", follow_redirects=True)
        self.assertEqual(logout_resp.status_code, 200)
        self.assertIn(b"You have been logged out", logout_resp.data)

        # Protected page should now redirect to login
        after_logout = self.client.get("/customer/dashboard")
        self.assertEqual(after_logout.status_code, 302)
        self.assertIn("/auth/login", after_logout.headers["Location"])

    def test_invalid_login_credentials(self):
        self._create_user("cust@campus.edu", "Password123!")

        response = self.client.post(
            "/auth/login",
            data={"email": "cust@campus.edu", "password": "WrongPassword!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Invalid email or password", response.data)

    def test_disabled_account_cannot_login_or_access_routes(self):
        user = self._create_user(
            "disabled@campus.edu", "Password123!", is_active=False
        )

        response = self.client.post(
            "/auth/login",
            data={"email": "disabled@campus.edu", "password": "Password123!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Your account is disabled", response.data)

        # Even if user was active when logging in and later disabled, session is rejected.
        user.is_active = True
        db.session.commit()
        self.client.post(
            "/auth/login",
            data={"email": "disabled@campus.edu", "password": "Password123!"},
        )
        user.is_active = False
        db.session.commit()

        protected = self.client.get("/customer/dashboard")
        self.assertEqual(protected.status_code, 302)
        self.assertIn("/auth/login", protected.headers["Location"])

    def test_customer_cannot_access_admin_routes(self):
        self._create_user("cust@campus.edu", "Password123!", role=ROLE_CUSTOMER)
        self.client.post(
            "/auth/login",
            data={"email": "cust@campus.edu", "password": "Password123!"},
        )

        response = self.client.get("/admin/dashboard")
        self.assertEqual(response.status_code, 403)
        self.assertIn(b"Access Denied", response.data)

    def test_admin_login_and_access_restrictions(self):
        self._create_user("admin@campus.edu", "AdminPass123!", role=ROLE_ADMIN)

        login_resp = self.client.post(
            "/auth/login",
            data={"email": "admin@campus.edu", "password": "AdminPass123!"},
            follow_redirects=True,
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn(b"Administrator Dashboard", login_resp.data)

        cust_resp = self.client.get("/customer/dashboard")
        self.assertEqual(cust_resp.status_code, 403)

    def test_unauthenticated_access_redirects_to_login(self):
        cust_resp = self.client.get("/customer/dashboard")
        self.assertEqual(cust_resp.status_code, 302)
        self.assertIn("/auth/login", cust_resp.headers["Location"])

        admin_resp = self.client.get("/admin/dashboard")
        self.assertEqual(admin_resp.status_code, 302)
        self.assertIn("/auth/login", admin_resp.headers["Location"])

    def test_create_admin_cli_command(self):
        runner = self.app.test_cli_runner()
        result = runner.invoke(
            args=[
                "create-admin",
                "--name",
                "Store Admin",
                "--email",
                "storeadmin@campus.edu",
                "--password",
                "AdminSecret123!",
            ]
        )
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Administrator account created", result.output)

        admin = User.query.filter_by(email="storeadmin@campus.edu").first()
        self.assertIsNotNone(admin)
        self.assertEqual(admin.role, ROLE_ADMIN)
        self.assertTrue(admin.check_password("AdminSecret123!"))

    def test_create_dev_admin_cli_command_and_duplicate_prevention(self):
        # Blocked when DEBUG is False (non-development)
        prod_runner = self.app.test_cli_runner()
        blocked = prod_runner.invoke(args=["create-dev-admin"])
        self.assertNotEqual(blocked.exit_code, 0)
        self.assertIn("only available in development mode", blocked.output)

        # Allowed when DEBUG is True (development)
        self.app.config["DEBUG"] = True
        self.app.debug = True
        dev_runner = self.app.test_cli_runner()
        created = dev_runner.invoke(args=["create-dev-admin"])
        self.assertEqual(created.exit_code, 0)
        self.assertIn("Development administrator account created", created.output)

        admin = User.query.filter_by(email="admin@email").first()
        self.assertIsNotNone(admin)
        self.assertEqual(admin.role, ROLE_ADMIN)
        self.assertTrue(admin.is_active)
        self.assertTrue(admin.check_password("admin123"))

        # Duplicate invocation does not overwrite or fail
        admin.set_password("CustomPass999!")
        db.session.commit()
        duplicate = dev_runner.invoke(args=["create-dev-admin"])
        self.assertEqual(duplicate.exit_code, 0)
        self.assertIn("already exists", duplicate.output)
        db.session.refresh(admin)
        self.assertTrue(admin.check_password("CustomPass999!"))

        # Reset password back to test login and dashboard access
        admin.set_password("admin123")
        db.session.commit()
        login_resp = self.client.post(
            "/auth/login",
            data={"email": "admin@email", "password": "admin123"},
            follow_redirects=True,
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertIn(b"Administrator Dashboard", login_resp.data)

        # Ordinary customer cannot access admin routes
        self.client.post("/auth/logout")
        self._create_user("normal@campus.edu", "Password123!", role=ROLE_CUSTOMER)
        self.client.post(
            "/auth/login",
            data={"email": "normal@campus.edu", "password": "Password123!"},
        )
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 403)


if __name__ == "__main__":
    unittest.main()
