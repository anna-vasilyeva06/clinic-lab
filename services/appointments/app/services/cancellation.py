from app import clients
from app.clients import SpecialistsClientError, TimeoutClientError
from app.errors import AppError
from app.extensions import db
from app.models import Appointment
from app.services.outbox import enqueue_and_try_send


def cancel_appointment(appointment: Appointment) -> Appointment:
    if appointment.status == "cancelled":
        return appointment

    if appointment.status == "cancellation_pending":
        return finish_cancellation(appointment)

    if appointment.status != "confirmed":
        raise AppError(
            "INVALID_STATUS",
            "Отменить можно только подтверждённую запись",
            409,
        )

    return finish_cancellation(appointment)


def finish_cancellation(appointment: Appointment) -> Appointment:
    try:
        clients.release_slot(appointment.slot_id, appointment.id)
    except (TimeoutClientError, SpecialistsClientError):
        appointment.status = "cancellation_pending"
        db.session.commit()
        return appointment

    appointment.status = "cancelled"
    if not appointment.cancel_event_id:
        enqueue_and_try_send(
            appointment,
            "AppointmentCancelled",
            "/internal/v1/events/appointment-cancelled",
        )
    db.session.commit()
    return appointment
