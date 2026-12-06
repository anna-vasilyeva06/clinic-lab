import { api, setUnauthorizedHandler } from "./api.js";
import {
  appointmentStatusLabel,
  doctorStatusLabel,
  officeLabel,
  specialtyLabel,
} from "./labels.js";

const state = {
  user: null,
  specialists: [],
  selectedSpecialistId: null,
  selectedSlot: null,
  slots: [],
  selectedDayKey: null,
  adminSpecialists: [],
  editingSpecialistId: null,
};

const els = {
  toast: document.getElementById("toast"),
  views: [...document.querySelectorAll(".view")],
  navLinks: [...document.querySelectorAll("[data-view]")],
  navAdmin: document.getElementById("nav-admin"),
  guestActions: document.getElementById("guest-actions"),
  navLogin: document.getElementById("nav-login"),
  navRegister: document.getElementById("nav-register"),
  userChip: document.getElementById("user-chip"),
  userName: document.getElementById("user-name"),
  logoutBtn: document.getElementById("logout-btn"),

  authTitle: document.getElementById("auth-title"),
  showLogin: document.getElementById("show-login"),
  showRegister: document.getElementById("show-register"),
  loginForm: document.getElementById("login-form"),
  registerForm: document.getElementById("register-form"),
  loginEmail: document.getElementById("login-email"),
  loginPassword: document.getElementById("login-password"),
  registerName: document.getElementById("register-name"),
  registerPhone: document.getElementById("register-phone"),
  registerEmail: document.getElementById("register-email"),
  registerPassword: document.getElementById("register-password"),

  specialists: document.getElementById("specialists"),
  doctorsCount: document.getElementById("doctors-count"),
  slots: document.getElementById("slots"),
  slotDays: document.getElementById("slot-days"),
  slotsHint: document.getElementById("slots-hint"),
  stepItems: [...document.querySelectorAll(".steps__item")],
  bookingForm: document.getElementById("booking-form"),
  patientName: document.getElementById("patient-name"),
  patientPhone: document.getElementById("patient-phone"),
  appointmentRef: document.getElementById("appointment-ref"),
  bookBtn: document.getElementById("book-btn"),
  bookingAuthNotice: document.getElementById("booking-auth-notice"),
  summaryPatient: document.getElementById("summary-patient"),
  summaryDoctor: document.getElementById("summary-doctor"),
  summarySpecialty: document.getElementById("summary-specialty"),
  summaryOffice: document.getElementById("summary-office"),
  summaryTime: document.getElementById("summary-time"),

  profileBox: document.getElementById("profile-box"),
  myAppointments: document.getElementById("my-appointments"),
  cabinetNotifications: document.getElementById("cabinet-notifications"),

  adminTabs: [...document.querySelectorAll("[data-admin-tab]")],
  adminSpecialists: document.getElementById("admin-specialists"),
  adminClients: document.getElementById("admin-clients"),
  specialistForm: document.getElementById("specialist-form"),
  specialistFormTitle: document.getElementById("specialist-form-title"),
  specialistSubmit: document.getElementById("specialist-submit"),
  specialistCancelEdit: document.getElementById("specialist-cancel-edit"),
  specName: document.getElementById("spec-name"),
  specSpecialty: document.getElementById("spec-specialty"),
  specOffice: document.getElementById("spec-office"),
  specStatus: document.getElementById("spec-status"),
  specialistList: document.getElementById("specialist-list"),
  clientForm: document.getElementById("client-form"),
  clientName: document.getElementById("client-name"),
  clientPhone: document.getElementById("client-phone"),
  clientEmail: document.getElementById("client-email"),
  clientPassword: document.getElementById("client-password"),
  clientList: document.getElementById("client-list"),
};

function showToast(message, type = "ok") {
  els.toast.hidden = false;
  els.toast.className = `toast toast--${type}`;
  els.toast.textContent = message;
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => {
    els.toast.hidden = true;
  }, 4500);
}

function formatDay(iso) {
  return new Intl.DateTimeFormat("ru-RU", {
    weekday: "short",
    day: "numeric",
    month: "long",
  }).format(new Date(iso));
}

function formatTime(iso) {
  return new Intl.DateTimeFormat("ru-RU", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(iso));
}

