import os
import sys
from pathlib import Path

import pytest
from sqlalchemy.pool import StaticPool

_COMMON = Path(__file__).resolve().parents[3] / "packages" / "common"
if str(_COMMON) not in sys.path:
    sys.path.insert(0, str(_COMMON))

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

from app import create_app
from app.extensions import db


@pytest.fixture()
def app():
    application = create_app(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite+pysqlite:///:memory:",
        SQLALCHEMY_ENGINE_OPTIONS={
            "connect_args": {"check_same_thread": False},
            "poolclass": StaticPool,
        },
    )
    with application.app_context():
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()
