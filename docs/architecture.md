# Архитектура системы онлайн-записи к врачам

## Сервисы и маршрутизация

```text
Клиент (браузер)
   │
   ▼
Frontend / Nginx (API Gateway)
   ├── /api/specialists/*   → Specialists
   ├── /api/appointments/*  → Appointments
   └── /api/notifications/* → Notifications

Appointments (межсервисное взаимодействие)
   ├── HTTP → Specialists   (list/create/update/delete специалистов, book / release / slot-reservation)
   └── HTTP → Notifications (appointment-confirmed / appointment-cancelled)

Каждый сервис → изолированная база данных PostgreSQL
packages/common → общий модуль (errors, timeutil, flask_support)
```

## Слои внутри сервиса

```text
api/        HTTP-роуты и валидация запросов
services/   бизнес-логика и транзакции
clients/    исходящие HTTP-клиенты (только в Appointments)
models/     модели данных SQLAlchemy
```

## Владение данными

| Сервис | Данные | Ответственность |
| :--- | :--- | :--- |
| **Specialists** | Специалисты, временные слоты | Доступность расписания, атомарное резервирование и освобождение слотов |
| **Appointments** | Аккаунты, сессии, записи пациентов, таблица `outbox` | Регистрация и авторизация, оркестрация записи и отмены, админ-API |
| **Notifications** | Обезличенные уведомления | Идемпотентная регистрация и хранение уведомлений по событиям |

Сервис `Notifications` **не** блокирует и не откатывает подтверждение записи при своей недоступности.

## Жизненный цикл записи

1. Клиент отправляет `POST /api/appointments/v1/appointments` → создаётся запись в статусе `pending`.
2. Сервис `Appointments` отправляет запрос на резервирование слота в `Specialists`.
3. Успешный ответ → сохраняется снимок данных приёма, статус меняется на `confirmed`, создаётся событие в `outbox` для `Notifications`.
4. Слот уже занят или врач неактивен (`409`) → запись переходит в статус `rejected`.
5. Таймаут ответа от `Specialists` → присваивается статус `confirmation_unknown`, фактический статус брони проверяется через `GET /internal/v1/appointments/{id}/slot-reservation`.
6. Отмена записи → освобождение слота (`release`) в `Specialists`, статус `cancelled` и событие отмены; при недоступности `Specialists` → статус `cancellation_pending`.
7. Недоступность `Notifications` не откатывает запись: событие остаётся в `outbox` со статусом `pending` для последующей доставки.

## Идемпотентность

- Резервирование слота выполняется идемпотентно по ключу `appointment_id`.
- Освобождение слота выполняется по связке `slot_id` + `appointment_id`.
- Приём уведомлений дедуплицируется по уникальному `event_id`.
- Повторный запрос на отмену уже отменённой записи не создаёт дублирующее событие (`cancel_event_id`).

## Аккаунты и админ-API

- **Регистрация и вход:** `POST /api/appointments/v1/auth/register`, `POST /api/appointments/v1/auth/login`, `POST /api/appointments/v1/auth/logout`
- **Текущий пользователь:** `GET /api/appointments/v1/auth/me`
- **Личный кабинет:** `GET /api/appointments/v1/me/appointments`, `POST /api/appointments/v1/me/appointments/{id}/cancel`
- **Управление пользователями (`admin`):** `GET/POST /api/appointments/v1/admin/users`, `DELETE /api/appointments/v1/admin/users/{id}`
- **Управление специалистами (`admin`):** `GET/POST /api/appointments/v1/admin/specialists`, `PUT/DELETE /api/appointments/v1/admin/specialists/{id}`
- **Аутентификация и роли:** сессия хранится в подписанной cookie Flask, роль (`guest`, `patient`, `admin`) проверяется по БД; учётная запись администратора инициализируется из `ADMIN_EMAIL` / `ADMIN_PASSWORD`.
- **Привязка записи:** запись привязывается к `owner_user_id` авторизованного аккаунта, при этом ФИО и телефон пациента могут быть указаны для другого человека (`patient_reference` формируется из нормализованного номера телефона).

## Защита данных и ограничения безопасности

- Оформление записи доступно только авторизованным пользователям (`401 Unauthorized` для гостей).
- Пароли хранятся в виде хэша (`werkzeug.security`) и никогда не возвращаются в ответах API.
- Запрещён сбор и хранение чувствительных медицинских данных (диагнозов, жалоб, результатов анализов, полисов и паспортных данных).
- В логах фиксируются только технические идентификаторы и сквозной заголовок трассировки `x-correlation-id`.
- Внутренние межсервисные маршруты (`/internal/v1/...`) закрыты от внешнего доступа на уровне Nginx.
- Установлено ограничение на размер тела входящего HTTP-запроса (`64 KiB`).
