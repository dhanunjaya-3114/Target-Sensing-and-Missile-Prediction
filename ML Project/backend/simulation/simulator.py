"""Generate repeatable, normalized fictional arcs and non-physical demo scores."""
import math

from backend.config import CLASSES, MODES


def simulate(selected_class, mode, features, seed=17):
    if selected_class not in CLASSES:
        raise ValueError("Choose one of the available fictional classes.")
    if mode not in MODES:
        raise ValueError("Mode must be Air, Land, or Water.")
    if not isinstance(features, dict):
        raise ValueError("Simulation features must be a JSON object.")
    smooth = _normalized(features.get("smoothness", .6), "smoothness")
    variation = _normalized(features.get("variation", .3), "variation")
    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**31 - 1:
        raise ValueError("seed must be an integer between 0 and 2147483647.")
    class_index = CLASSES.index(selected_class)
    mode_index = MODES.index(mode)
    # A smooth, fictional arc for display only. These control values are not
    # derived from missile physics, measurements, or a real trajectory model.
    seed_offset = ((seed % 17) - 8) * .0012
    start_y = .10 + seed_offset
    rise_control = .55 + variation * .10 + mode_index * .015
    crest_control = .88 - smooth * .07 + class_index * .01
    end_y = .28 + mode_index * .035 + variation * .025
    points = []
    for index in range(41):
        x = index / 40
        inverse = 1 - x
        y = (inverse ** 3 * start_y
             + 3 * inverse ** 2 * x * rise_control
             + 3 * inverse * x ** 2 * crest_control
             + x ** 3 * end_y)
        points.append({"x": round(x, 4), "y": round(max(0.05, min(.95, y)), 4)})
    base = 54 + smooth * 17 + (1 - variation) * 10
    scores = {name: round(max(0, min(100, base + ((i * 13 + class_index * 7) % 19) - 9)), 1)
              for i, name in enumerate(MODES)}
    return {"selected_class": selected_class, "selected_mode": mode, "points": points,
            "scores": scores,
            "axes": {"x": "Normalized horizontal coordinate", "y": "Normalized vertical coordinate"},
            "disclaimer": "Fictional normalized illustration only. Demo scores are non-physical and do not rank real-world methods."}


def _normalized(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be a finite normalized value between 0 and 1.")
    return float(value)
