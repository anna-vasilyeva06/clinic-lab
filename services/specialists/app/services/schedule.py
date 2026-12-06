from datetime import datetime, timezone

from app.errors import AppError
from app.extensions import db
from app.models import Slot, Specialist
from app.timeutil import ensure_aware, parse_datetime

ALLOWED_STATUSES = {"active", "on_leave", "disabled"}


def create_specialist(data: dict) -> Specialist:
    display_name = (data.get("display_name") or "").strip()
    specialty_code = (data.get("specialty_code") or "").strip()
    office_code = (data.get("office_code") or "").strip()
    status = (data.get("status") or "active").strip()

    if not display_name or not specialty_code or not office_code:
        raise AppError(
            "VALIDATION_ERROR",
            "Требуются display_name, specialty_code и office_code",
        )
    if status not in ALLOWED_STATUSES:
        raise AppError("VALIDATION_ERROR", "Недопустимый статус специалиста")

    specialist = Specialist(
        display_name=display_name,
        specialty_code=specialty_code,
        office_code=office_code,
        status=status,
    )
    db.session.add(specialist)
    db.session.commit()
    return specialist


def update_specialist(specialist: Specialist, data: dict) -> Specialist:
    updates = {}
    for field in ("display_name", "specialty_code", "office_code"):
        if field in data:
            value = (data.get(field) or "").strip()
            if not value:
                raise AppError(
                    "VALIDATION_ERROR",
                    "display_name, specialty_code и office_code не могут быть пустыми",
                )
            updates[field] = value

    if "status" in data:
        status = (data.get("status") or "").strip()
        if status not in ALLOWED_STATUSES:
            raise AppError("VALIDATION_ERROR", "Недопустимый статус специалиста")
        updates["status"] = status

    if not updates:
        raise AppError("VALIDATION_ERROR", "Нет полей для обновления")

    for field, value in updates.items():
        setattr(specialist, field, value)
    db.session.commit()
    return specialist


def update_status(specialist: Specialist, status: str) -> Specialist:
    status = (status or "").strip()
    if status not in ALLOWED_STATUSES:
        raise AppError("VALIDATION_ERROR", "Недопустимый статус специалиста")
    specialist.status = status
    db.session.commit()
    return specialist


def create_slot(specialist: Specialist, data: dict) -> Slot:
    if specialist.status == "disabled":
        raise AppError(
            "SPECIALIST_DISABLED",
            "Нельзя создать интервал для отключённого специалиста",
        )

    try:
        starts_at = parse_datetime(data.get("starts_at"))
        ends_at = parse_datetime(data.get("ends_at"))
    except (TypeError, ValueError):
        raise AppError(
            "VALIDATION_ERROR",
            "starts_at и ends_at должны содержать часовой пояс",
        )

    if starts_at >= ends_at:
        raise AppError("VALIDATION_ERROR", "starts_at должен быть раньше ends_at")

    duration_min = (ends_at - starts_at).total_seconds() / 60
    if duration_min < 10 or duration_min > 120:
        raise AppError(
            "VALIDATION_ERROR",
            "Длительность интервала должна быть от 10 до 120 минут",
        )

    now = ensure_aware(datetime.now(timezone.utc))
    if starts_at <= now:
        raise AppError("VALIDATION_ERROR", "Интервал должен находиться в будущем")

    overlap = (
        Slot.query.filter(
            Slot.specialist_id == specialist.id,
            Slot.starts_at < ends_at,
            Slot.ends_at > starts_at,
        )
        .first()
    )
    if overlap:
        raise AppError(
            "SLOT_OVERLAP",
            "Интервал пересекается с существующим расписанием специалиста",
            409,
        )

    slot = Slot(
        specialist_id=specialist.id,
        starts_at=starts_at,
        ends_at=ends_at,
        status="available",
        appointment_id=None,
    )
    db.session.add(slot)
    db.session.commit()
    return slot
