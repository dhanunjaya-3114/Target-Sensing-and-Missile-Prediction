from flask import Blueprint, current_app, jsonify, request

from backend.services.environment_service import collect
from backend.services.location_service import coordinate_location
from backend.services.provider_errors import ProviderUnavailable

bp = Blueprint("environment", __name__)


@bp.post("/api/environment")
def environment():
    body = request.get_json(silent=True) or {}
    location = body.get("location")
    if not isinstance(location, dict):
        location = coordinate_location(body.get("latitude"), body.get("longitude"), body.get("name"))
    location = coordinate_location(location.get("latitude"), location.get("longitude"), location.get("name"))
    try:
        result = collect(location)
    except ProviderUnavailable as error:
        return jsonify({"error": {"code": "WEATHER_UNAVAILABLE", "message": str(error)}}), 503
    current_app.extensions["last_environment"] = {**location, **result}
    return jsonify({"location": location, "environment": result})
