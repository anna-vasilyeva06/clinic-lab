# Архитектура учебной поликлиники

## Сервисы

```
Клиент (браузер)
   │
   ▼
Frontend / nginx
   ├── /api/specialists/*   → Specialists
   ├── /api/appointments/*  → Appointments
   └── /api/notifications/* → Notifications

Appointments
   ├── HTTP → Specialists  (list/create/delete специалистов, book / release / reservation / slot)
   └── HTTP → Notifications (appointment-confirmed / appointment-cancelled)

Каждый сервис → своя PostgreSQL-база
packages/common → общий код (errors, timeutil, flask_support)
```

## Слои внутри сервиса

```
api/        HTTP-роуты (тонкие)
services/   бизнес-логика
clients/    исходящий HTTP (только Appointments)
models/     SQLAlchemy
```

## Владение данными

| Сервис | Данные | Ответственность |
|--------|--------|-----------------|
| Specialists | специалисты, интервалы | доступность времени, атомарное резервирование |
| Appointments | аккаунты, сессии, записи пациентов, outbox событий | регистрация/вход, оркестрация записи/отмены, админ-API |
| Notifications | учебные уведомления | идемпотентная регистрация событий |

Notifications **не** влияет на подтверждение записи.

## Жизненный цикл записи

1. `POST /api/v1/appointments` → статус `pending`
2. Резервирование слота в Specialists
3. Успех → снимок + `confirmed` + событие Notifications
4. Слот занят / специалист неактивен → `rejected`
5. Таймаут Specialists → `confirmation_unknown` → проверка `GET /internal/v1/appointments/{id}/slot-reservation`
6. Отмена: release → `cancelled` + событие; при недоступности Specialists → `cancellation_pending`
7. Недоступность Notifications не откатывает запись: событие остаётся в outbox со статусом `pending`

## Идемпотентность

- резервирование по `appointment_id`
- освобождение по `slot_id` + `appointment_id`
- уведомления по `event_id`
- повторная отмена не создаёт второе событие (`cancel_event_id`)

## Аккаунты и админка

- Регистрация и вход: `POST /api/v1/auth/register`, `/auth/login`, `/auth/logout`
- Текущий пользователь: `GET /api/v1/auth/me`
- Личный кабинет: `GET /api/v1/me/appointments`, `POST /api/v1/me/appointments/<id>/cancel`
- Админ-API в Appointments: `GET/POST /api/v1/admin/users`, `DELETE /api/v1/admin/users/<id>`
- Админ-API для специалистов: `GET/POST /api/v1/admin/specialists`, `DELETE /api/v1/admin/specialists/<id>`
- Сессия — подписанная cookie Flask, роль хранится в БД; админ создаётся из `ADMIN_EMAIL`/`ADMIN_PASSWORD`
- Запись привязывается к `owner_user_id`, но ФИО и телефон пользователь вводит при записи

## Защита данных

- запись к врачу доступна только после входа
- пароли хранятся хэшем (`werkzeug.security`), в API никогда не возвращаются
- пациент вводит ФИО и телефон; `patient_reference` вычисляется из номера, специалисты синтетические
- запрет диагнозов, жалоб, полисов, паспортных данных
- логи содержат технические id и `correlation_id`
- internal-маршруты не проксируются через nginx наружу
- ограничение размера тела запроса (64 KiB)
