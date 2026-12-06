from datetime import datetime, timezone

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class Specialist(db.Model):
    __tablename__ = "specialists"

    id = db.Column(db.Integer, primary_key=True)
    display_name = db.Column(db.String(120), nullable=False)
    specialty_code = db.Column(db.String(64), nullable=False)
    office_code = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(32), nullable=False, default="active")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    slots = db.relationship("Slot", back_populates="specialist", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "display_name": self.display_name,
            "specialty_code": self.specialty_code,
            "office_code": self.office_code,
            "status": self.status,
        }


class Slot(db.Model):
    __tablename__ = "slots"

    id = db.Column(db.Integer, primary_key=True)
    specialist_id = db.Column(
        db.Integer, db.ForeignKey("specialists.id"), nullable=False, index=True
    )
    starts_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    ends_at = db.Column(db.DateTime(timezone=True), nullable=False)
    status = db.Column(db.String(32), nullable=False, default="available", index=True)
    appointment_id = db.Column(db.Integer, nullable=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    specialist = db.relationship("Specialist", back_populates="slots")

    __table_args__ = (
        db.Index("ix_slots_specialist_starts_ends", "specialist_id", "starts_at", "ends_at"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "specialist_id": self.specialist_id,
            "starts_at": _to_iso(self.starts_at),
            "ends_at": _to_iso(self.ends_at),
            "status": self.status,
            "appointment_id": self.appointment_id,
        }


def _to_iso(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")
