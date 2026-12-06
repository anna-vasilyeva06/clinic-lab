from concurrent.futures import ThreadPoolExecutor

from tests.test_specialists import create_specialist


def _create_slot(client, future_slot_payload):
    specialist = create_specialist(client).get_json()
    slot = client.post(
        f"/api/v1/specialists/{specialist['id']}/slots",
        json=future_slot_payload,
    ).get_json()
    return specialist, slot


def test_successful_booking(client, future_slot_payload):
    _, slot = _create_slot(client, future_slot_payload)
    resp = client.post(
        f"/internal/v1/slots/{slot['id']}/book",
        json={"appointment_id": 15},
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "booked"
    assert body["appointment_id"] == 15


def test_reject_second_booking(client, future_slot_payload):
    _, slot = _create_slot(client, future_slot_payload)
    client.post(f"/internal/v1/slots/{slot['id']}/book", json={"appointment_id": 1})
    resp = client.post(
        f"/internal/v1/slots/{slot['id']}/book",
        json={"appointment_id": 2},
    )
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "SLOT_ALREADY_BOOKED"


def test_idempotent_booking(client, future_slot_payload):
    _, slot = _create_slot(client, future_slot_payload)
    first = client.post(
        f"/internal/v1/slots/{slot['id']}/book",
        json={"appointment_id": 42},
    )
    second = client.post(
        f"/internal/v1/slots/{slot['id']}/book",
        json={"appointment_id": 42},
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.get_json() == second.get_json()


def test_reject_inactive_specialist(client, future_slot_payload):
    specialist = create_specialist(client).get_json()
    slot = client.post(
        f"/api/v1/specialists/{specialist['id']}/slots",
        json=future_slot_payload,
    ).get_json()
    client.put(
        f"/api/v1/specialists/{specialist['id']}/status",
        json={"status": "on_leave"},
    )
    resp = client.post(
        f"/internal/v1/slots/{slot['id']}/book",
        json={"appointment_id": 7},
    )
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "SPECIALIST_NOT_ACTIVE"


def test_release_and_rerelease(client, future_slot_payload):
    _, slot = _create_slot(client, future_slot_payload)
    client.post(f"/internal/v1/slots/{slot['id']}/book", json={"appointment_id": 9})
    first = client.post(
        f"/internal/v1/slots/{slot['id']}/release",
        json={"appointment_id": 9},
    )
    second = client.post(
        f"/internal/v1/slots/{slot['id']}/release",
        json={"appointment_id": 9},
    )
    assert first.status_code == 200
    assert first.get_json()["status"] == "available"
    assert second.status_code == 200
    assert second.get_json()["status"] == "available"


def test_reservation_lookup(client, future_slot_payload):
    _, slot = _create_slot(client, future_slot_payload)
    client.post(f"/internal/v1/slots/{slot['id']}/book", json={"appointment_id": 11})
    resp = client.get("/internal/v1/appointments/11/slot-reservation")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["reserved"] is True
    assert body["slot"]["id"] == slot["id"]


def test_concurrent_booking(app, client, future_slot_payload):
    _, slot = _create_slot(client, future_slot_payload)
    slot_id = slot["id"]

    def book(appointment_id):
        with app.test_client() as c:
            return c.post(
                f"/internal/v1/slots/{slot_id}/book",
                json={"appointment_id": appointment_id},
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(book, i) for i in (101, 102)]
        results = [f.result() for f in futures]

    statuses = sorted(r.status_code for r in results)
    assert statuses == [200, 409]
    codes = {r.status_code: r.get_json() for r in results}
    assert codes[200]["status"] == "booked"
    assert codes[409]["error"]["code"] == "SLOT_ALREADY_BOOKED"
