import logging

from app import clients
from app.clients import SpecialistsClientError, TimeoutClientError
from app.errors import AppError
from app.extensions import db
from app.models import Appointment
from app.services.accounts import current_user
from app.services.outbox import enqueue_and_try_send
from app.services.validation import patient_has_overlap, validate_create_payload
from app.timeutil import parse_datetime

logger = logging.getLogger(__name__)


def create_appointment(data: dict) -> Appointment:
    # ФИО и телефон приходят из формы записи; аккаунт определяет только владельца.
    user = current_user()

    (
        appointment_reference,
        patient_reference,
        slot_id,
        patient_name,
        patient_phone,
    ) = validate_create_payload(data)

    existing_ref = Appointment.query.filter_by(
        appointment_reference=appointment_reference
    ).first()
    if existing_ref:
        return existing_ref

    try:
        slot = clients.get_slot(slot_id)
        specialist = clients.get_specialist(slot["specialist_id"])
    except TimeoutClientError as exc:
        raise AppError(exc.code, exc.message, 503) from exc
    except SpecialistsClientError as exc:
        status = 404 if exc.code == "SLOT_NOT_FOUND" else 502
        raise AppError(exc.code, exc.message, status) from exc

    starts_at = parse_datetime(slot["starts_at"])
    ends_at = parse_datetime(slot["ends_at"])

    if patient_has_overlap(patient_reference, starts_at, ends_at):
        raise AppError(
            "PATIENT_OVERLAP",
            "У пациента уже есть подтверждённая запись на пересекающееся время",
            409,
        )

    appointment = Appointment(
        appointment_reference=appointment_reference,
        patient_reference=patient_reference,
        patient_name=patient_name,
        patient_phone=patient_phone,
        owner_user_id=user.id if user else None,
        slot_id=slot_id,
        status="pending",
    )
    db.session.add(appointment)
    db.session.commit()

    logger.info(
        "appointment_created",
        extra={
            "event": "appointment_pending",
            "appointment_id": appointment.id,
            "slot_id": slot_id,
        },
    )

    try:
        booked = clients.book_slot(slot_id, appointment.id)
    except TimeoutClientError:
        appointment.status = "confirmation_unknown"
        db.session.commit()
        return appointment
    except SpecialistsClientError as exc:
        if exc.status_code == 409 or exc.code in {
            "SLOT_ALREADY_BOOKED",
            "SPECIALIST_NOT_ACTIVE",
        }:
            appointment.status = "rejected"
            db.session.commit()
            return appointment
        appointment.status = "confirmation_unknown"
        db.session.commit()
        return appointment

    appointment.specialty_snapshot = specialist["specialty_code"]
    appointment.office_snapshot = specialist["office_code"]
    appointment.starts_at = parse_datetime(booked["starts_at"])
    appointment.ends_at = parse_datetime(booked["ends_at"])
    appointment.status = "confirmed"
    enqueue_and_try_send(
        appointment,
        "AppointmentConfirmed",
        "/internal/v1/events/appointment-confirmed",
    )
    db.session.commit()

    logger.info(
        "appointment_confirmed",
        extra={
            "event": "appointment_confirmed",
            "appointment_id": appointment.id,
            "slot_id": slot_id,
        },
    )
    return appointment


def resolve_unknown(appointment: Appointment) -> Appointment:
    if appointment.status != "confirmation_unknown":
        return appointment
    try:
        reservation = clients.get_reservation(appointment.id)
    except (TimeoutClientError, SpecialistsClientError) as exc:
        raise AppError(exc.code, exc.message, 503) from exc

    if reservation.get("reserved") and reservation.get("slot"):
        slot = reservation["slot"]
        specialist = clients.get_specialist(slot["specialist_id"])
        appointment.specialty_snapshot = specialist["specialty_code"]
        appointment.office_snapshot = specialist["office_code"]
        appointment.starts_at = parse_datetime(slot["starts_at"])
        appointment.ends_at = parse_datetime(slot["ends_at"])
        appointment.status = "confirmed"
        if not appointment.confirm_event_id:
            enqueue_and_try_send(
                appointment,
                "AppointmentConfirmed",
                "/internal/v1/events/appointment-confirmed",
            )
        db.session.commit()
    else:
        appointment.status = "rejected"
        db.session.commit()
    return appointment