function formatDateTime(iso) {
  if (!iso) return "—";
  return new Intl.DateTimeFormat("ru-RU", {
    day: "numeric",
    month: "long",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(iso));
}

function dayKey(iso) {
  return new Date(iso).toISOString().slice(0, 10);
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[ch]);
}

function selectedDoctor() {
  return state.specialists.find((s) => s.id === state.selectedSpecialistId) || null;
}

function patientName() {
  return els.patientName.value.trim();
}

// Должно совпадать с NAME_RE в appointments/app/services/validation.py.
function patientNameValid() {
  return /^[А-Яа-яЁёA-Za-z][А-Яа-яЁёA-Za-z .'-]{1,119}$/u.test(patientName());
}

function patientPhone() {
  return els.patientPhone.value.trim();
}

function phoneDigits() {
  return patientPhone().replace(/\D/g, "");
}

function patientPhoneValid() {
  const digits = phoneDigits();
  return digits.length >= 10 && digits.length <= 15;
}

function nextAppointmentRef() {
  return `APPOINTMENT-TEST-${Date.now().toString().slice(-8)}`;
}

function setStep(active) {
  els.stepItems.forEach((el) => {
    const step = Number(el.dataset.step);
    el.classList.toggle("is-active", step === active);
    el.classList.toggle("is-done", step < active);
  });
}

function updateAuthNotice() {
  const loggedIn = Boolean(state.user);
  els.bookingAuthNotice.hidden = loggedIn;
  els.bookingForm.hidden = !loggedIn;
}

function setView(name) {
  let target = name;

  if (target === "cabinet" && !state.user) {
    switchAuthForm("login");
    target = "auth";
  }
  if (target === "admin" && state.user?.role !== "admin") {
    showToast("Доступ только для администратора", "err");
    if (!state.user) {
      switchAuthForm("login");
      target = "auth";
    } else {
      return;
    }
  }

  els.views.forEach((view) => {
    view.hidden = view.id !== `view-${target}`;
  });
  els.navLinks.forEach((link) => {
    link.classList.toggle("is-active", link.dataset.view === target);
  });

  if (target === "booking") {
    if (!state.specialists.length) loadSpecialists().catch(() => {});
    updateSummary();
    updateAuthNotice();
  }
  if (target === "cabinet") {
    loadCabinet().catch((err) => showToast(err.message, "err"));
  }
  if (target === "admin") {
    loadAdmin().catch((err) => showToast(err.message, "err"));
  }
}

function applyUser(user) {
  state.user = user;
  const loggedIn = Boolean(user);
  els.guestActions.hidden = loggedIn;
  els.userChip.hidden = !loggedIn;
  els.navAdmin.hidden = !loggedIn || user.role !== "admin";

  if (loggedIn) {
    els.userName.textContent = `${user.full_name}`;
    els.patientName.value = user.full_name || "";
    els.patientPhone.value = user.phone || "";
  } else {
    els.userName.textContent = "";
    els.patientName.value = "";
    els.patientPhone.value = "";
  }

  updateAuthNotice();
  updateSummary();
}

function updateSummary() {
  const doctor = selectedDoctor();
  const patient = [patientName(), patientPhone()].filter(Boolean).join("  ");
  els.summaryPatient.textContent = patient || "не указан";
  els.summaryDoctor.textContent = doctor ? doctor.display_name : "не выбран";
  els.summarySpecialty.textContent = doctor
    ? specialtyLabel(doctor.specialty_code)
    : "—";
  els.summaryOffice.textContent = doctor ? officeLabel(doctor.office_code) : "—";
  els.summaryTime.textContent = state.selectedSlot
    ? formatDateTime(state.selectedSlot.starts_at)
    : "не выбрано";
  els.bookBtn.disabled = !(
    state.user &&
    doctor &&
    state.selectedSlot &&
    patientNameValid() &&
    patientPhoneValid()
  );
}

function renderSpecialists() {
  const bookable = state.specialists.filter((s) => s.status === "active");
  const others = state.specialists.filter((s) => s.status !== "active");
  els.doctorsCount.textContent = `${bookable.length} принимают запись`;

  const renderCard = (s) => {
    const disabled = s.status !== "active";
    const active = state.selectedSpecialistId === s.id ? "is-active" : "";
    return `
      <button type="button" class="specialist ${active}" data-id="${s.id}" ${disabled ? "disabled" : ""}>
        <div class="specialist__name">${escapeHtml(s.display_name)}</div>
        <span class="badge badge--${s.status}">${doctorStatusLabel(s.status)}</span>
        <div class="specialist__meta">
          ${specialtyLabel(s.specialty_code)} ${officeLabel(s.office_code)}
        </div>
      </button>`;
  };

  els.specialists.innerHTML = state.specialists.length
    ? [...bookable.map(renderCard), ...others.map(renderCard)].join("")
    : `<div class="empty">Список врачей пока пуст. Обновите страницу позже.</div>`;
}

function groupSlotsByDay(slots) {
  const groups = new Map();
  for (const slot of slots) {
    const key = dayKey(slot.starts_at);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(slot);
  }
  return groups;
}

function renderDayTabs(groups) {
  const keys = [...groups.keys()];
  if (!keys.length) {
    els.slotDays.hidden = true;
    els.slotDays.innerHTML = "";
    return;
  }
  if (!state.selectedDayKey || !groups.has(state.selectedDayKey)) {
    state.selectedDayKey = keys[0];
  }
  els.slotDays.hidden = false;
  els.slotDays.innerHTML = keys
    .map((key) => {
      const active = key === state.selectedDayKey ? "is-active" : "";
      return `<button type="button" class="day-tab ${active}" data-day="${key}">
        ${formatDay(groups.get(key)[0].starts_at)}
      </button>`;
    })
    .join("");
}

function renderSlots() {
  const groups = groupSlotsByDay(state.slots);
  renderDayTabs(groups);
  if (!state.slots.length) {
    els.slots.innerHTML = `<div class="empty">На ближайшие дни свободных окон нет</div>`;
    return;
  }
  const daySlots = groups.get(state.selectedDayKey) || [];
  els.slots.innerHTML = daySlots
    .map((slot) => {
      const active = state.selectedSlot?.id === slot.id ? "is-active" : "";
      return `
        <button type="button" class="slot ${active}" data-id="${slot.id}"
          data-starts="${slot.starts_at}" data-ends="${slot.ends_at}">
          <div class="slot__time">${formatTime(slot.starts_at)} – ${formatTime(slot.ends_at)}</div>
          <div class="slot__date">свободно</div>
        </button>`;
    })
    .join("");
}

async function loadSpecialists(attempt = 0) {
  try {
    const data = await api.listSpecialists();
    state.specialists = data.items || [];
    renderSpecialists();
    if (!state.specialists.length && attempt < 3) {
      setTimeout(() => loadSpecialists(attempt + 1).catch(() => {}), 1500);
    }
  } catch (err) {
    els.doctorsCount.textContent = "не удалось загрузить";
    if (attempt < 3) {
      setTimeout(() => loadSpecialists(attempt + 1).catch(() => {}), 1500);
    } else {
      showToast(err.message, "err");
    }
  }
}

async function loadSlots(specialistId) {
  state.selectedSpecialistId = specialistId;
  state.selectedSlot = null;
  state.selectedDayKey = null;
  const doctor = selectedDoctor();
  els.slotsHint.textContent = doctor
    ? `${doctor.display_name} ${specialtyLabel(doctor.specialty_code)}`
    : "Выберите врача";
  setStep(2);
  renderSpecialists();
  updateSummary();
  const data = await api.listSlots(specialistId, "available");
  state.slots = data.items || [];
  renderSlots();
}

function renderAppointments(items, emptyMessage = "У вас пока нет записей") {
  if (!items.length) {
    els.myAppointments.innerHTML = `<div class="empty">${emptyMessage}</div>`;
    return;
  }
  els.myAppointments.innerHTML = items
    .map((a) => {
      const canCancel = a.status === "confirmed" || a.status === "cancellation_pending";
      return `
      <article class="item">
        <div class="item__title">
          ${specialtyLabel(a.specialty_snapshot)} ${officeLabel(a.office_snapshot)}
        </div>
        <div class="item__meta">
          ${formatDateTime(a.starts_at)}
          <span class="status status--${a.status}">${appointmentStatusLabel(a.status)}</span>
        </div>
        ${
          canCancel
            ? `<div class="actions">
                <button class="button button--danger" data-cancel="${a.id}" type="button">Отменить запись</button>
              </div>`
            : ""
        }
      </article>`;
    })
    .join("");
}

function renderNotifications(items) {
  if (!items.length) {
    els.cabinetNotifications.innerHTML = `<div class="empty">Уведомлений нет</div>`;
    els.cabinetNotifications.scrollTop = 0;
    return;
  }
  const newestFirst = [...items].sort((a, b) => {
    const byDate = new Date(b.created_at || 0) - new Date(a.created_at || 0);
    return byDate || Number(b.id || 0) - Number(a.id || 0);
  });
  els.cabinetNotifications.innerHTML = newestFirst
    .map((n) => {
      const isCancelled = String(n.event_type || "").toLowerCase().includes("cancel");
      const title = isCancelled ? "Отмена записи" : "Подтверждение записи";
      return `
      <article class="item notification">
        <div class="item__title">${title}</div>
        <div class="item__meta">${escapeHtml(n.text)}</div>
        <div class="item__meta">${officeLabel(n.office_code)} ${formatDateTime(n.starts_at)}</div>
      </article>`;
    })
    .join("");
  els.cabinetNotifications.scrollTop = 0;
}

function renderProfile() {
  if (!state.user) return;
  els.profileBox.innerHTML = `
    <div class="panel__head"><h2>Личный кабинет</h2></div>
    <div class="summary">
      <div class="summary__row"><span>ФИО</span><strong>${escapeHtml(state.user.full_name)}</strong></div>
      <div class="summary__row"><span>Телефон</span><strong>${escapeHtml(state.user.phone)}</strong></div>
      <div class="summary__row"><span>Email</span><strong>${escapeHtml(state.user.email)}</strong></div>
      <div class="summary__row"><span>Роль</span><strong>${state.user.role === "admin" ? "администратор" : "пациент"}</strong></div>
    </div>`;
}

async function loadAllNotifications(appointments) {
  if (!appointments.length) {
    renderNotifications([]);
    return;
  }
  const results = await Promise.allSettled(
    appointments.map((appointment) => api.listNotifications(appointment.id))
  );
  const unique = new Map();
  results.forEach((result) => {
    if (result.status !== "fulfilled") return;
    (result.value.items || []).forEach((item) => unique.set(item.id, item));
  });
  renderNotifications([...unique.values()]);
}

async function loadCabinet() {
  renderProfile();
  const data = await api.listMyAppointments();
  const appointments = data.items || [];
  renderAppointments(appointments);
  await loadAllNotifications(appointments);
}

function resetSpecialistForm() {
  state.editingSpecialistId = null;
  els.specialistForm.reset();
  els.specialistFormTitle.textContent = "Добавить специалиста";
  els.specialistSubmit.textContent = "Добавить";
  els.specialistCancelEdit.hidden = true;
}

function startSpecialistEdit(specialist) {
  state.editingSpecialistId = specialist.id;
  els.specName.value = specialist.display_name;
  els.specSpecialty.value = specialist.specialty_code;
  els.specOffice.value = specialist.office_code;
  els.specStatus.value = specialist.status;
  els.specialistFormTitle.textContent = `Редактирование: ${specialist.display_name}`;
  els.specialistSubmit.textContent = "Сохранить";
  els.specialistCancelEdit.hidden = false;
  els.specName.focus();
}

function renderAdminSpecialists(items) {
  state.adminSpecialists = items;
  els.specialistList.innerHTML = items.length
    ? items
        .map(
          (s) => `
        <article class="item">
          <div class="item__title">${escapeHtml(s.display_name)}</div>
          <div class="item__meta">
            ${specialtyLabel(s.specialty_code)} ${officeLabel(s.office_code)}
            <span class="badge badge--${s.status}">${doctorStatusLabel(s.status)}</span>
          </div>
          <div class="actions">
            <button class="button button--ghost" data-edit-specialist="${s.id}" type="button">Редактировать</button>
            <button class="button button--danger" data-delete-specialist="${s.id}" type="button">Удалить</button>
          </div>
        </article>`
        )
        .join("")
    : `<div class="empty">Специалистов пока нет</div>`;
}

function renderAdminUsers(items) {
  els.clientList.innerHTML = items.length
    ? items
        .map(
          (u) => `
        <article class="item">
          <div class="item__title">${escapeHtml(u.full_name)}</div>
          <div class="item__meta">${escapeHtml(u.email)} ${escapeHtml(u.phone)}</div>
          <div class="item__meta">${u.role === "admin" ? "администратор" : "клиент"}</div>
          <div class="actions">
            <button class="button button--danger" data-delete-user="${u.id}" type="button"
              ${u.id === state.user.id ? "disabled" : ""}>Удалить</button>
          </div>
        </article>`
        )
        .join("")
    : `<div class="empty">Клиентов пока нет</div>`;
}

async function loadAdmin() {
  const [specialists, users] = await Promise.all([
    api.adminListSpecialists(),
    api.adminListUsers(),
  ]);
  renderAdminSpecialists(specialists.items || []);
  renderAdminUsers(users.items || []);
}

function switchAdminTab(tab) {
  els.adminSpecialists.hidden = tab !== "specialists";
  els.adminClients.hidden = tab !== "clients";
  els.adminTabs.forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.adminTab === tab);
  });
}

