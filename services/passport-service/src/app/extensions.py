from flask_jwt_extended import JWTManager

jwt = JWTManager()


def init_extensions(app):
    jwt.init_app(app)