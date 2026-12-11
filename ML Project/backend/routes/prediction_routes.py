from flask import Blueprint, current_app, jsonify, request

from backend.ml.predict import predict

bp = Blueprint("prediction", __name__)


@bp.post("/api/predict")
def prediction():
    body = request.get_json(silent=True) or {}
    model = current_app.extensions.get("model")
    if model is None:
        return jsonify({"error": {"code": "MODEL_UNAVAILABLE", "message": "Generate the synthetic dataset and train the model first.", "fallback_available": False}}), 503
    result = predict(model, body.get("features", body))
    return jsonify(result)


@bp.get("/api/model/metrics")
def metrics():
    data = current_app.extensions.get("metrics")
    if data is None:
        return jsonify({"error": {"code": "METRICS_UNAVAILABLE", "message": "Run the training command to compute model metrics."}}), 503
    return jsonify(data)


@bp.get("/api/model/explanation")
def explanation():
    data = current_app.extensions.get("metrics")
    if data is None:
        return jsonify({"error": {"code": "EXPLANATION_UNAVAILABLE", "message": "Train the synthetic model first."}}), 503
    return jsonify({"feature_importance": data["feature_importance"],
                    "disclaimer": "Global importance reflects artificial rules in the synthetic teaching dataset; it does not establish causation."})
