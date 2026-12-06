from datetime import datetime, timedelta, timezone
import pytest
from sqlalchemy.pool import StaticPool

@pytest.fixture()
def appointments_app(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+pysqlite:///{tmp_path}/appt.db")
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    service_dir = str(root / "services" / "appointments")
    common_dir = str(root / "packages" / "common")
    for path in (common_dir, service_dir):
        if path not in sys.path:
            sys.path.insert(0, path)
    for key in list(sys.modules):
        if key == "app" or key.startswith("app."):
            del sys.modules[key]
    from app import create_app
    from app.extensions import db
    application = create_app(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=f"sqlite+pysqlite:///{tmp_path}/appt.db",
        SQLALCHEMY_ENGINE_OPTIONS={
            "connect_args": {"check_same_thread": False},
            "poolclass": StaticPool,
        },
        SPECIALISTS_SERVICE_URL="http://specialists.test",
        NOTIFICATIONS_SERVICE_URL="http://notifications.test",
        REQUEST_TIMEOUT_SECONDS=2,
    )
    with application.app_context():
        yield application
        db.session.remove()

def test_create_conflict_notify_cancel_rebook(appointments_app, monkeypatch):
    from app import clients
    from app.clients import SpecialistsClientError

    start = datetime.now(timezone.utc) + timedelta(days=9)
    start = start.replace(minute=0, second=0, microsecond=0)
    end = start + timedelta(minutes=30)
    starts = start.strftime("%Y-%m-%dT%H:%M:%SZ")
    ends = end.strftime("%Y-%m-%dT%H:%M:%SZ")
    state = {
        "slot_status": "available",
        "appointment_id": None,
        "notifications": [],
    }
    def get_slot(slot_id):
        return {
            "id": slot_id,
            "specialist_id": 1,
            "starts_at": starts,
            "ends_at": ends,
            "status": state["slot_status"],
            "appointment_id": state["appointment_id"],
        }
    def get_specialist(specialist_id):
        return {
            "id": specialist_id,
            "display_name": "Учебный Специалист",
            "specialty_code": "therapist",
            "office_code": "OFFICE-TEST-101",
            "status": "active",
        }
    def book_slot(slot_id, appointment_id):
        if state["slot_status"] != "available":
            raise SpecialistsClientError(
                "SLOT_ALREADY_BOOKED", "Выбранное время уже занято", 409
            )
        state["slot_status"] = "booked"
        state["appointment_id"] = appointment_id
        return get_slot(slot_id)

    def release_slot(slot_id, appointment_id):
        if state["appointment_id"] in (None, appointment_id):
            state["slot_status"] = "available"
            state["appointment_id"] = None
        return get_slot(slot_id)

    def send_notification(path, payload):
        state["notifications"].append((path, payload))
        return True

    monkeypatch.setattr(clients, "get_slot", get_slot)
    monkeypatch.setattr(clients, "get_specialist", get_specialist)
    monkeypatch.setattr(clients, "book_slot", book_slot)
    monkeypatch.setattr(clients, "release_slot", release_slot)
    monkeypatch.setattr(clients, "send_notification", send_notification)

    client = appointments_app.test_client()
    registered = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Интеграционный Пациент",
            "phone": "+7 999 000-00-01",
            "email": "integration@example.test",
            "password": "integration123",
        },
    )
    assert registered.status_code == 201

    first = client.post(
        "/api/v1/appointments",
        json={
            "appointment_reference": "APPOINTMENT-TEST-100",
            "patient_reference": "patient-test-100",
            "slot_id": 10,
        },
    )
    assert first.status_code == 201
    first_body = first.get_json()
    assert first_body["status"] == "confirmed"
    assert state["slot_status"] == "booked"
    assert any("confirmed" in p for p, _ in state["notifications"])
    conflict = client.post(
        "/api/v1/appointments",
        json={
            "appointment_reference": "APPOINTMENT-TEST-101",
            "patient_reference": "patient-test-101",
            "slot_id": 10,
        },
    )
    assert conflict.status_code == 409
    assert conflict.get_json()["status"] == "rejected"
    cancel = client.post(f"/api/v1/appointments/{first_body['id']}/cancel")
    assert cancel.status_code == 200
    assert cancel.get_json()["status"] == "cancelled"
    assert state["slot_status"] == "available"
    assert any("cancelled" in p for p, _ in state["notifications"])
    notify_count = len(state["notifications"])
    client.post(f"/api/v1/appointments/{first_body['id']}/cancel")
    assert len(state["notifications"]) == notify_count

    second = client.post(
        "/api/v1/appointments",
        json={
            "appointment_reference": "APPOINTMENT-TEST-102",
            "patient_reference": "patient-test-102",
            "slot_id": 10,
        },
    )
    assert second.status_code == 201
    assert second.get_json()["status"] == "confirmed"
    assert state["slot_status"] == "booked"
