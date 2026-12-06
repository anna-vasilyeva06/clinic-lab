from flask import Blueprint, jsonify

from app.models import Notification

bp = Blueprint("notifications", __name__)


@bp.get("/api/v1/appointments/<int:appointment_id>/notifications")
def list_notifications(appointment_id: int):
    items = (
        Notification.query.filter_by(appointment_id=appointment_id)
        .order_by(Notification.id.desc())
        .limit(100)
        .all()
    )
    return jsonify({"items": [n.to_dict() for n in items]})
