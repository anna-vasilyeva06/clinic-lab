from unittest.mock import patch

import pytest

from app.clients import SpecialistsClientError, TimeoutClientError

pytestmark = pytest.mark.usefixtures("logged_in_patient")


def _payload(ref="APPOINTMENT-TEST-001", patient="patient-test-001", slot_id=10):
    return {
        "appointment_reference": ref,
        "patient_reference": patient,
        "slot_id": slot_id,
    }


def _patient_payload(
    ref="APPOINTMENT-TEST-010",
    name="Иванов Иван Иванович",
    phone="+7 (999) 123-45-67",
    slot_id=10,
):
    return {
        "appointment_reference": ref,
        "patient_name": name,
        "patient_phone": phone,
        "slot_id": slot_id,
    }


def test_successful_booking_and_snapshot(client, mock_specialists):
    resp = client.post("/api/v1/appointments", json=_payload())
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["status"] == "confirmed"
    assert body["specialty_snapshot"] == "therapist"
    assert body["office_snapshot"] == "OFFICE-TEST-101"
    assert "diagnosis" not in body
    mock_specialists["send_notification"].assert_called()


def test_reject_busy_slot(client, mock_specialists):
    mock_specialists["book_slot"].side_effect = SpecialistsClientError(
        "SLOT_ALREADY_BOOKED", "Выбранное время уже занято", 409
    )
    resp = client.post("/api/v1/appointments", json=_payload())
    assert resp.status_code == 409
    assert resp.get_json()["status"] == "rejected"


def test_patient_overlap(client, mock_specialists):
    first = client.post("/api/v1/appointments", json=_payload())
    assert first.status_code == 201
    second = client.post(
        "/api/v1/appointments",
        json=_payload(ref="APPOINTMENT-TEST-002", slot_id=11),
    )
    assert second.status_code == 409
    assert second.get_json()["error"]["code"] == "PATIENT_OVERLAP"


def test_booking_after_cancel(client, mock_specialists):
    created = client.post("/api/v1/appointments", json=_payload()).get_json()
    cancel = client.post(f"/api/v1/appointments/{created['id']}/cancel")
    assert cancel.status_code == 200
    assert cancel.get_json()["status"] == "cancelled"

    again = client.post(
        "/api/v1/appointments",
        json=_payload(ref="APPOINTMENT-TEST-003"),
    )
    assert again.status_code == 201
    assert again.get_json()["status"] == "confirmed"


def test_confirmation_unknown_on_timeout(client, mock_specialists):
    mock_specialists["book_slot"].side_effect = TimeoutClientError(
        "SPECIALISTS_TIMEOUT", "Таймаут Specialists"
    )
    resp = client.post("/api/v1/appointments", json=_payload())
    assert resp.status_code == 202
    assert resp.get_json()["status"] == "confirmation_unknown"


def test_patient_history(client, mock_specialists):
    client.post("/api/v1/appointments", json=_payload())
    resp = client.get("/api/v1/patients/patient-test-001/appointments")
    assert resp.status_code == 200
    assert len(resp.get_json()["items"]) == 1


def test_cancellation_pending(client, mock_specialists):
    created = client.post("/api/v1/appointments", json=_payload()).get_json()
    mock_specialists["release_slot"].side_effect = SpecialistsClientError(
        "SPECIALISTS_UNAVAILABLE", "Specialists недоступен"
    )
    resp = client.post(f"/api/v1/appointments/{created['id']}/cancel")
    assert resp.status_code == 202
    assert resp.get_json()["status"] == "cancellation_pending"


def test_repeat_cancel_no_duplicate_event(client, mock_specialists):
    created = client.post("/api/v1/appointments", json=_payload()).get_json()
    client.post(f"/api/v1/appointments/{created['id']}/cancel")
    calls_before = mock_specialists["send_notification"].call_count
    again = client.post(f"/api/v1/appointments/{created['id']}/cancel")
    assert again.status_code == 200
    assert again.get_json()["status"] == "cancelled"
    assert mock_specialists["send_notification"].call_count == calls_before


def test_no_medical_fields_in_model(client, mock_specialists):
    resp = client.post(
        "/api/v1/appointments",
        json={**_payload(), "diagnosis": "secret"},
    )
    assert resp.status_code == 400


def test_notification_failure_keeps_confirmed(client, mock_specialists):
    mock_specialists["send_notification"].return_value = False
    resp = client.post("/api/v1/appointments", json=_payload())
    assert resp.status_code == 201
    assert resp.get_json()["status"] == "confirmed"


def test_booking_with_patient_name_and_phone(client, mock_specialists):
    resp = client.post("/api/v1/appointments", json=_patient_payload())
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["patient_name"] == "Иванов Иван Иванович"
    assert body["patient_phone"] == "79991234567"
    assert body["patient_reference"] == "patient-79991234567"

    history = client.get("/api/v1/patients/patient-79991234567/appointments")
    assert len(history.get_json()["items"]) == 1


def test_overlap_for_same_phone_in_different_format(client, mock_specialists):
    first = client.post("/api/v1/appointments", json=_patient_payload())
    assert first.status_code == 201
    second = client.post(
        "/api/v1/appointments",
        json=_patient_payload(
            ref="APPOINTMENT-TEST-011",
            phone="8 999 123-45-67",
            slot_id=11,
        ),
    )
    assert second.status_code == 409
    assert second.get_json()["error"]["code"] == "PATIENT_OVERLAP"


def test_patient_name_and_phone_are_required(client, mock_specialists):
    resp = client.post(
        "/api/v1/appointments",
        json={
            "appointment_reference": "APPOINTMENT-TEST-012",
            "slot_id": 10,
        },
    )
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_invalid_phone_is_rejected(client, mock_specialists):
    resp = client.post(
        "/api/v1/appointments",
        json=_patient_payload(phone="123"),
    )
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_invalid_name_is_rejected(client, mock_specialists):
    resp = client.post(
        "/api/v1/appointments",
        json=_patient_payload(name="12345"),
    )
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "VALIDATION_ERROR"