function switchAuthForm(form) {
  const isLogin = form === "login";
  els.loginForm.hidden = !isLogin;
  els.registerForm.hidden = isLogin;
  els.showLogin.classList.toggle("is-active", isLogin);
  els.showRegister.classList.toggle("is-active", !isLogin);
  els.authTitle.textContent = isLogin ? "Вход в аккаунт" : "Регистрация";
}

setUnauthorizedHandler(() => {
  if (state.user) {
    applyUser(null);
    setStep(1);
    setView("booking");
    showToast("Сессия закончилась. Войдите снова, чтобы записаться", "err");
  }
});

function openAuth(form) {
  switchAuthForm(form);
  setView("auth");
}

els.navLogin.addEventListener("click", () => openAuth("login"));
els.navRegister.addEventListener("click", () => openAuth("register"));
els.showLogin.addEventListener("click", () => switchAuthForm("login"));
els.showRegister.addEventListener("click", () => switchAuthForm("register"));
document.querySelectorAll("[data-auth-open]").forEach((btn) => {
  btn.addEventListener("click", () => openAuth(btn.dataset.authOpen));
});

els.loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const user = await api.login({
      email: els.loginEmail.value.trim(),
      password: els.loginPassword.value,
    });
    applyUser(user);
    switchAuthForm("login");
    els.loginPassword.value = "";
    setView("booking");
    showToast(`Добро пожаловать, ${user.full_name}`);
  } catch (err) {
    showToast(err.message, "err");
  }
});

