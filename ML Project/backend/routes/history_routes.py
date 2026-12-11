from flask import Blueprint, jsonify

from backend.db.repository import delete_run, list_runs

bp = Blueprint("history", __name__)


@bp.get("/api/history")
def history():
    return jsonify({"runs": list_runs()})


@bp.delete("/api/history/<int:run_id>")
def remove_run(run_id):
    if not delete_run(run_id):
        return jsonify({"error": {"code": "HISTORY_NOT_FOUND", "message": "That history record does not exist."}}), 404
    return jsonify({"deleted": True, "id": run_id})
