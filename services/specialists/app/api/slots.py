from flask import Blueprint, jsonify

from app.errors import AppError
from app.extensions import db
from app.models import Slot

bp = Blueprint("slots", __name__)


@bp.get("/api/v1/slots/<int:slot_id>")
def get_slot(slot_id: int):
    slot = db.session.get(Slot, slot_id)
    if not slot:
        raise AppError("SLOT_NOT_FOUND", "Интервал не найден", 404)
    return jsonify(slot.to_dict())
