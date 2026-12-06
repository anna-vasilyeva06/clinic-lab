
from flask import Blueprint, jsonify, request

from app.errors import AppError
from app.extensions import db
from app.models import Appointment
from app.services import accounts
from app import services

bp = Blueprint("appointments", __name__)


@bp.post("/api/v1/appointments")
@accounts.login_required
def create_appointment():
    data = request.get_json(silent=True) or {}
    appointment = services.create_appointment(data)
    status_code = 201 if appointment.status in {"confirmed", "pending"} else 200
    if appointment.status == "rejected":
        status_code = 409
    if appointment.status == "confirmation_unknown":
        status_code = 202
    return jsonify(appointment.to_dict()), status_code


@bp.get("/api/v1/appointments/<int:appointment_id>")
def get_appointment(appointment_id: int):
    appointment = db.session.get(Appointment, appointment_id)
    if not appointment:
        raise AppError("APPOINTMENT_NOT_FOUND", "Запись не найдена", 404)
    if appointment.status == "confirmation_unknown":
        appointment = services.resolve_unknown(appointment)
    return jsonify(appointment.to_dict())


@bp.get("/api/v1/patients/<patient_reference>/appointments")
def list_patient_appointments(patient_reference: str):
    items = (
        Appointment.query.filter_by(patient_reference=patient_reference)
        .order_by(Appointment.id.desc())
        .limit(100)
        .all()
    )
    return jsonify({"items": [a.to_dict() for a in items]})


@bp.get("/api/v1/me/appointments")
@accounts.login_required
def list_my_appointments():
    user = accounts.current_user()
    items = (
        Appointment.query.filter_by(owner_user_id=user.id)
        .order_by(Appointment.id.desc())
        .limit(100)
        .all()
    )
    return jsonify({"items": [a.to_dict() for a in items]})


@bp.post("/api/v1/me/appointments/<int:appointment_id>/cancel")
@accounts.login_required
def cancel_my_appointment(appointment_id: int):
    user = accounts.current_user()
    appointment = db.session.get(Appointment, appointment_id)
    if not appointment or appointment.owner_user_id != user.id:
        raise AppError("APPOINTMENT_NOT_FOUND", "Запись не найдена", 404)
    appointment = services.cancel_appointment(appointment)
    code = 200 if appointment.status == "cancelled" else 202
    return jsonify(appointment.to_dict()), code


@bp.post("/api/v1/appointments/<int:appointment_id>/cancel")
def cancel_appointment(appointment_id: int):
    appointment = db.session.get(Appointment, appointment_id)
    if not appointment:
        raise AppError("APPOINTMENT_NOT_FOUND", "Запись не найдена", 404)
    appointment = services.cancel_appointment(appointment)
    code = 200 if appointment.status == "cancelled" else 202
    return jsonify(appointment.to_dict()), code
