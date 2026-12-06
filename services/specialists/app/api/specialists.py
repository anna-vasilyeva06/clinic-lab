from flask import Blueprint, jsonify, request

from app.errors import AppError
from app.extensions import db
from app.models import Slot, Specialist
from app.services import schedule

bp = Blueprint("specialists", __name__)


@bp.get("/api/v1/specialists")
def list_specialists():
    items = Specialist.query.order_by(Specialist.id).limit(200).all()
    return jsonify({"items": [s.to_dict() for s in items]})


@bp.post("/api/v1/specialists")
def create_specialist():
    data = request.get_json(silent=True) or {}
    specialist = schedule.create_specialist(data)
    if data.get("with_slots") and specialist.status != "disabled":
        from app.seed import generate_slots

        generate_slots(specialist)
    return jsonify(specialist.to_dict()), 201


@bp.get("/api/v1/specialists/<int:specialist_id>")
def get_specialist(specialist_id: int):
    specialist = db.session.get(Specialist, specialist_id)
    if not specialist:
        raise AppError("SPECIALIST_NOT_FOUND", "Специалист не найден", 404)
    return jsonify(specialist.to_dict())


@bp.put("/api/v1/specialists/<int:specialist_id>/status")
def update_status(specialist_id: int):
    specialist = db.session.get(Specialist, specialist_id)
    if not specialist:
        raise AppError("SPECIALIST_NOT_FOUND", "Специалист не найден", 404)

    data = request.get_json(silent=True) or {}
    specialist = schedule.update_status(specialist, data.get("status"))
    return jsonify(specialist.to_dict())


@bp.post("/api/v1/specialists/<int:specialist_id>/slots")
def create_slot(specialist_id: int):
    specialist = db.session.get(Specialist, specialist_id)
    if not specialist:
        raise AppError("SPECIALIST_NOT_FOUND", "Специалист не найден", 404)

    data = request.get_json(silent=True) or {}
    slot = schedule.create_slot(specialist, data)
    return jsonify(slot.to_dict()), 201


@bp.get("/api/v1/specialists/<int:specialist_id>/slots")
def list_slots(specialist_id: int):
    specialist = db.session.get(Specialist, specialist_id)
    if not specialist:
        raise AppError("SPECIALIST_NOT_FOUND", "Специалист не найден", 404)

    status = request.args.get("status")
    query = Slot.query.filter_by(specialist_id=specialist_id)
    if status:
        query = query.filter_by(status=status)
    items = query.order_by(Slot.starts_at).limit(500).all()
    return jsonify({"items": [s.to_dict() for s in items]})
