from unittest.mock import patch

from app.clients import SpecialistsClientError


def _register(client, email="patient@example.test", phone="+7 999 111-22-33"):
    return client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Иванов Иван Иванович",
            "phone": phone,
            "email": email,
            "password": "patient123",
        },
    )


def _login_admin(client):
    config = client.application.config
    return client.post(
        "/api/v1/auth/login",
        json={
            "email": config["ADMIN_EMAIL"],
            "password": config["ADMIN_PASSWORD"],
        },
    )


def _appointment_payload(ref="APPOINTMENT-TEST-100", slot_id=10):
    return {
        "appointment_reference": ref,
        "patient_name": "Иванов Иван Иванович",
        "patient_phone": "+7 999 111-22-33",
        "slot_id": slot_id,
    }


def test_register_login_me_and_logout(client):
    registered = _register(client)
    assert registered.status_code == 201
    user = registered.get_json()
    assert user["role"] == "patient"
    assert "password_hash" not in user

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.get_json()["id"] == user["id"]

    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401

    again = client.post(
        "/api/v1/auth/login",
        json={"email": user["email"], "password": "patient123"},
    )
    assert again.status_code == 200
    assert again.get_json()["id"] == user["id"]


def test_invalid_credentials_and_weak_password(client):
    weak = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Иванов Иван Иванович",
            "phone": "+7 999 111-22-33",
            "email": "weak@example.test",
            "password": "123",
        },
    )
    assert weak.status_code == 400

    invalid = client.post(
        "/api/v1/auth/login",
        json={"email": "weak@example.test", "password": "12345678"},
    )
    assert invalid.status_code == 401
    assert invalid.get_json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_booking_requires_account(client, mock_specialists):
    resp = client.post("/api/v1/appointments", json=_appointment_payload())
    assert resp.status_code == 401


def test_my_appointments_and_owner_binding(client, mock_specialists):
    user = _register(client).get_json()
    created = client.post("/api/v1/appointments", json=_appointment_payload())
    assert created.status_code == 201
    body = created.get_json()
    assert body["owner_user_id"] == user["id"]
    assert body["patient_phone"] == "79991112233"

    mine = client.get("/api/v1/me/appointments")
    assert mine.status_code == 200
    assert [item["id"] for item in mine.get_json()["items"]] == [body["id"]]

    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/me/appointments").status_code == 401

    other = _register(client, email="other@example.test", phone="+7 999 444-55-66")
    assert other.status_code == 201
    mine = client.get("/api/v1/me/appointments")
    assert mine.get_json()["items"] == []
    foreign_cancel = client.post(f"/api/v1/me/appointments/{body['id']}/cancel")
    assert foreign_cancel.status_code == 404


def test_admin_guard(client):
    assert client.get("/api/v1/admin/users").status_code == 401

    assert _register(client).status_code == 201
    assert client.get("/api/v1/admin/users").status_code == 403

    assert _login_admin(client).status_code == 200
    assert client.get("/api/v1/admin/users").status_code == 200


def test_admin_create_and_delete_user(client):
    assert _login_admin(client).status_code == 200
    created = client.post(
        "/api/v1/admin/users",
        json={
            "full_name": "Петров Пётр Петрович",
            "phone": "+7 999 777-88-99",
            "email": "manager@example.test",
            "password": "manager123",
        },
    )
    assert created.status_code == 201
    user_id = created.get_json()["id"]

    users = client.get("/api/v1/admin/users").get_json()["items"]
    assert any(item["id"] == user_id for item in users)

    deleted = client.delete(f"/api/v1/admin/users/{user_id}")
    assert deleted.status_code == 200
    users = client.get("/api/v1/admin/users").get_json()["items"]
    assert all(item["id"] != user_id for item in users)


def test_admin_cannot_delete_self(client):
    assert _login_admin(client).status_code == 200
    admin_id = client.get("/api/v1/auth/me").get_json()["id"]
    resp = client.delete(f"/api/v1/admin/users/{admin_id}")
    assert resp.status_code == 409
    assert resp.get_json()["error"]["code"] == "CANNOT_DELETE_SELF"


def test_admin_specialists_endpoints(client):
    assert _login_admin(client).status_code == 200
    specialist = {
        "id": 7,
        "display_name": "Учебный Специалист",
        "specialty_code": "therapist",
        "office_code": "101",
        "status": "active",
    }
    updated = {**specialist, "display_name": "Обновлённый Специалист", "status": "on_leave"}

    with (
        patch("app.clients.list_specialists", return_value=[specialist]),
        patch("app.clients.create_specialist", return_value=specialist) as create,
        patch("app.clients.update_specialist", return_value=updated) as update,
        patch("app.clients.delete_specialist", return_value={"deleted": 7}) as delete,
    ):
        listed = client.get("/api/v1/admin/specialists")
        assert listed.status_code == 200
        assert listed.get_json()["items"] == [specialist]

        created = client.post(
            "/api/v1/admin/specialists",
            json={
                "display_name": "Учебный Специалист",
                "specialty_code": "therapist",
                "office_code": "101",
                "status": "active",
                "with_slots": True,
            },
        )
        assert created.status_code == 201
        assert create.call_args.args[0]["with_slots"] is True

        changed = client.put(
            "/api/v1/admin/specialists/7",
            json={"display_name": "Обновлённый Специалист", "status": "on_leave"},
        )
        assert changed.status_code == 200
        assert changed.get_json() == updated
        update.assert_called_once_with(
            7, {"display_name": "Обновлённый Специалист", "status": "on_leave"}
        )

        no_fields = client.put("/api/v1/admin/specialists/7", json={})
        assert no_fields.status_code == 400
        assert no_fields.get_json()["error"]["code"] == "VALIDATION_ERROR"

        removed = client.delete("/api/v1/admin/specialists/7")
        assert removed.status_code == 200
        delete.assert_called_once_with(7)


def test_admin_specialists_error_from_service(client):
    assert _login_admin(client).status_code == 200
    with patch(
        "app.clients.list_specialists",
        side_effect=SpecialistsClientError("SPECIALISTS_UNAVAILABLE", "Недоступен", 503),
    ):
        resp = client.get("/api/v1/admin/specialists")
    assert resp.status_code == 502
    assert resp.get_json()["error"]["code"] == "SPECIALISTS_UNAVAILABLE"