els.registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const user = await api.register({
      full_name: els.registerName.value.trim(),
      phone: els.registerPhone.value.trim(),
      email: els.registerEmail.value.trim(),
      password: els.registerPassword.value,
    });
    applyUser(user);
    switchAuthForm("login");
    els.registerPassword.value = "";
    setView("booking");
    showToast("Аккаунт создан. Можно записываться к врачу.");
  } catch (err) {
    showToast(err.message, "err");
  }
});

els.logoutBtn.addEventListener("click", async () => {
  try {
    await api.logout();
  } catch (err) {
    showToast(err.message, "err");
  }
  state.specialists = [];
  state.selectedSpecialistId = null;
  state.selectedSlot = null;
  state.selectedDayKey = null;
  state.slots = [];
  applyUser(null);
  setStep(1);
  setView("booking");
  showToast("Вы вышли из аккаунта");
});

els.navLinks.forEach((link) => {
  link.addEventListener("click", () => setView(link.dataset.view));
});

els.specialists.addEventListener("click", async (event) => {
  const btn = event.target.closest(".specialist");
  if (!btn || btn.disabled) return;
  try {
    await loadSlots(Number(btn.dataset.id));
  } catch (err) {
    showToast(err.message, "err");
  }
});

els.slotDays.addEventListener("click", (event) => {
  const btn = event.target.closest("[data-day]");
  if (!btn) return;
  state.selectedDayKey = btn.dataset.day;
  renderSlots();
});

