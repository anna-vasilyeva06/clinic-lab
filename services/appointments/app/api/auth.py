from flask import Blueprint, jsonify, request

from app.errors import AppError
from app.services import accounts

bp = Blueprint("auth", __name__)


@bp.post("/api/v1/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    user = accounts.create_user(data)
    accounts.sign_in(user)
    return jsonify(user.to_dict()), 201


@bp.post("/api/v1/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    user = accounts.authenticate(data.get("email"), data.get("password"))
    if not user:
        raise AppError("INVALID_CREDENTIALS", "Неверный email или пароль", 401)
    accounts.sign_in(user)
    return jsonify(user.to_dict())


@bp.post("/api/v1/auth/logout")
def logout():
    accounts.sign_out()
    return jsonify({"ok": True})


@bp.get("/api/v1/auth/me")
@accounts.login_required
def me():
    return jsonify(accounts.current_user().to_dict())
