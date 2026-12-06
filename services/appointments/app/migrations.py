from sqlalchemy import text

from app.extensions import db


def ensure_patient_columns() -> None:
    """Добавляет новые колонки в уже существующую БД: create_all() их не создаёт."""
    engine = db.engine
    if engine.dialect.name != "postgresql":
        return

    statements = (
        "ALTER TABLE appointments ADD COLUMN IF NOT EXISTS patient_name VARCHAR(120)",
        "ALTER TABLE appointments ADD COLUMN IF NOT EXISTS patient_phone VARCHAR(32)",
        "ALTER TABLE appointments ADD COLUMN IF NOT EXISTS owner_user_id INTEGER",
        "CREATE INDEX IF NOT EXISTS ix_appointments_owner_user_id ON appointments(owner_user_id)",
    )
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
