from flask import Flask

from app.routes.health import health_bp
from app.routes.passport import passport_bp


def register_routes(app: Flask) -> None:
    app.register_blueprint(health_bp)
    app.register_blueprint(passport_bp)