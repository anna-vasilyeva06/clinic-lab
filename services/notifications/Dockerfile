FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/packages/common

COPY services/notifications/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY packages/common /packages/common
COPY services/notifications/ .
RUN chmod +x /app/entrypoint.sh

EXPOSE 8000

CMD ["./entrypoint.sh"]
