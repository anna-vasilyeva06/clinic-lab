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
    from app.api.admin import bp as admin_bp
    from app.api.appointments import bp as appointments_bp
    from app.api.auth import bp as auth_bp
    from app.api.health import bp as health_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(appointments_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    if app.config.get("INIT_DB") or app.config.get("TESTING"):
        with app.app_context():
            db.create_all()
            from app.migrations import ensure_patient_columns
            from app.services.accounts import bootstrap_admin

            ensure_patient_columns()
            bootstrap_admin()

    return app
