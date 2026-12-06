from datetime import datetime, timezone

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


ACTIVE_STATUSES = ("pending", "confirmed", "confirmation_unknown", "cancellation_pending")


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(32), nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(16), nullable=False, default="patient", index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "phone": self.phone,
            "role": self.role,
            "is_active": self.is_active,
        }


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    appointment_reference = db.Column(db.String(64), nullable=False, unique=True)
    patient_reference = db.Column(db.String(64), nullable=False, index=True)
    patient_name = db.Column(db.String(120), nullable=True)
    patient_phone = db.Column(db.String(32), nullable=True)
    owner_user_id = db.Column(db.Integer, nullable=True, index=True)
    slot_id = db.Column(db.Integer, nullable=False, index=True)
    specialty_snapshot = db.Column(db.String(64), nullable=True)
    office_snapshot = db.Column(db.String(64), nullable=True)
    starts_at = db.Column(db.DateTime(timezone=True), nullable=True)
    ends_at = db.Column(db.DateTime(timezone=True), nullable=True)
    status = db.Column(db.String(32), nullable=False, default="pending", index=True)
    cancel_event_id = db.Column(db.String(64), nullable=True)
    confirm_event_id = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    def to_dict(self):
        return {
            "id": self.id,
            "appointment_reference": self.appointment_reference,
            "patient_reference": self.patient_reference,
            "patient_name": self.patient_name,
            "patient_phone": self.patient_phone,
            "owner_user_id": self.owner_user_id,
            "slot_id": self.slot_id,
            "specialty_snapshot": self.specialty_snapshot,
            "office_snapshot": self.office_snapshot,
            "starts_at": _to_iso(self.starts_at),
            "ends_at": _to_iso(self.ends_at),
            "status": self.status,
        }


def _to_iso(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


class OutboxEvent(db.Model):
    __tablename__ = "outbox_events"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.String(64), nullable=False, unique=True)
    event_type = db.Column(db.String(64), nullable=False)
    appointment_id = db.Column(db.Integer, nullable=False, index=True)
    payload = db.Column(db.JSON, nullable=False)
    status = db.Column(db.String(32), nullable=False, default="pending")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
