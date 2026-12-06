import uuid

from app import clients
from app.extensions import db
from app.models import Appointment, OutboxEvent


def enqueue_and_try_send(appointment: Appointment, event_type: str, path: str) -> str:
    event_id = str(uuid.uuid4())
    payload = {
        "event_id": event_id,
        "event_type": event_type,
        "appointment_id": appointment.id,
        "starts_at": appointment.starts_at.isoformat().replace("+00:00", "Z"),
        "office_code": appointment.office_snapshot,
    }
    outbox = OutboxEvent(
        event_id=event_id,
        event_type=event_type,
        appointment_id=appointment.id,
        payload=payload,
        status="pending",
    )
    db.session.add(outbox)
    db.session.flush()

    if event_type == "AppointmentConfirmed":
        appointment.confirm_event_id = event_id
    elif event_type == "AppointmentCancelled":
        appointment.cancel_event_id = event_id

    delivered = clients.send_notification(path, payload)
    if delivered:
        outbox.status = "sent"
    return event_id
