"""Input validation and inference using the model loaded by the app."""
import math

from backend.config import CLASSES, MODEL_VERSION
from backend.ml.preprocessing import FEATURES

BOUNDS = {"temperature": (-80, 65), "humidity": (0, 100), "wind_speed": (0, 250), "elevation": (-500, 9000)}
TERRAINS = {"Plain", "Plateau", "Mountain", "Coastal", "Desert", "Unknown"}
ATMOSPHERES = {"Normal", "Humid", "Dry", "Unstable", "Unknown"}


def validate_features(payload):
    if not isinstance(payload, dict):
        raise ValueError("Features must be a JSON object.")
    result = []
    for name in FEATURES[:4]:
        value = payload.get(name)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number.")
        low, high = BOUNDS[name]
        if not low <= value <= high:
            raise ValueError(f"{name} must be between {low} and {high}.")
        result.append(float(value))
    terrain = payload.get("terrain")
    atmosphere = payload.get("atmosphere")
    if terrain not in TERRAINS:
        raise ValueError("terrain must be a supported category.")
    if atmosphere not in ATMOSPHERES:
        raise ValueError("atmosphere must be a supported category.")
    return result + [terrain, atmosphere]


def predict(model, payload):
    values = validate_features(payload)
    probabilities = model.predict_proba([values])[0]
    return {"probabilities": {label: round(float(prob), 6) for label, prob in zip(model.classes_, probabilities)},
            "model_version": MODEL_VERSION,
            "disclaimer": "Synthetic-data class probabilities are educational outputs, not physical accuracy or real-world guidance."}
