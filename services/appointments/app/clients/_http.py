from flask import current_app, g


def headers() -> dict:
    return {"X-Correlation-Id": getattr(g, "correlation_id", "unknown")}


def timeout() -> float:
    return current_app.config["REQUEST_TIMEOUT_SECONDS"]


def specialists_url(path: str) -> str:
    return f"{current_app.config['SPECIALISTS_SERVICE_URL']}{path}"


def notifications_url(path: str) -> str:
    return f"{current_app.config['NOTIFICATIONS_SERVICE_URL']}{path}"
