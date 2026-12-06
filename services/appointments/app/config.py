import os


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://poliklinika:poliklinika_dev@localhost:5432/appointments",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    MAX_CONTENT_LENGTH = 64 * 1024
    JSON_SORT_KEYS = False
    SPECIALISTS_SERVICE_URL = os.getenv(
        "SPECIALISTS_SERVICE_URL", "http://specialists:8000"
    )
    NOTIFICATIONS_SERVICE_URL = os.getenv(
        "NOTIFICATIONS_SERVICE_URL", "http://notifications:8000"
    )
    REQUEST_TIMEOUT_SECONDS = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "5"))
    SECRET_KEY = os.getenv("APP_SECRET_KEY", "dev-only-change-me")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@poliklinika.test")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
