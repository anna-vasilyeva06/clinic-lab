from flask import Blueprint, jsonify, request

from app import clients
from app.clients import SpecialistsClientError, TimeoutClientError
from app.errors import AppError
from app.extensions import db
from app.models import User
from app.services import accounts

bp = Blueprint("admin", __name__)


def _specialists_error(exc: Exception) -> AppError:
    if isinstance(exc, TimeoutClientError):
        return AppError("SPECIALISTS_TIMEOUT", exc.message, 503)
    status = exc.status_code or 502
    return AppError(exc.code, exc.message, status if status < 500 else 502)


@bp.get("/api/v1/admin/specialists")
@accounts.admin_required
def list_specialists():
    try:
        items = clients.list_specialists()
    except (SpecialistsClientError, TimeoutClientError) as exc:
        raise _specialists_error(exc) from exc
    return jsonify({"items": items})


@bp.post("/api/v1/admin/specialists")
@accounts.admin_required
def create_specialist():
    data = request.get_json(silent=True) or {}
    try:
        specialist = clients.create_specialist(data)
    except (SpecialistsClientError, TimeoutClientError) as exc:
        raise _specialists_error(exc) from exc
    return jsonify(specialist), 201


@bp.put("/api/v1/admin/specialists/<int:specialist_id>")
@accounts.admin_required
def update_specialist(specialist_id: int):
    data = request.get_json(silent=True) or {}
    payload = {
        key: data[key]
        for key in ("display_name", "specialty_code", "office_code", "status")
        if key in data
    }
    if not payload:
        raise AppError("VALIDATION_ERROR", "Нет полей для обновления")
    try:
        specialist = clients.update_specialist(specialist_id, payload)
    except (SpecialistsClientError, TimeoutClientError) as exc:
        raise _specialists_error(exc) from exc
    return jsonify(specialist)


@bp.delete("/api/v1/admin/specialists/<int:specialist_id>")
@accounts.admin_required
def delete_specialist(specialist_id: int):
    try:
        result = clients.delete_specialist(specialist_id)
    except (SpecialistsClientError, TimeoutClientError) as exc:
        raise _specialists_error(exc) from exc
    return jsonify(result)


@bp.get("/api/v1/admin/users")
@accounts.admin_required
def list_users():
    users = User.query.order_by(User.id).all()
    return jsonify({"items": [u.to_dict() for u in users]})


@bp.post("/api/v1/admin/users")
@accounts.admin_required
def create_user():
    data = request.get_json(silent=True) or {}
    user = accounts.create_user(data)
    return jsonify(user.to_dict()), 201


@bp.delete("/api/v1/admin/users/<int:user_id>")
@accounts.admin_required
def delete_user(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        raise AppError("USER_NOT_FOUND", "Клиент не найден", 404)
    if user.id == accounts.current_user().id:
        raise AppError("CANNOT_DELETE_SELF", "Нельзя удалить свой аккаунт", 409)
    db.session.delete(user)
    db.session.commit()
    return jsonify({"deleted": user_id})
