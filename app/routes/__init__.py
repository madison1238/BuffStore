from app.routes.main import main_bp


def register_blueprints(app):
    """Register application route blueprints."""
    app.register_blueprint(main_bp)
