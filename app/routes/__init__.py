from app.routes.admin import admin_bp
from app.routes.auth import auth_bp
from app.routes.customer import customer_bp
from app.routes.main import main_bp


def register_blueprints(app):
    """Register application route blueprints."""
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp)
