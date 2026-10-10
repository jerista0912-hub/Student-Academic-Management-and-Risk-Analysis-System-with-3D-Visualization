"""Prediction helpers for the trained synthetic student-risk model."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd


MODEL_PATH = Path(__file__).resolve().parent / "student_risk_model.joblib"


@lru_cache(maxsize=1)
def _load_bundle() -> dict[str, Any] | None:
    if not MODEL_PATH.exists():
        return None
    return joblib.load(MODEL_PATH)


def predict_risk(features: dict[str, Any]) -> dict[str, Any] | None:
    """Return an ML risk prediction, or None until a model is trained."""
    if not features:
        return None
    bundle = _load_bundle()
    if not bundle:
        return None

    if any(features.get(column) is None for column in bundle["feature_columns"]):
        return None
    frame = pd.DataFrame([{column: features.get(column) for column in bundle["feature_columns"]}])
    model = bundle["model"]
    prediction = str(model.predict(frame)[0]).upper()
    probabilities = model.predict_proba(frame)[0]
    classes = model.named_steps["classifier"].classes_
    confidence = max(float(value) for value in probabilities)
    importance = bundle.get("feature_importance") or {}
    if not importance:
        model = bundle.get("model")
        classifier = model.named_steps["classifier"] if hasattr(model, "named_steps") else model
        if hasattr(classifier, "coef_"):
            coef = np.abs(classifier.coef_)
            if coef.ndim == 2:
                importance = {
                    column: float(value)
                    for column, value in zip(bundle["feature_columns"], coef.mean(axis=0))
                }
            else:
                importance = {
                    column: float(value)
                    for column, value in zip(bundle["feature_columns"], np.abs(coef))
                }
    return {
        "risk_level": prediction,
        "prediction": "At Risk" if prediction == "HIGH" else "Monitor" if prediction == "MEDIUM" else "On Track",
        "confidence": round(confidence, 4),
        "probabilities": {
            str(label).upper(): round(float(value), 4)
            for label, value in zip(classes, probabilities)
        },
        "important_features": [
            {"feature": name, "importance": value}
            for name, value in list(importance.items())[:5]
        ],
        "model_version": bundle.get("model_version"),
    }
