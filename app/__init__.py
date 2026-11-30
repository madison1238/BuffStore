import os

from flask import Flask

from app.extensions import csrf, db, login_manager, migrate
from app.routes import register_blueprints
from config import DevelopmentConfig, config_by_name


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
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        # Replaced in Phase 2 once the User model is implemented.
        return None

    register_blueprints(app)

    return app
