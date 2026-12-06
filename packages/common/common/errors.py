from flask import jsonify


class AppError(Exception):
    def __init__(self, code: str, message: str, status_code: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        return (
            jsonify({"error": {"code": err.code, "message": err.message}}),
            err.status_code,
        )

    @app.errorhandler(404)
    def handle_not_found(_err):
        return (
            jsonify({"error": {"code": "NOT_FOUND", "message": "Ресурс не найден"}}),
            404,
        )

    @app.errorhandler(405)
    def handle_method_not_allowed(_err):
        return (
            jsonify(
                {
                    "error": {
                        "code": "METHOD_NOT_ALLOWED",
                        "message": "Метод не поддерживается",
                    }
                }
            ),
            405,
        )

    @app.errorhandler(413)
    def handle_too_large(_err):
        return (
            jsonify(
                {
                    "error": {
                        "code": "PAYLOAD_TOO_LARGE",
                        "message": "Слишком большой запрос",
                    }
                }
            ),
            413,
        )

    @app.errorhandler(Exception)
    def handle_unexpected(_err):
        app.logger.exception("unexpected_error")
        return (
            jsonify(
                {
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": "Внутренняя ошибка сервиса",
                    }
                }
            ),
            500,
        )
