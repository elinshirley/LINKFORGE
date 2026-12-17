import os
from dotenv import load_dotenv

load_dotenv()

from flask import Flask
from flask_talisman import Talisman

from config import Config
from app.extensions import db, limiter, cache, csrf
from app.models import URL, Click, User


def create_app():
    app = Flask(
        __name__,
        instance_relative_config=True
    )

    app.config.from_object(Config)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    limiter.init_app(app)
    cache.init_app(app)
    csrf.init_app(app)

    is_production = os.getenv(
        "FLASK_ENV", "development"
    ).lower() == "production"

    Talisman(
        app,
        force_https=is_production,
        strict_transport_security=is_production,
        content_security_policy=None
    )

    from app.routes.main import main_bp
    from app.routes.api import api_bp
    from app.routes.analytics import analytics_bp
    from app.routes.auth import auth_bp

    # API routes use API-key/session authentication.
    # Exempt JSON API endpoints from form-based CSRF checks.
    csrf.exempt(api_bp)

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(auth_bp)

    with app.app_context():
        db.create_all()

    return app