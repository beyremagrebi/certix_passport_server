from flask import current_app, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.config import Config
from app.services.passport import PassportService
from app.utils.api_response import error_response, success_response


@jwt_required()
def get_my_passport():
    """Get aggregated passport data for the current user."""
    try:
        user_id = get_jwt_identity()
        current_app.logger.info(f"Passport request for user_id: {user_id}")
        
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return error_response(
                message="Authorization header missing or invalid",
                code="INVALID_AUTH_HEADER",
                status_code=401,
            )
        access_token = auth_header[len("Bearer "):]

        passport_service = PassportService(Config)
        try:
            passport_data = passport_service.get_my_passport(access_token)
        finally:
            passport_service.close()
        
        current_app.logger.info(f"Passport data retrieved: profile={passport_data.profile is not None}, items={len(passport_data.items)}, partial={passport_data.partial}, errors={passport_data.errors}")

        response_data = {
            "profile": passport_data.profile.model_dump() if passport_data.profile else None,
            "items": [item.model_dump() for item in passport_data.items],
        }

        if passport_data.partial:
            response_data["partial"] = True
            response_data["errors"] = passport_data.errors
            message = "Passport data retrieved (partial - some services unavailable)"
        else:
            message = "Passport data retrieved successfully"

        return success_response(message=message, data=response_data)

    except LookupError:
        return error_response(
            message="User not found",
            code="USER_NOT_FOUND",
            status_code=404,
        )
    except ValueError as e:
        current_app.logger.error(f"ValueError in passport: {e}")
        return error_response(
            message=str(e),
            code="VALIDATION_ERROR",
            status_code=400,
        )
    except Exception:
        current_app.logger.exception("Passport aggregation error")
        return error_response(
            message="Failed to retrieve passport data",
            code="PASSPORT_ERROR",
            status_code=500,
        )