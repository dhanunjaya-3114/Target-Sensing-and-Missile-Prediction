"""Fit, compare, evaluate and save synthetic classification pipelines."""
import csv
import json

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

from backend.config import CLASSES, DATASET_PATH, DATA_DIR, METRICS_PATH, MODEL_PATH, MODEL_VERSION
from backend.ml.generate_dataset import generate_dataset
from backend.ml.preprocessing import FEATURES, make_pipeline
import joblib

SEED = 161803


def train_model():
    if not DATASET_PATH.exists():
        generate_dataset()
    with DATASET_PATH.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    x = [[float(row[key]) for key in FEATURES[:4]] + [row[key] for key in FEATURES[4:]] for row in rows]
    y = [row["fictional_class"] for row in rows]
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=.2, random_state=SEED, stratify=y)
    estimators = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=SEED),
        "Decision Tree": DecisionTreeClassifier(max_depth=8, random_state=SEED),
        "Random Forest": RandomForestClassifier(n_estimators=120, max_depth=9, min_samples_leaf=2,
                                                 random_state=SEED, n_jobs=1),
    }
    comparison = {}
    fitted = {}
    for name, estimator in estimators.items():
        model = make_pipeline(estimator, scale_numeric=(name == "Logistic Regression"))
        model.fit(x_train, y_train)
        predicted = model.predict(x_test)
        comparison[name] = {
            "accuracy": round(float(accuracy_score(y_test, predicted)), 4),
            "precision_macro": round(float(precision_score(y_test, predicted, average="macro", zero_division=0)), 4),
            "recall_macro": round(float(recall_score(y_test, predicted, average="macro", zero_division=0)), 4),
            "f1_macro": round(float(f1_score(y_test, predicted, average="macro", zero_division=0)), 4),
        }
        fitted[name] = model
    final_model = fitted["Random Forest"]
    predictions = final_model.predict(x_test)
    classifier = final_model.named_steps["classifier"]
    preprocessor = final_model.named_steps["preprocess"]
    names = preprocessor.get_feature_names_out()
    importances = classifier.feature_importances_
    feature_importance = sorted(
        ({"feature": str(name).replace("numeric__", "").replace("categorical__", ""),
          "importance": round(float(value), 6)} for name, value in zip(names, importances)),
        key=lambda item: item["importance"], reverse=True)
    metrics = {
        "model_version": MODEL_VERSION,
        "dataset_rows": len(rows),
        "train_rows": len(x_train),
        "test_rows": len(x_test),
        "class_labels": list(CLASSES),
        "comparison": comparison,
        "final_model": "Random Forest",
        "confusion_matrix": confusion_matrix(y_test, predictions, labels=list(CLASSES)).tolist(),
        "feature_importance": feature_importance,
        "disclaimer": "Computed on a held-out split of an artificial teaching dataset; not evidence about real-world behavior.",
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_model, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    result = train_model()
    print(f"Saved fitted synthetic pipeline to {MODEL_PATH}; held-out accuracy: {result['comparison']['Random Forest']['accuracy']:.3f}")
