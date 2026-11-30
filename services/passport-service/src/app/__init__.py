from flask import Flask
from werkzeug.exceptions import RequestEntityTooLarge

from app.config import Config
from app.extensions import init_extensions
from app.routes import register_routes
from app.utils.api_response import error_response


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    init_extensions(app)
    register_routes(app)
    register_error_handlers(app)

    return app


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(_):
        return error_response(
            message="File too large. Maximum size is 5MB.",
            code="FILE_TOO_LARGE",
            status_code=413,
        )

    @app.errorhandler(404)
    def handle_not_found(_):
        return error_response(
            message="Resource not found.",
            code="NOT_FOUND",
            status_code=404,
        )

    @app.errorhandler(500)
    def handle_internal_error(_):
        return error_response(
            message="Internal server error.",
            code="INTERNAL_ERROR",
            status_code=500,
        )