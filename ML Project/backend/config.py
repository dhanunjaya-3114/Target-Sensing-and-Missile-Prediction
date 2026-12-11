from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
MODEL_PATH = DATA_DIR / "synthetic_classifier.joblib"
METRICS_PATH = DATA_DIR / "model_metrics.json"
DATASET_PATH = DATA_DIR / "synthetic_dataset.csv"
DATABASE_PATH = DATA_DIR / "history.sqlite3"
MODEL_VERSION = "synthetic-rf-v2"
CLASSES = ("Ballistic Missile", "Air Missile", "Long-Range Missile")
MODES = ("Air", "Land", "Water")
