
1. Требования

Установите и запустите Docker Desktop (Windows / macOS) или Docker Engine + Docker Compose (Linux). Ставить Python, PostgreSQL и Nginx вручную не нужно.

2. Запуск проекта

В терминале из корневой папки hospital:
bash
cp .env.example .env
docker compose up --build
Используйте код с осторожностью.
• Фоновый запуск: docker compose up --build -d (логи: docker compose logs -f).
• Остановка: docker compose down.
• Полный сброс БД: docker compose down -v && docker compose up --build.
При первом старте сервис Specialists автоматически наполняет базу тестовыми врачами и расписанием на 14 дней.

Проверка работы


Веб-интерфейс и документация

• Сайт: http://localhost:8090 (порт настраивается через FRONTEND_PORT в .env)
• Swagger UI: http://localhost:8090/docs
• Администратор по умолчанию: admin@poliklinika.test / admin123 (для записи к врачу зарегистрируйте обычный аккаунт на сайте).

Health-check сервисов

bash
curl -s http://localhost:8090/health/specialists
curl -s http://localhost:8090/health/appointments
curl -s http://localhost:8090/health/notifications
# Ожидаемый ответ: {"service":"...","status":"ok"}
Используйте код с осторожностью.

Примеры API-запросов (через curl)

bash
# 1. Вход и сохранение cookie
curl -s -c cookies.txt http://localhost:8090/api/appointments/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@poliklinika.test","password":"admin123"}'

# 2. Создание записи (укажите актуальный свободный slot_id)
curl -s -b cookies.txt http://localhost:8090/api/appointments/v1/appointments \
  -H 'Content-Type: application/json' \
  -d '{"appointment_reference":"APPOINTMENT-TEST-001","patient_name":"Иванов Иван Иванович","patient_phone":"+7 999 123-45-67","slot_id":1}'
Используйте код с осторожностью.

Архитектура и базы данных


Компонент	Назначение	База данных
Specialists
	Врачи, слоты расписания, атомарное бронирование (book/release)	specialists
Appointments
	Авторизация, создание/отмена записей, админ-API, outbox событий	appointments
Notifications
	Регистрация уведомлений без медицинских подробностей	notifications
Frontend
	Пользовательский интерфейс и reverse-proxy на Nginx	—

Общие утилиты (ошибки, работа с датами, конфигурация) вынесены в packages/common.

Доступ к PostgreSQL

Подключиться к консоли БД внутри контейнера (логин/пароль по умолчанию: poliklinika / poliklinika_dev):
bash
docker compose exec postgres psql -U poliklinika
