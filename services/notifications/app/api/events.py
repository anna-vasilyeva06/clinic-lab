from flask import Blueprint, jsonify, request

from app.services.events import CANCELLED_TEXT, CONFIRMED_TEXT, upsert_event

bp = Blueprint("events", __name__)


@bp.post("/internal/v1/events/appointment-confirmed")
def appointment_confirmed():
    data = request.get_json(silent=True) or {}
    notification, status = upsert_event(data, "AppointmentConfirmed", CONFIRMED_TEXT)
    return jsonify(notification.to_dict()), status


@bp.post("/internal/v1/events/appointment-cancelled")
def appointment_cancelled():
    data = request.get_json(silent=True) or {}
    notification, status = upsert_event(data, "AppointmentCancelled", CANCELLED_TEXT)
    return jsonify(notification.to_dict()), status
