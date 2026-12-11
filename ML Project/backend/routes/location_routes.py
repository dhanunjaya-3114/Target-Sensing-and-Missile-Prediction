from flask import Blueprint, jsonify, request

from backend.services.location_service import coordinate_location, search
from backend.services.provider_errors import ProviderUnavailable

bp = Blueprint("location", __name__)


@bp.get("/api/location/search")
def search_locations():
    try:
        matches = search(request.args.get("q", ""))
    except ProviderUnavailable as error:
        return jsonify({"error": {"code": "GEOCODER_UNAVAILABLE", "message": str(error), "fallback_available": True}}), 503
    return jsonify({"results": matches, "source_status": "LIVE", "source": "Photon / OpenStreetMap"})


@bp.post("/api/location/coordinates")
def coordinates():
    body = request.get_json(silent=True) or {}
    place = coordinate_location(body.get("latitude"), body.get("longitude"), body.get("name"))
    return jsonify(place)
