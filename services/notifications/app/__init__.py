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
    from app.api.events import bp as events_bp
    from app.api.health import bp as health_bp
    from app.api.notifications import bp as notifications_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(notifications_bp)

    if app.config.get("INIT_DB") or app.config.get("TESTING"):
        with app.app_context():
            db.create_all()

    return app
