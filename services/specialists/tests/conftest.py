import os
import sys
from pathlib import Path

import pytest

_COMMON = Path(__file__).resolve().parents[3] / "packages" / "common"
if str(_COMMON) not in sys.path:
    sys.path.insert(0, str(_COMMON))

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")

from app import create_app
from app.extensions import db


@pytest.fixture()
def app(tmp_path):
    # Файловая БД даёт каждому потоку отдельное соединение: общий in-memory
    # StaticPool некорректно эмулирует конкуренцию за слот.
    database_uri = f"sqlite+pysqlite:///{tmp_path / 'specialists.db'}"
    application = create_app(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=database_uri,
        SQLALCHEMY_ENGINE_OPTIONS={
            "connect_args": {"check_same_thread": False, "timeout": 30}
        },
    )
    with application.app_context():
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def future_slot_payload():
    from datetime import datetime, timedelta, timezone

    start = datetime.now(timezone.utc) + timedelta(days=2)
    start = start.replace(minute=0, second=0, microsecond=0)
    end = start + timedelta(minutes=30)
    return {
        "starts_at": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ends_at": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
