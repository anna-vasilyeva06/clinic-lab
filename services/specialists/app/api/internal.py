from flask import Blueprint, jsonify, request

from app.errors import AppError
from app.extensions import db
from app.models import Slot, Specialist
from app.services import booking, schedule

bp = Blueprint("internal", __name__)


@bp.put("/internal/v1/specialists/<int:specialist_id>")
def update_specialist(specialist_id: int):
    specialist = db.session.get(Specialist, specialist_id)
    if not specialist:
        raise AppError("SPECIALIST_NOT_FOUND", "Специалист не найден", 404)
    data = request.get_json(silent=True) or {}
    specialist = schedule.update_specialist(specialist, data)
    return jsonify(specialist.to_dict())


@bp.delete("/internal/v1/specialists/<int:specialist_id>")
def delete_specialist(specialist_id: int):
    specialist = db.session.get(Specialist, specialist_id)
    if not specialist:
        raise AppError("SPECIALIST_NOT_FOUND", "Специалист не найден", 404)
    booked = Slot.query.filter_by(specialist_id=specialist_id, status="booked").first()
    if booked:
        raise AppError(
            "SPECIALIST_HAS_BOOKINGS",
            "У специалиста есть забронированные интервалы",
            409,
        )
    Slot.query.filter_by(specialist_id=specialist_id).delete(synchronize_session=False)
    db.session.delete(specialist)
    db.session.commit()
    return jsonify({"deleted": specialist_id})


@bp.post("/internal/v1/slots/<int:slot_id>/book")
def book_slot(slot_id: int):
    data = request.get_json(silent=True) or {}
    slot = booking.book_slot(slot_id, data.get("appointment_id"))
    return jsonify(slot.to_dict())


@bp.get("/internal/v1/appointments/<int:appointment_id>/slot-reservation")
def get_reservation(appointment_id: int):
    return jsonify(booking.get_reservation(appointment_id))


@bp.post("/internal/v1/slots/<int:slot_id>/release")
def release_slot(slot_id: int):
    data = request.get_json(silent=True) or {}
    slot = booking.release_slot(slot_id, data.get("appointment_id"))
    return jsonify(slot.to_dict())
