"""Shared synthetic feature schema and pipeline factory."""
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMERIC_FEATURES = ("temperature", "humidity", "wind_speed", "elevation")
CATEGORICAL_FEATURES = ("terrain", "atmosphere")
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def _encoder():
    try:
        return OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    except TypeError:  # scikit-learn before 1.2
        return OneHotEncoder(handle_unknown="ignore", sparse=False)


def make_preprocessor(scale_numeric=False):
    numeric_steps = [("impute", SimpleImputer(strategy="median"))]
    if scale_numeric:
        numeric_steps.append(("scale", StandardScaler()))
    numeric = Pipeline(numeric_steps)
    categorical = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("onehot", _encoder()),
    ])
    return ColumnTransformer([
        ("numeric", numeric, list(range(len(NUMERIC_FEATURES)))),
        ("categorical", categorical, list(range(len(NUMERIC_FEATURES), len(FEATURES)))),
    ])


def make_pipeline(estimator, scale_numeric=False):
    return Pipeline([("preprocess", make_preprocessor(scale_numeric)), ("classifier", estimator)])
