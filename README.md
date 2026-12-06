# Учебная поликлиника (Flask)

Система записи к врачу из нескольких маленьких сервисов: **Specialists**, **Appointments**, **Notifications** и сайт **Frontend**.

> Учебный проект. Только вымышленные врачи и пациенты.  
> Не используйте настоящие ФИО, полисы, диагнозы и персональные данные.

Схема сервисов: [docs/architecture.md](docs/architecture.md).

---

## Что нужно установить один раз

Проект запускается через **Docker** — это программа, которая сама поднимает базу данных, сервисы и сайт в изолированных «контейнерах». Вам не нужно вручную ставить Python, PostgreSQL и nginx.

1. Установите [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Windows / macOS) или Docker Engine + Docker Compose (Linux).
2. После установки откройте Docker Desktop и дождитесь статуса **Running**.
3. Откройте терминал в папке проекта `hospital` (там, где лежит этот `README.md`).

Проверка, что Docker работает:

```bash
docker --version
docker compose version
```

Обе команды должны показать номер версии, а не ошибку «command not found».

---

## Как запустить

В терминале из корня проекта:

```bash
# 1) настройки (можно не менять — подойдут значения по умолчанию)
cp .env.example .env

# 2) сборка и запуск всего стека
docker compose up --build
```

Первый запуск может занять несколько минут: Docker скачает образы и соберёт сервисы.

Когда всё поднялось, в логах появятся строки вроде `database ready` и ответы nginx. **Не закрывайте** это окно терминала — пока команда работает, сайт доступен.

Чтобы остановить:

- в том же терминале нажмите `Ctrl+C`, затем выполните:

```bash
docker compose down
```

### Запуск «в фоне»

Если не хотите держать логи на экране:

```bash
docker compose up --build -d
```

Смотреть логи:

```bash
docker compose logs -f
```

Остановить фоновый запуск:

```bash
docker compose down
```

### Если что-то «сломалось» или данные старые

Полный сброс (удалит учебные данные в базах):

```bash
docker compose down -v
docker compose up --build
```

При старте сервис **Specialists** сам создаёт вымышленных врачей (Ирина Соколова, Павел Орлов и др.) и расписание на 14 дней, если база пустая. Отдельный контейнер `seed` больше не используется.

---

## Как проверить, что всё работает

### 1. Откройте сайт

