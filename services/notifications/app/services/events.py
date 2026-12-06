from app.errors import AppError
from app.extensions import db
from app.models import Notification
from app.timeutil import parse_datetime

CONFIRMED_TEXT = (
    "Ваша учебная запись подтверждена. Дата, время и кабинет доступны в личном кабинете."
)
CANCELLED_TEXT = (
    "Ваша учебная запись отменена. При необходимости выберите другое доступное время."
)


def upsert_event(data: dict, expected_type: str, text: str) -> tuple[Notification, int]:
    event_id = (data.get("event_id") or "").strip()
    event_type = (data.get("event_type") or "").strip()
    appointment_id = data.get("appointment_id")
    office_code = (data.get("office_code") or "").strip()

    if not event_id or not event_type:
        raise AppError("VALIDATION_ERROR", "Требуются event_id и event_type")
    if event_type != expected_type:
        raise AppError("VALIDATION_ERROR", f"Ожидался event_type={expected_type}")
    if not isinstance(appointment_id, int) or appointment_id <= 0:
        raise AppError("VALIDATION_ERROR", "Требуется целочисленный appointment_id")
    if not office_code:
        raise AppError("VALIDATION_ERROR", "Требуется office_code")

    forbidden = {"diagnosis", "complaint", "lab_result", "medical_notes"}
    if forbidden.intersection(data.keys()):
        raise AppError(
            "VALIDATION_ERROR",
            "Медицинские подробности в уведомлениях запрещены",
        )

    try:
        starts_at = parse_datetime(data.get("starts_at"))
    except (TypeError, ValueError):
        raise AppError(
            "VALIDATION_ERROR",
            "starts_at должен содержать часовой пояс",
        )

    existing = Notification.query.filter_by(event_id=event_id).first()
    if existing:
        return existing, 200

    notification = Notification(
        event_id=event_id,
        event_type=event_type,
        appointment_id=appointment_id,
        starts_at=starts_at,
        office_code=office_code,
        text=text,
    )
    db.session.add(notification)
    db.session.commit()
    return notification, 201
