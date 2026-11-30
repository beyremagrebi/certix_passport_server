from flask import Blueprint, jsonify

from app.controllers.passport import get_my_passport

passport_bp = Blueprint("passport", __name__)


@passport_bp.route("/test")
def test():
    return jsonify({"message": "Passport service routes working"})


passport_bp.add_url_rule("/me", view_func=get_my_passport, methods=["GET"])