from datetime import datetime, timedelta, timezone


def create_specialist(client, **overrides):
    payload = {
        "display_name": "Учебный Специалист",
        "specialty_code": "therapist",
        "office_code": "OFFICE-TEST-101",
        "status": "active",
    }
    payload.update(overrides)
    return client.post("/api/v1/specialists", json=payload)


def test_create_and_get_specialist(client):
    resp = create_specialist(client)
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["specialty_code"] == "therapist"

    got = client.get(f"/api/v1/specialists/{data['id']}")
    assert got.status_code == 200
    assert got.get_json()["display_name"] == "Учебный Специалист"


def test_internal_update_specialist(client):
    created = create_specialist(client).get_json()
    sid = created["id"]

    resp = client.put(
        f"/internal/v1/specialists/{sid}",
        json={
            "display_name": "Обновлённый Специалист",
            "office_code": "OFFICE-TEST-202",
            "status": "on_leave",
        },
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["display_name"] == "Обновлённый Специалист"
    assert data["office_code"] == "OFFICE-TEST-202"
    assert data["status"] == "on_leave"
    assert data["specialty_code"] == "therapist"

    got = client.get(f"/api/v1/specialists/{sid}")
    assert got.status_code == 200
    assert got.get_json()["display_name"] == "Обновлённый Специалист"


def test_internal_update_specialist_validation(client):
    created = create_specialist(client).get_json()
    sid = created["id"]

    invalid = client.put(f"/internal/v1/specialists/{sid}", json={"status": "unknown"})
    assert invalid.status_code == 400
    assert invalid.get_json()["error"]["code"] == "VALIDATION_ERROR"

    empty = client.put(f"/internal/v1/specialists/{sid}", json={"display_name": "   "})
    assert empty.status_code == 400

    missing = client.put(f"/internal/v1/specialists/{sid}", json={})
    assert missing.status_code == 400

    not_found = client.put("/internal/v1/specialists/9999", json={"status": "active"})
    assert not_found.status_code == 404
    assert not_found.get_json()["error"]["code"] == "SPECIALIST_NOT_FOUND"


def test_create_slot_and_reject_overlap(client, future_slot_payload):
    specialist = create_specialist(client).get_json()
    sid = specialist["id"]

    ok = client.post(f"/api/v1/specialists/{sid}/slots", json=future_slot_payload)
    assert ok.status_code == 201
    assert ok.get_json()["status"] == "available"

    conflict = client.post(f"/api/v1/specialists/{sid}/slots", json=future_slot_payload)
    assert conflict.status_code == 409
    assert conflict.get_json()["error"]["code"] == "SLOT_OVERLAP"


def test_adjacent_slots_allowed(client):
    specialist = create_specialist(client).get_json()
    sid = specialist["id"]
    start = datetime.now(timezone.utc) + timedelta(days=3)
    start = start.replace(minute=0, second=0, microsecond=0)
    mid = start + timedelta(minutes=30)
    end = start + timedelta(minutes=60)

    first = client.post(
        f"/api/v1/specialists/{sid}/slots",
        json={
            "starts_at": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "ends_at": mid.strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )
    second = client.post(
        f"/api/v1/specialists/{sid}/slots",
        json={
            "starts_at": mid.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "ends_at": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
    )
    assert first.status_code == 201
    assert second.status_code == 201


def test_available_schedule(client, future_slot_payload):
    specialist = create_specialist(client).get_json()
    sid = specialist["id"]
    client.post(f"/api/v1/specialists/{sid}/slots", json=future_slot_payload)
    resp = client.get(f"/api/v1/specialists/{sid}/slots?status=available")
    assert resp.status_code == 200
    assert len(resp.get_json()["items"]) == 1


def test_disabled_specialist_cannot_create_slot(client, future_slot_payload):
    specialist = create_specialist(client, status="disabled").get_json()
    resp = client.post(
        f"/api/v1/specialists/{specialist['id']}/slots",
        json=future_slot_payload,
    )
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "SPECIALIST_DISABLED"
