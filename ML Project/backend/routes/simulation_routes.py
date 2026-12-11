from flask import Blueprint, current_app, jsonify, request

from backend.config import MODEL_VERSION
from backend.db.repository import add_run
from backend.simulation.simulator import simulate

bp = Blueprint("simulation", __name__)


@bp.post("/api/simulation/scores")
def simulation_scores():
    body = request.get_json(silent=True) or {}
    result = simulate(body.get("selected_class"), "Air", body.get("features", {}), body.get("seed", 17))
    return jsonify({"selected_class": result["selected_class"], "scores": result["scores"],
                    "disclaimer": result["disclaimer"]})


@bp.post("/api/simulation")
def simulation():
    body = request.get_json(silent=True) or {}
    result = simulate(body.get("selected_class"), body.get("mode"), body.get("features", {}), body.get("seed", 17))
    score = result["scores"][result["selected_mode"]]
    record_id = add_run(body.get("location_label", "Demo location"), result["selected_class"], result["selected_mode"],
                        score, MODEL_VERSION)
    result["history_id"] = record_id
    return jsonify(result)
