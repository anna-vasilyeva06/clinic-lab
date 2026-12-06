import httpx

from app.clients._http import headers, specialists_url, timeout
from app.clients.errors import SpecialistsClientError, TimeoutClientError


def _raise_http_error(exc: Exception):
    if isinstance(exc, httpx.TimeoutException):
        raise TimeoutClientError("SPECIALISTS_TIMEOUT", "Таймаут Specialists") from exc
    raise SpecialistsClientError(
        "SPECIALISTS_UNAVAILABLE", "Specialists недоступен"
    ) from exc


def list_specialists() -> list:
    url = specialists_url("/api/v1/specialists")
    try:
        with httpx.Client(timeout=timeout()) as client:
            resp = client.get(url, headers=headers())
    except httpx.HTTPError as exc:
        _raise_http_error(exc)
    if resp.status_code >= 400:
        raise SpecialistsClientError(
            "SPECIALISTS_UNAVAILABLE", "Не удалось получить специалистов", resp.status_code
        )
    return resp.json().get("items", [])


def create_specialist(data: dict) -> dict:
    url = specialists_url("/api/v1/specialists")
    try:
        with httpx.Client(timeout=timeout()) as client:
            resp = client.post(url, json=data, headers=headers())
    except httpx.HTTPError as exc:
        _raise_http_error(exc)
    if resp.status_code >= 400:
        body = resp.json() if resp.content else {}
        err = body.get("error", {})
        raise SpecialistsClientError(
            err.get("code", "SPECIALISTS_ERROR"),
            err.get("message", "Не удалось создать специалиста"),
            resp.status_code,
        )
    return resp.json()


def update_specialist(specialist_id: int, data: dict) -> dict:
    url = specialists_url(f"/internal/v1/specialists/{specialist_id}")
    try:
        with httpx.Client(timeout=timeout()) as client:
            resp = client.put(url, json=data, headers=headers())
    except httpx.HTTPError as exc:
        _raise_http_error(exc)
    if resp.status_code >= 400:
        body = resp.json() if resp.content else {}
        err = body.get("error", {})
        raise SpecialistsClientError(
            err.get("code", "SPECIALISTS_ERROR"),
            err.get("message", "Не удалось обновить специалиста"),
            resp.status_code,
        )
    return resp.json()


def delete_specialist(specialist_id: int) -> dict:
    url = specialists_url(f"/internal/v1/specialists/{specialist_id}")
    try:
        with httpx.Client(timeout=timeout()) as client:
            resp = client.delete(url, headers=headers())
    except httpx.HTTPError as exc:
        _raise_http_error(exc)
    if resp.status_code >= 400:
        body = resp.json() if resp.content else {}
        err = body.get("error", {})
        raise SpecialistsClientError(
            err.get("code", "SPECIALISTS_ERROR"),
            err.get("message", "Не удалось удалить специалиста"),
            resp.status_code,
        )
    return resp.json()


def get_slot(slot_id: int) -> dict:
    url = specialists_url(f"/api/v1/slots/{slot_id}")
    try:
        with httpx.Client(timeout=timeout()) as client:
            resp = client.get(url, headers=headers())
    except httpx.HTTPError as exc:
        _raise_http_error(exc)

    if resp.status_code == 404:
        raise SpecialistsClientError("SLOT_NOT_FOUND", "Интервал не найден", 404)
    if resp.status_code >= 400:
        body = resp.json() if resp.content else {}
        err = body.get("error", {})
        raise SpecialistsClientError(
            err.get("code", "SPECIALISTS_ERROR"),
            err.get("message", "Ошибка Specialists"),
            resp.status_code,
        )
    return resp.json()


def get_specialist(specialist_id: int) -> dict:
    url = specialists_url(f"/api/v1/specialists/{specialist_id}")
    try:
        with httpx.Client(timeout=timeout()) as client:
            resp = client.get(url, headers=headers())
    except httpx.HTTPError as exc:
        _raise_http_error(exc)
    if resp.status_code >= 400:
        raise SpecialistsClientError(
            "SPECIALISTS_ERROR", "Не удалось получить специалиста", resp.status_code
        )
    return resp.json()


def book_slot(slot_id: int, appointment_id: int) -> dict:
    url = specialists_url(f"/internal/v1/slots/{slot_id}/book")
    try:
        with httpx.Client(timeout=timeout()) as client:
            resp = client.post(
                url,
                json={"appointment_id": appointment_id},
                headers=headers(),
            )
    except httpx.HTTPError as exc:
        _raise_http_error(exc)

    if resp.status_code == 409:
        body = resp.json() if resp.content else {}
        err = body.get("error", {})
        raise SpecialistsClientError(
            err.get("code", "SLOT_ALREADY_BOOKED"),
            err.get("message", "Выбранное время уже занято"),
            409,
        )
    if resp.status_code >= 400:
        body = resp.json() if resp.content else {}
        err = body.get("error", {})
        raise SpecialistsClientError(
            err.get("code", "SPECIALISTS_ERROR"),
            err.get("message", "Ошибка резервирования"),
            resp.status_code,
        )
    return resp.json()


def get_reservation(appointment_id: int) -> dict:
    url = specialists_url(
        f"/internal/v1/appointments/{appointment_id}/slot-reservation"
    )
    try:
        with httpx.Client(timeout=timeout()) as client:
            resp = client.get(url, headers=headers())
    except httpx.HTTPError as exc:
        _raise_http_error(exc)
    if resp.status_code >= 400:
        raise SpecialistsClientError(
            "SPECIALISTS_ERROR", "Не удалось проверить резервирование", resp.status_code
        )
    return resp.json()


def release_slot(slot_id: int, appointment_id: int) -> dict:
    url = specialists_url(f"/internal/v1/slots/{slot_id}/release")
    try:
        with httpx.Client(timeout=timeout()) as client:
            resp = client.post(
                url,
                json={"appointment_id": appointment_id},
                headers=headers(),
            )
    except httpx.HTTPError as exc:
        _raise_http_error(exc)
    if resp.status_code >= 400:
        body = resp.json() if resp.content else {}
        err = body.get("error", {})
        raise SpecialistsClientError(
            err.get("code", "SPECIALISTS_ERROR"),
            err.get("message", "Ошибка освобождения интервала"),
            resp.status_code,
        )
    return resp.json()
