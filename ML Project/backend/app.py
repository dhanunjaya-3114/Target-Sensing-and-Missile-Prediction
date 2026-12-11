"""Flask application factory for the local educational weather and ML demo."""
import json
import os

from flask import Flask, jsonify, send_from_directory

from backend.config import METRICS_PATH, MODEL_PATH, MODEL_VERSION, ROOT
from backend.routes.environment_routes import bp as environment_bp
from backend.routes.history_routes import bp as history_bp
from backend.routes.location_routes import bp as location_bp
from backend.routes.prediction_routes import bp as prediction_bp
from backend.routes.simulation_routes import bp as simulation_bp


def create_app():
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 32 * 1024
    model = None
    metrics = None
    if MODEL_PATH.is_file():
        try:
            import joblib
            model = joblib.load(MODEL_PATH)
        except Exception:
            model = None
    if METRICS_PATH.is_file():
        try:
            metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            metrics = None
    app.extensions["model"] = model
    app.extensions["metrics"] = metrics
    app.extensions["last_environment"] = None
    for blueprint in (location_bp, environment_bp, prediction_bp, simulation_bp, history_bp):
        app.register_blueprint(blueprint)

    @app.get("/")
    def home():
        return send_from_directory(ROOT.parent, "index.html")

    @app.get("/<path:asset>")
    def frontend_assets(asset):
        if asset.startswith("api/"):
            return jsonify({"error": {"code": "NOT_FOUND", "message": "API route not found."}}), 404
        return send_from_directory(ROOT.parent, asset)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "model_loaded": model is not None, "model_version": MODEL_VERSION,
                        "data_mode": "synthetic-model/live-weather"})

    @app.get("/api/map/config")
    def map_config():
        return jsonify({
            "tile_url": os.environ.get("ORBITAL_MAP_TILES_URL", "https://tile.openstreetmap.org/{z}/{x}/{y}.png"),
            "attribution": os.environ.get("ORBITAL_MAP_ATTRIBUTION", '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap contributors</a>'),
        })

    @app.errorhandler(ValueError)
    def invalid_input(error):
        return jsonify({"error": {"code": "INVALID_INPUT", "message": str(error)}}), 400

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": {"code": "NOT_FOUND", "message": "The requested resource was not found."}}), 404

    @app.errorhandler(413)
    def request_too_large(_error):
        return jsonify({"error": {"code": "REQUEST_TOO_LARGE", "message": "Request body exceeds 32 KB."}}), 413

    @app.errorhandler(500)
    def server_error(_error):
        return jsonify({"error": {"code": "INTERNAL_ERROR", "message": "The request could not be completed."}}), 500

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=5000, debug=False)
