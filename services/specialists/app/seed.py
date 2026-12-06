from datetime import datetime, timedelta, timezone

from app.extensions import db
from app.models import Slot, Specialist

DEMO_SPECIALISTS = [
    {
        "display_name": "Ирина Соколова",
        "specialty_code": "therapist",
        "office_code": "101",
        "status": "active",
    },
    {
        "display_name": "Павел Орлов",
        "specialty_code": "ent",
        "office_code": "205",
        "status": "active",
    },
    {
        "display_name": "Елена Морозова",
        "specialty_code": "cardiologist",
        "office_code": "312",
        "status": "active",
    },
    {
        "display_name": "Андрей Белов",
        "specialty_code": "neurologist",
        "office_code": "118",
        "status": "active",
    },
]


def generate_slots(specialist: Specialist, *, days: int = 14, commit: bool = True) -> None:
    """Создаёт рабочие окна с 9:00 до 17:00 на ближайшие дни."""
    first_day = datetime.now(timezone.utc) + timedelta(days=1)
    first_day = first_day.replace(hour=9, minute=0, second=0, microsecond=0)

    for day in range(days):
        for step in range(16):
            starts_at = first_day + timedelta(days=day, minutes=30 * step)
            db.session.add(
                Slot(
                    specialist_id=specialist.id,
                    starts_at=starts_at,
                    ends_at=starts_at + timedelta(minutes=30),
                    status="available",
                    appointment_id=None,
                )
            )
    if commit:
        db.session.commit()


def ensure_demo_data() -> None:
    """Заполняет БД демо-врачами при первом запуске, без внешнего сидера."""
    if Specialist.query.count():
        return
    for payload in DEMO_SPECIALISTS:
        specialist = Specialist(**payload)
        db.session.add(specialist)
        db.session.flush()
        generate_slots(specialist, commit=False)
    db.session.commit()
