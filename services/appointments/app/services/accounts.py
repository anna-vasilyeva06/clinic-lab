import re
from functools import wraps

from flask import current_app, session
from werkzeug.security import check_password_hash, generate_password_hash

from app.errors import AppError
from app.extensions import db
from app.models import User
from app.services.validation import NAME_RE, normalize_phone

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def validate_user_payload(data: dict, *, require_password: bool = True) -> dict:
    full_name = _text(data.get("full_name"))
    email = _text(data.get("email")).lower()
    password = data.get("password") if isinstance(data.get("password"), str) else ""
    phone = normalize_phone(data.get("patient_phone") or data.get("phone"))

    if not NAME_RE.match(full_name):
        raise AppError(
            "VALIDATION_ERROR", "Укажите ФИО буквами, от 2 до 120 символов"
        )
    if not EMAIL_RE.match(email) or len(email) > 120:
        raise AppError("VALIDATION_ERROR", "Укажите корректный email")
    if require_password and len(password) < 8:
        raise AppError(
            "VALIDATION_ERROR", "Пароль должен содержать не менее 8 символов"
        )

    return {
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "password": password,
    }


def create_user(data: dict, role: str = "patient") -> User:
    values = validate_user_payload(data)
    if User.query.filter_by(email=values["email"]).first():
        raise AppError("EMAIL_EXISTS", "Этот email уже зарегистрирован", 409)
    if User.query.filter_by(phone=values["phone"]).first():
        raise AppError("PHONE_EXISTS", "Этот телефон уже зарегистрирован", 409)

    user = User(
        email=values["email"],
        full_name=values["full_name"],
        phone=values["phone"],
        password_hash=generate_password_hash(values["password"]),
        role=role if role in {"patient", "admin"} else "patient",
        is_active=True,
    )
    db.session.add(user)
    db.session.commit()
    return user


def authenticate(email: str, password: str) -> User | None:
    email = _text(email).lower()
    user = User.query.filter_by(email=email).first()
    if not user or not user.is_active:
        return None
    if not check_password_hash(user.password_hash, password or ""):
        return None
    return user


def sign_in(user: User) -> None:
    session.clear()
    session["user_id"] = user.id
    session["role"] = user.role


def sign_out() -> None:
    session.clear()


def current_user() -> User | None:
    user_id = session.get("user_id")
    if not isinstance(user_id, int):
        return None
    user = db.session.get(User, user_id)
    if not user or not user.is_active:
        return None
    return user


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_user() is None:
            raise AppError("UNAUTHORIZED", "Нужно войти в аккаунт", 401)
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        user = current_user()
        if user.role != "admin":
            raise AppError("FORBIDDEN", "Доступ только для администратора", 403)
        return fn(*args, **kwargs)

    return wrapper


def bootstrap_admin() -> None:
    email = _text(current_app.config.get("ADMIN_EMAIL")).lower()
    password = current_app.config.get("ADMIN_PASSWORD") or ""
    if not email or not password:
        return
    if User.query.filter_by(email=email).first():
        return
    create_user(
        {
            "full_name": "Администратор",
            "phone": "+7 000 000-00-00",
            "email": email,
            "password": password,
        },
        role="admin",
    )
