import os
import sqlite3

import click
from flask import Flask, render_template
from sqlalchemy import event
from sqlalchemy.engine import Engine

from app.extensions import csrf, db, login_manager, migrate
from app.routes import register_blueprints
from config import DevelopmentConfig, config_by_name


@event.listens_for(Engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    """Enable SQLite foreign key constraint enforcement."""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_app(config_name=None, test_config=None):
    """Create and configure the Flask application instance."""
    app = Flask(__name__, instance_relative_config=True)

    env_name = config_name or os.environ.get("FLASK_ENV", "development")
    config_class = config_by_name.get(env_name, DevelopmentConfig)
    app.config.from_object(config_class)

    if test_config is not None:
        app.config.from_mapping(test_config)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY is not set. Configure SECRET_KEY in your environment or .env file."
        )

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"
    csrf.init_app(app)

    # Import models so SQLAlchemy and Flask-Migrate register all tables.
    from app import models  # noqa: F401
    from app.models import ROLE_ADMIN, User
    from app.services.auth_service import normalize_email

    @login_manager.user_loader
    def load_user(user_id):
        try:
            user = db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None
        if user is None or not user.is_active:
            return None
        return user

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    @app.cli.command("create-admin")
    @click.option("--name", prompt="Admin name", help="Full name of the administrator.")
    @click.option("--email", prompt="Admin email", help="Email address of the administrator.")
    @click.option(
        "--password",
        prompt=True,
        hide_input=True,
        confirmation_prompt=True,
        help="Password for the administrator account.",
    )
    def create_admin(name, email, password):
        """Create an initial administrator account without hardcoding credentials."""
        normalized_email = normalize_email(email)
        if len(password) < 8:
            raise click.ClickException("Password must be at least 8 characters long.")
        if User.query.filter_by(email=normalized_email).first() is not None:
            raise click.ClickException(
                f"A user with email '{normalized_email}' already exists."
            )

        admin = User(
            name=name.strip(),
            email=normalized_email,
            role=ROLE_ADMIN,
            is_active=True,
        )
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Administrator account created for {normalized_email}.")

    @app.cli.command("create-dev-admin")
    def create_dev_admin():
        """Create a test administrator account for local development only."""
        env_name = (os.environ.get("FLASK_ENV") or "development").lower()
        if not app.debug and (app.testing or env_name != "development"):
            raise click.ClickException(
                "The create-dev-admin command is only available in development mode."
            )

        dev_email = normalize_email("admin@email")
        existing = User.query.filter_by(email=dev_email).first()
        if existing is not None:
            click.echo(
                f"Account '{dev_email}' already exists. No changes were made."
            )
            return

        admin = User(
            name="Test Administrator",
            email=dev_email,
            role=ROLE_ADMIN,
            is_active=True,
        )
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Development administrator account created for '{dev_email}'.")

    @app.cli.command("seed-db")
    def seed_db():
        """Seed the development database with sample users, products, and orders."""
        env_name = (os.environ.get("FLASK_ENV") or "development").lower()
        if not app.debug and (app.testing or env_name != "development"):
            raise click.ClickException(
                "The seed-db command is only available in development mode."
            )

        from app.seed import SEED_CUSTOMERS, seed_development_data

        summary = seed_development_data()
        click.echo(
            f"Seed complete: admin={summary['admin_email']} "
            f"(created={summary['admin_created']}), "
            f"customers_created={summary['customers_created']}, "
            f"products_created={summary['products_created']}, "
            f"orders_created={summary['orders_created']}."
        )
        click.echo("Development customer accounts:")
        for cust in SEED_CUSTOMERS:
            click.echo(f"  - {cust['email']} / {cust['password']}")

    register_blueprints(app)

    return app
