const jsonHeaders = { "Content-Type": "application/json", Accept: "application/json" };

let onUnauthorized = () => {};

export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler;
}

async function request(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    credentials: "same-origin",
    headers: { ...jsonHeaders, ...(options.headers || {}) },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401) onUnauthorized();
    if (data && data.id && data.status) {
      return data;
    }
    const message = data?.error?.message || `Ошибка запроса (${response.status})`;
    const error = new Error(message);
    error.code = data?.error?.code;
    error.status = response.status;
    error.payload = data;
    throw error;
  }
  return data;
}

const post = (url, payload = {}) =>
  request(url, { method: "POST", body: JSON.stringify(payload) });

export const api = {
  register: (payload) => post("/api/appointments/v1/auth/register", payload),
  login: (payload) => post("/api/appointments/v1/auth/login", payload),
  logout: () => post("/api/appointments/v1/auth/logout"),
  me: () => request("/api/appointments/v1/auth/me"),

  listSpecialists: () => request("/api/specialists/v1/specialists"),
  listSlots: (specialistId, status = "available") =>
    request(`/api/specialists/v1/specialists/${specialistId}/slots?status=${status}`),

  createAppointment: (payload) =>
    post("/api/appointments/v1/appointments", payload),
  listMyAppointments: () => request("/api/appointments/v1/me/appointments"),
  cancelMyAppointment: (id) =>
    post(`/api/appointments/v1/me/appointments/${id}/cancel`),
  listNotifications: (id) =>
    request(`/api/notifications/v1/appointments/${id}/notifications`),

  adminListSpecialists: () => request("/api/appointments/v1/admin/specialists"),
  adminCreateSpecialist: (payload) =>
    post("/api/appointments/v1/admin/specialists", payload),
  adminUpdateSpecialist: (id, payload) =>
    request(`/api/appointments/v1/admin/specialists/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  adminDeleteSpecialist: (id) =>
    request(`/api/appointments/v1/admin/specialists/${id}`, { method: "DELETE" }),
  adminListUsers: () => request("/api/appointments/v1/admin/users"),
  adminCreateUser: (payload) => post("/api/appointments/v1/admin/users", payload),
  adminDeleteUser: (id) =>
    request(`/api/appointments/v1/admin/users/${id}`, { method: "DELETE" }),
};