В браузере: [http://localhost:8090](http://localhost:8090)

Ожидаемо:

- открывается форма входа; зарегистрируйтесь или войдите;
- после входа виден список специалистов (он создаётся автоматически при первом запуске);
- можно выбрать врача, свободное время и создать запись;
- в личном кабинете видны ваши записи и уведомления, там же запись можно отменить;
- администратор видит вкладку «Админка» и может добавлять, редактировать и удалять специалистов, а также добавлять/удалять клиентов.

Админ по умолчанию: `admin@poliklinika.test` / `admin123`. Логин и пароль задаются в `.env` (`ADMIN_EMAIL`, `ADMIN_PASSWORD`). Для записи к врачу нужен обычный аккаунт — регистрация доступна на сайте.

Порт задаётся в `.env` (`FRONTEND_PORT`, по умолчанию `8090`). Если порт занят — поменяйте значение и перезапустите `docker compose up --build`.

### 2. Проверка «сервис жив» через терминал

```bash
curl -s http://localhost:8090/health/specialists
curl -s http://localhost:8090/health/appointments
curl -s http://localhost:8090/health/notifications
```

Ожидаемый ответ вида:

```json
{"service":"specialists","status":"ok"}
```

### Swagger UI

Откройте **http://localhost:8090/docs**.

### 3. Проверка через API (необязательно)

Войти и сохранить cookie:

```bash
curl -s -c cookies.txt http://localhost:8090/api/appointments/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@poliklinika.test","password":"admin123"}'
```

Создать запись от имени пользователя (подставьте реальный свободный `slot_id` со сайта):

```bash
curl -s -b cookies.txt http://localhost:8090/api/appointments/v1/appointments \
  -H 'Content-Type: application/json' \
  -d '{"appointment_reference":"APPOINTMENT-TEST-001","patient_name":"Иванов Иван Иванович","patient_phone":"+7 999 123-45-67","slot_id":1}'
```

Обновить данные специалиста (только для вошедшего админа):

```bash
curl -s -b cookies.txt -X PUT http://localhost:8090/api/appointments/v1/admin/specialists/1 \
  -H 'Content-Type: application/json' \
  -d '{"display_name":"Новое Имя","office_code":"205","status":"active"}'
```

---

## Как посмотреть базу данных

База **PostgreSQL** крутится внутри Docker и снаружи по умолчанию не открыта портом. Смотреть данные удобнее командой `docker compose exec` — она заходит «внутрь» контейнера с Postgres.

Сначала убедитесь, что стек запущен (`docker compose up` или `-d`).

### Интерактивная консоль

```bash
docker compose exec postgres psql -U poliklinika
```

Внутри `psql`:

```sql
\l                  -- список баз
\c specialists      -- переключиться на базу специалистов
\dt                 -- список таблиц
SELECT * FROM specialists;
SELECT id, specialist_id, status, starts_at FROM slots LIMIT 20;

\c appointments
SELECT id, patient_reference, patient_name, patient_phone, status, slot_id FROM appointments;

\c notifications
SELECT id, event_type, appointment_id, office_code, text FROM notifications;

\q                  -- выход
```

Логин/пароль по умолчанию: `poliklinika` / `poliklinika_dev` (см. `.env`).

### Один запрос без входа в консоль

Специалисты:

```bash
docker compose exec postgres psql -U poliklinika -d specialists \
  -c 'SELECT id, display_name, specialty_code, office_code, status FROM specialists;'
```

Слоты:

```bash
docker compose exec postgres psql -U poliklinika -d specialists \
  -c 'SELECT id, specialist_id, status, starts_at, ends_at, appointment_id FROM slots ORDER BY id LIMIT 30;'
```

Записи:

```bash
docker compose exec postgres psql -U poliklinika -d appointments \
  -c 'SELECT id, appointment_reference, patient_reference, status, slot_id FROM appointments;'
```

Уведомления:

```bash
docker compose exec postgres psql -U poliklinika -d notifications \
  -c 'SELECT id, event_type, appointment_id, office_code, text FROM notifications;'
```

### Какие базы есть

| База | Что хранит |
|------|------------|
| `specialists` | врачи и интервалы (`specialists`, `slots`) |
| `appointments` | записи и outbox событий |
| `notifications` | учебные уведомления |

При первом старте Postgres выполняет `scripts/init-databases.sql` (создаёт три базы). Таблицы сервисы создают сами при старте.

---

## Сервисы (кратко)

| Сервис | Назначение |
|--------|------------|
| Specialists | Специалисты и интервалы, атомарное book/release |
| Appointments | Аккаунты, вход, создание/отмена записей, админ-API, outbox |
| Notifications | Учебные уведомления без медподробностей |
| Frontend | UI + nginx-прокси к публичным API |
| postgres | Три отдельные учебные БД |

Специалисты и расписание создаются при первом запуске сервиса Specialists.

Общий код: `packages/common` (ошибки, даты, настройка приложения). В контейнерах доступен через `PYTHONPATH`.

---

## Переменные окружения

Файл `.env` (шаблон — `.env.example`):

- `FRONTEND_PORT` — порт сайта (по умолчанию `8090`)
- `POSTGRES_USER` / `POSTGRES_PASSWORD`
- `*_DATABASE_URL` — отдельные URL баз для сервисов
- `SPECIALISTS_SERVICE_URL`, `NOTIFICATIONS_SERVICE_URL`
- `REQUEST_TIMEOUT_SECONDS`
- `APP_SECRET_KEY` — ключ подписи cookie сессии (обязательно заменить в продакшене)
- `ADMIN_EMAIL`, `ADMIN_PASSWORD` — учётные данные администратора

Секреты и реальные пароли в репозиторий не коммитить.

---

## Тесты

Из корня проекта (нужен Python 3.12+ и зависимости):

```bash
python -m pip install -r requirements.txt
python -m pytest
```

Запускаются unit-тесты каждого сервиса и интеграционный сценарий.  
В модульных тестах Appointments внешние HTTP-вызовы замоканы.

---

## Поведение при сбоях и таймаутах

- Таймаут book → статус `confirmation_unknown`; сначала проверьте reservation, не создавайте новую запись «вслепую»
- Specialists недоступен при отмене → `cancellation_pending`
- Notifications недоступен → запись/отмена не откатываются, событие остаётся `pending` в outbox

## Защита данных (учебные правила)

- запись доступна только после входа; пользователь вводит ФИО и телефон, данные привязаны к аккаунту
- пароли хранятся в виде хэша, сессия — подписанная cookie; админ и клиенты разделены ролями
- нет диагнозов, жалоб, полисов, паспортных данных
- уведомления без специализации и медподробностей
- internal API снаружи через nginx не проксируется
- в логах — технические id и `correlation_id`

## Правила расписания

- `starts_at < ends_at`, будущее, 10–120 минут, timezone обязателен, хранение UTC
- пересечение: `new_start < existing_end AND new_end > existing_start`
- соседние интервалы разрешены
- один booked-слот на интервал; нет пересекающихся `confirmed` у одного пациента
