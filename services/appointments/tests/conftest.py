import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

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
        SPECIALISTS_SERVICE_URL="http://specialists.test",
        NOTIFICATIONS_SERVICE_URL="http://notifications.test",
        REQUEST_TIMEOUT_SECONDS=1,
    )
    with application.app_context():
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def logged_in_patient(client):
    """Старые тесты записи работают от имени обычного аккаунта."""
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Иванов Иван Иванович",
            "phone": "+7 999 000-11-22",
            "email": "suite.patient@example.test",
            "password": "patient123",
        },
    )
    assert resp.status_code == 201
    yield resp.get_json()
    client.post("/api/v1/auth/logout")


@pytest.fixture()
def slot_times():
    start = datetime.now(timezone.utc) + timedelta(days=5)
    start = start.replace(minute=0, second=0, microsecond=0)
    end = start + timedelta(minutes=30)
    return start, end


@pytest.fixture()
def mock_specialists(slot_times):
    start, end = slot_times
    slot = {
        "id": 10,
        "specialist_id": 1,
        "starts_at": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ends_at": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "available",
        "appointment_id": None,
    }
    specialist = {
        "id": 1,
        "display_name": "Учебный Специалист",
        "specialty_code": "therapist",
        "office_code": "OFFICE-TEST-101",
        "status": "active",
    }

    with (
        patch("app.clients.get_slot", return_value=slot) as get_slot,
        patch("app.clients.get_specialist", return_value=specialist) as get_specialist,
        patch(
            "app.clients.book_slot",
            return_value={**slot, "status": "booked", "appointment_id": 1},
        ) as book_slot,
        patch(
            "app.clients.release_slot",
            return_value={**slot, "status": "available", "appointment_id": None},
        ) as release_slot,
        patch(
            "app.clients.get_reservation",
            return_value={"reserved": False, "slot": None},
        ) as get_reservation,
        patch("app.clients.send_notification", return_value=True) as send_notification,
    ):
        yield {
            "slot": slot,
            "specialist": specialist,
            "get_slot": get_slot,
            "get_specialist": get_specialist,
            "book_slot": book_slot,
            "release_slot": release_slot,
            "get_reservation": get_reservation,
            "send_notification": send_notification,
        }
