from datetime import datetime, timezone

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.String(64), nullable=False, unique=True, index=True)
    event_type = db.Column(db.String(64), nullable=False)
    appointment_id = db.Column(db.Integer, nullable=False, index=True)
    starts_at = db.Column(db.DateTime(timezone=True), nullable=False)
    office_code = db.Column(db.String(64), nullable=False)
    text = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "event_id": self.event_id,
            "event_type": self.event_type,
            "appointment_id": self.appointment_id,
            "starts_at": _to_iso(self.starts_at),
            "office_code": self.office_code,
            "text": self.text,
            "created_at": _to_iso(self.created_at),
        }


def _to_iso(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")
