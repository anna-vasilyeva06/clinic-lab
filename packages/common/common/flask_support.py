import logging
import uuid

from flask import Flask, g, request

from common.errors import register_error_handlers


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO)


def bind_correlation_hooks(app: Flask) -> None:
    @app.before_request
    def bind_correlation_id():
        g.correlation_id = request.headers.get("X-Correlation-Id") or str(uuid.uuid4())

    @app.after_request
    def attach_correlation_id(response):
        response.headers["X-Correlation-Id"] = getattr(g, "correlation_id", "")
        return response


def setup_service_app(app: Flask) -> None:
    configure_logging()
    register_error_handlers(app)
    bind_correlation_hooks(app)
