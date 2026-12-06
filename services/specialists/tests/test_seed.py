from app.models import Slot, Specialist
from app.seed import DEMO_SPECIALISTS, ensure_demo_data


def test_demo_data_is_created_once(app, client):
    ensure_demo_data()

    assert Specialist.query.count() == len(DEMO_SPECIALISTS)
    assert Slot.query.count() == len(DEMO_SPECIALISTS) * 14 * 16

    # Повторный запуск не дублирует врачей и расписание.
    ensure_demo_data()
    assert Specialist.query.count() == len(DEMO_SPECIALISTS)
    assert Slot.query.count() == len(DEMO_SPECIALISTS) * 14 * 16

    items = client.get("/api/v1/specialists").get_json()["items"]
    assert [item["display_name"] for item in items] == [
        item["display_name"] for item in DEMO_SPECIALISTS
    ]


def test_create_specialist_with_slots(client):
    resp = client.post(
        "/api/v1/specialists",
        json={
            "display_name": "Новый Врач",
            "specialty_code": "surgeon",
            "office_code": "220",
            "status": "active",
            "with_slots": True,
        },
    )
    assert resp.status_code == 201
    specialist_id = resp.get_json()["id"]
    assert Slot.query.filter_by(specialist_id=specialist_id).count() == 14 * 16
