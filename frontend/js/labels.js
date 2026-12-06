export const SPECIALTY_LABELS = {
  therapist: "Терапевт",
  ent: "Отоларинголог",
  cardiologist: "Кардиолог",
  neurologist: "Невролог",
  surgeon: "Хирург",
};

export const DOCTOR_STATUS_LABELS = {
  active: "Принимает",
  on_leave: "В отпуске",
  disabled: "Не ведёт приём",
};

export const APPOINTMENT_STATUS_LABELS = {
  pending: "Ожидает",
  confirmed: "Подтверждена",
  rejected: "Отклонена",
  confirmation_unknown: "Статус уточняется",
  cancellation_pending: "Отмена в процессе",
  cancelled: "Отменена",
};

export function specialtyLabel(code) {
  return SPECIALTY_LABELS[code] || code || "—";
}

export function doctorStatusLabel(status) {
  return DOCTOR_STATUS_LABELS[status] || status;
}

export function appointmentStatusLabel(status) {
  return APPOINTMENT_STATUS_LABELS[status] || status;
}

export function officeLabel(code) {
  if (!code) return "—";
  const cleaned = String(code).replace(/^OFFICE-TEST-/i, "");
  return `каб. ${cleaned}`;
}
