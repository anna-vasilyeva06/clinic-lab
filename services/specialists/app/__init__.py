from flask import Flask

from app.config import Config
from app.extensions import db
from common.flask_support import setup_service_app


def create_app(config_object=None, **config_overrides):
    app = Flask(__name__)
    app.config.from_object(config_object or Config)
    app.config.update(config_overrides)

    db.init_app(app)
    setup_service_app(app)

    from app import models  # noqa: F401
    from app.api.health import bp as health_bp
    from app.api.internal import bp as internal_bp
    from app.api.slots import bp as slots_bp
    from app.api.specialists import bp as specialists_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(specialists_bp)
    app.register_blueprint(slots_bp)
    app.register_blueprint(internal_bp)

    if app.config.get("INIT_DB") or app.config.get("TESTING"):
        with app.app_context():
            db.create_all()
            if app.config.get("INIT_DB"):
                from app.seed import ensure_demo_data

                ensure_demo_data()

    return app