els.slots.addEventListener("click", (event) => {
  const btn = event.target.closest(".slot");
  if (!btn) return;
  state.selectedSlot = {
    id: Number(btn.dataset.id),
    starts_at: btn.dataset.starts,
    ends_at: btn.dataset.ends,
  };
  setStep(3);
  updateSummary();
  renderSlots();
});

for (const input of [els.patientName, els.patientPhone]) {
  input.addEventListener("input", updateSummary);
}

els.bookingForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!state.user) {
    showToast("Войдите в аккаунт, чтобы записаться", "err");
    return;
  }
  if (!state.selectedSlot || !state.selectedSpecialistId) {
    showToast("Выберите врача и время", "err");
    return;
  }
  if (!patientNameValid() || !patientPhoneValid()) {
    showToast("Укажите корректные ФИО и номер телефона", "err");
    return;
  }
  els.appointmentRef.value = nextAppointmentRef();
  els.bookBtn.disabled = true;
  try {
    const appointment = await api.createAppointment({
      patient_name: patientName(),
      patient_phone: patientPhone(),
      appointment_reference: els.appointmentRef.value,
      slot_id: state.selectedSlot.id,
    });
    showToast(
      appointment.status === "confirmed"
        ? "Запись подтверждена"
        : `Запись не подтверждена: ${appointmentStatusLabel(appointment.status)}`,
      appointment.status === "confirmed" ? "ok" : "err"
    );
    if (appointment.status === "confirmed") {
      await loadNotifications(appointment.id);
    }
    state.selectedSlot = null;
    updateSummary();
    await loadSlots(state.selectedSpecialistId);
    await loadCabinet();
  } catch (err) {
    showToast(err.message, "err");
  } finally {
    updateSummary();
  }
});

