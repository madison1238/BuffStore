import os
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import text

from app import create_app
from app.extensions import csrf, db, login_manager, migrate


class AppFoundationTestCase(unittest.TestCase):
    """Tests for Phase 1 Flask application foundation."""

    def setUp(self):
        self.app = create_app(
            config_name="testing",
            test_config={
                "SECRET_KEY": os.urandom(24).hex(),
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            },
        )
        self.client = self.app.test_client()

    def test_app_factory_creates_testing_app(self):
        self.assertTrue(self.app.config["TESTING"])
        self.assertIsNotNone(self.app.config["SECRET_KEY"])

    def test_extensions_initialized(self):
        self.assertIn("sqlalchemy", self.app.extensions)
        self.assertIn("migrate", self.app.extensions)
        self.assertIn("csrf", self.app.extensions)
        self.assertEqual(self.app.login_manager, login_manager)
        self.assertIsNotNone(db)
        self.assertIsNotNone(migrate)
        self.assertIsNotNone(csrf)

    def test_homepage_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Welcome to The Buff Shop", response.data)

    def test_database_connection_works(self):
        with self.app.app_context():
            result = db.session.execute(text("SELECT 1")).scalar()
            self.assertEqual(result, 1)

    def test_default_sqlite_uses_instance_directory(self):
        default_app = create_app(config_name="development")
        expected_path = Path(default_app.root_path).parent / "instance" / "buff_shop.db"
        self.assertEqual(
            default_app.config["SQLALCHEMY_DATABASE_URI"],
            f"sqlite:///{expected_path}",
        )

    def test_missing_secret_key_raises_error(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                create_app(config_name="testing", test_config={"SECRET_KEY": None})


if __name__ == "__main__":
    unittest.main()
