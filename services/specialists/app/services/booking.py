from sqlalchemy import select

from app.errors import AppError
from app.extensions import db
from app.models import Slot, Specialist


def book_slot(slot_id: int, appointment_id: int) -> Slot:
    if not isinstance(appointment_id, int) or appointment_id <= 0:
        raise AppError("VALIDATION_ERROR", "Требуется целочисленный appointment_id")

    existing = Slot.query.filter_by(
        appointment_id=appointment_id, status="booked"
    ).first()
    if existing:
        return existing

    slot = db.session.execute(
        select(Slot).where(Slot.id == slot_id).with_for_update()
    ).scalar_one_or_none()
    if not slot:
        raise AppError("SLOT_NOT_FOUND", "Интервал не найден", 404)

    if slot.appointment_id == appointment_id and slot.status == "booked":
        return slot

    if slot.status != "available":
        raise AppError(
            "SLOT_ALREADY_BOOKED",
            "Выбранное время уже занято",
            409,
        )

    specialist = db.session.get(Specialist, slot.specialist_id)
    if not specialist or specialist.status != "active":
        raise AppError(
            "SPECIALIST_NOT_ACTIVE",
            "Специалист недоступен для записи",
            409,
        )

    updated = (
        Slot.query.filter_by(id=slot_id, status="available")
        .update(
            {"status": "booked", "appointment_id": appointment_id},
            synchronize_session=False,
        )
    )
    if updated != 1:
        db.session.rollback()
        raise AppError(
            "SLOT_ALREADY_BOOKED",
            "Выбранное время уже занято",
            409,
        )

    db.session.commit()
    return db.session.get(Slot, slot_id)


def get_reservation(appointment_id: int) -> dict:
    slot = Slot.query.filter_by(appointment_id=appointment_id, status="booked").first()
    if not slot:
        return {"reserved": False, "slot": None}
    return {"reserved": True, "slot": slot.to_dict()}


def release_slot(slot_id: int, appointment_id: int) -> Slot:
    if not isinstance(appointment_id, int) or appointment_id <= 0:
        raise AppError("VALIDATION_ERROR", "Требуется целочисленный appointment_id")

    slot = db.session.execute(
        select(Slot).where(Slot.id == slot_id).with_for_update()
    ).scalar_one_or_none()
    if not slot:
        raise AppError("SLOT_NOT_FOUND", "Интервал не найден", 404)

    if slot.status == "available" and slot.appointment_id is None:
        return slot

    if slot.appointment_id is not None and slot.appointment_id != appointment_id:
        raise AppError(
            "SLOT_RELEASE_FORBIDDEN",
            "Интервал принадлежит другой записи",
            409,
        )

    slot.status = "available"
    slot.appointment_id = None
    db.session.commit()
    return slot