els.myAppointments.addEventListener("click", async (event) => {
  const cancelBtn = event.target.closest("[data-cancel]");
  if (!cancelBtn) return;
  try {
    const result = await api.cancelMyAppointment(Number(cancelBtn.dataset.cancel));
    showToast(
      result.status === "cancelled"
        ? "Запись отменена"
        : appointmentStatusLabel(result.status)
    );
    await loadCabinet();
  } catch (err) {
    showToast(err.message, "err");
  }
});

els.adminTabs.forEach((btn) => {
  btn.addEventListener("click", () => switchAdminTab(btn.dataset.adminTab));
});

els.specialistForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    display_name: els.specName.value.trim(),
    specialty_code: els.specSpecialty.value.trim(),
    office_code: els.specOffice.value.trim(),
    status: els.specStatus.value,
  };
  try {
    if (state.editingSpecialistId) {
      await api.adminUpdateSpecialist(state.editingSpecialistId, payload);
      showToast("Специалист обновлен");
    } else {
      await api.adminCreateSpecialist({ ...payload, with_slots: true });
      showToast("Специалист добавлен");
    }
    resetSpecialistForm();
    renderAdminSpecialists((await api.adminListSpecialists()).items || []);
    state.specialists = [];
  } catch (err) {
    showToast(err.message, "err");
  }
});

els.specialistCancelEdit.addEventListener("click", () => {
  resetSpecialistForm();
});

els.specialistList.addEventListener("click", async (event) => {
  const editBtn = event.target.closest("[data-edit-specialist]");
  if (editBtn) {
    const id = Number(editBtn.dataset.editSpecialist);
    const specialist = state.adminSpecialists.find((item) => item.id === id);
    if (specialist) startSpecialistEdit(specialist);
    return;
  }

  const deleteBtn = event.target.closest("[data-delete-specialist]");
  if (!deleteBtn) return;
  const id = Number(deleteBtn.dataset.deleteSpecialist);
  try {
    await api.adminDeleteSpecialist(id);
    if (state.editingSpecialistId === id) resetSpecialistForm();
    renderAdminSpecialists((await api.adminListSpecialists()).items || []);
    state.specialists = [];
    showToast("Специалист удалён");
  } catch (err) {
    showToast(err.message, "err");
  }
});

els.clientForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api.adminCreateUser({
      full_name: els.clientName.value.trim(),
      phone: els.clientPhone.value.trim(),
      email: els.clientEmail.value.trim(),
      password: els.clientPassword.value,
    });
    els.clientForm.reset();
    renderAdminUsers((await api.adminListUsers()).items || []);
    showToast("Клиент добавлен");
  } catch (err) {
    showToast(err.message, "err");
  }
});

els.clientList.addEventListener("click", async (event) => {
  const btn = event.target.closest("[data-delete-user]");
  if (!btn) return;
  try {
    await api.adminDeleteUser(Number(btn.dataset.deleteUser));
    renderAdminUsers((await api.adminListUsers()).items || []);
    showToast("Клиент удален");
  } catch (err) {
    showToast(err.message, "err");
  }
});

applyUser(null);
switchAuthForm("login");
setView("booking");

api.me()
  .then((user) => {
    applyUser(user);
    setView("booking");
  })
  .catch(() => {
    applyUser(null);
    setView("booking");
  });
