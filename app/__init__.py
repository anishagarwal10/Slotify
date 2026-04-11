"""
app/__init__.py - Application Factory
Now includes Flask-Login for business authentication.
"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import config

db = SQLAlchemy()
login_manager = LoginManager()

# Where to redirect unauthenticated users trying to access protected pages
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access your dashboard."
login_manager.login_message_category = "warning"


def create_app(config_name="default"):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    db.init_app(app)
    login_manager.init_app(app)

    # Tell Flask-Login how to reload a business object from the session
    from app.models.business import Business

    @login_manager.user_loader
    def load_user(user_id):
        return Business.query.get(int(user_id))

    # Register blueprints
    from app.routes.booking import booking_bp
    from app.routes.services import services_bp
    from app.routes.slots import slots_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.auth import auth_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(booking_bp, url_prefix="/api")
    app.register_blueprint(services_bp, url_prefix="/api")
    app.register_blueprint(slots_bp, url_prefix="/api")
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    return app
