import re

from app.errors import AppError
from app.models import Appointment

PATIENT_RE = re.compile(r"^patient-[a-z0-9-]{3,40}$", re.I)
APPOINTMENT_RE = re.compile(r"^APPOINTMENT-[A-Z0-9-]{3,40}$", re.I)
NAME_RE = re.compile(r"^[А-Яа-яЁёA-Za-z][А-Яа-яЁёA-Za-z .'-]{1,119}$")
FORBIDDEN_FIELDS = {
    "diagnosis",
    "complaint",
    "lab_result",
    "medical_notes",
    "policy_number",
    "passport",
    "snils",
}


def ensure_no_medical_fields(data: dict) -> None:
    if FORBIDDEN_FIELDS.intersection(data.keys()):
        raise AppError(
            "VALIDATION_ERROR",
            "Медицинские и персональные поля запрещены",
        )


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def normalize_phone(value) -> str:
    digits = re.sub(r"\D", "", _text(value))
    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    if not 10 <= len(digits) <= 15:
        raise AppError("VALIDATION_ERROR", "Укажите корректный номер телефона")
    return digits


def validate_create_payload(data: dict) -> tuple[str, str, int, str | None, str | None]:
    ensure_no_medical_fields(data)

    appointment_reference = _text(data.get("appointment_reference"))
    slot_id = data.get("slot_id")
    patient_name = _text(data.get("patient_name"))
    raw_phone = _text(data.get("patient_phone"))
    legacy_reference = _text(data.get("patient_reference"))

    if not APPOINTMENT_RE.match(appointment_reference):
        raise AppError(
            "VALIDATION_ERROR",
            "appointment_reference должен быть учебным идентификатором",
        )
    if not isinstance(slot_id, int) or slot_id <= 0:
        raise AppError("VALIDATION_ERROR", "Требуется целочисленный slot_id")

    if patient_name or raw_phone:
        if not NAME_RE.match(patient_name):
            raise AppError(
                "VALIDATION_ERROR",
                "Укажите ФИО пациента буквами, от 2 до 120 символов",
            )
        patient_phone = normalize_phone(raw_phone)
        patient_reference = f"patient-{patient_phone}"
    else:
        # Старые клиенты могут продолжать отправлять синтетический идентификатор.
        if not PATIENT_RE.match(legacy_reference):
            raise AppError(
                "VALIDATION_ERROR",
                "Укажите ФИО и номер телефона пациента",
            )
        patient_reference = legacy_reference
        patient_name = None
        patient_phone = None

    return (
        appointment_reference,
        patient_reference,
        slot_id,
        patient_name,
        patient_phone,
    )


def patient_has_overlap(
    patient_reference: str, starts_at, ends_at, exclude_id=None
) -> bool:
    query = Appointment.query.filter(
        Appointment.patient_reference == patient_reference,
        Appointment.status == "confirmed",
        Appointment.starts_at.isnot(None),
        Appointment.ends_at.isnot(None),
        Appointment.starts_at < ends_at,
        Appointment.ends_at > starts_at,
    )
    if exclude_id is not None:
        query = query.filter(Appointment.id != exclude_id)
    return query.first() is not None
