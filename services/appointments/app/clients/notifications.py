import logging

import httpx
from flask import g

from app.clients._http import headers, notifications_url, timeout

logger = logging.getLogger(__name__)


def send_notification(path: str, payload: dict) -> bool:
    """Returns True if delivered, False if pending due to unavailability."""
    url = notifications_url(path)
    try:
        with httpx.Client(timeout=timeout()) as client:
            resp = client.post(url, json=payload, headers=headers())
        return resp.status_code < 400
    except httpx.HTTPError:
        logger.info(
            "notification_delivery_failed",
            extra={
                "event": "notification_pending",
                "appointment_id": payload.get("appointment_id"),
                "correlation_id": getattr(g, "correlation_id", None),
            },
        )
        return False
