EVENT = {
    "event_id": "d259ac9b-80b1-4ee8-8f07-f70a71f77e48",
    "event_type": "AppointmentConfirmed",
    "appointment_id": 15,
    "starts_at": "2026-12-01T09:00:00Z",
    "office_code": "OFFICE-TEST-101",
}


def test_create_confirmed_notification(client):
    resp = client.post("/internal/v1/events/appointment-confirmed", json=EVENT)
    assert resp.status_code == 201
    body = resp.get_json()
    assert "диагноз" not in body["text"].lower()
    assert "therapist" not in body["text"].lower()
    assert "подтверждена" in body["text"].lower()


def test_create_cancelled_notification(client):
    payload = {
        **EVENT,
        "event_id": "cancel-1",
        "event_type": "AppointmentCancelled",
    }
    resp = client.post("/internal/v1/events/appointment-cancelled", json=payload)
    assert resp.status_code == 201
    assert "отменена" in resp.get_json()["text"].lower()


def test_idempotent_event_id(client):
    first = client.post("/internal/v1/events/appointment-confirmed", json=EVENT)
    second = client.post("/internal/v1/events/appointment-confirmed", json=EVENT)
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.get_json()["id"] == second.get_json()["id"]


def test_list_notifications_newest_first(client):
    first = client.post("/internal/v1/events/appointment-confirmed", json=EVENT)
    second = client.post(
        "/internal/v1/events/appointment-cancelled",
        json={
            **EVENT,
            "event_id": "cancel-2",
            "event_type": "AppointmentCancelled",
        },
    )

    resp = client.get("/api/v1/appointments/15/notifications")
    assert resp.status_code == 200
    items = resp.get_json()["items"]
    assert [item["id"] for item in items] == [
        second.get_json()["id"],
        first.get_json()["id"],
    ]


def test_reject_invalid_event(client):
    resp = client.post(
        "/internal/v1/events/appointment-confirmed",
        json={"event_id": "x", "event_type": "Wrong"},
    )
    assert resp.status_code == 400


def test_reject_medical_fields(client):
    payload = {**EVENT, "event_id": "med-1", "diagnosis": "cold"}
    resp = client.post("/internal/v1/events/appointment-confirmed", json=payload)
    assert resp.status_code == 400
