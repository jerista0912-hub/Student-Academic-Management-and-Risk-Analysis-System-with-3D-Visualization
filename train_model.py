"""Train and evaluate the corrected v4 runtime-safe student-risk classifier.

Run from the project root with:
	python ai_engine/train_model.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT / "dataset" / "digital_twin_ml_6semester_dataset_v4_runtime_safe.csv"
MODEL_PATH = ROOT / "ai_engine" / "student_risk_model.joblib"
METRICS_PATH = ROOT / "ai_engine" / "student_risk_model_metrics.json"
CANDIDATE_MODEL_PATH = ROOT / "ai_engine" / "student_risk_model_v4_runtime_safe_candidate.joblib"
CANDIDATE_METRICS_PATH = ROOT / "ai_engine" / "student_risk_model_v4_runtime_safe_candidate_metrics.json"
TARGET = "risk_level"
GROUP_COLUMN = "student_id"
RANDOM_STATE = 20260908
LABELS = ["LOW", "MEDIUM", "HIGH"]
FEATURE_COLUMNS = [
    "semester",
    "credits_mean",
    "subjects_registered",
    "attendance_percentage",
    "internal_exam_1",
    "quiz_1",
    "internal_exam_2",
    "quiz_2",
    "assignment_mark",
    "seminar_mark",
    "internal_exam_1_total_50",
    "internal_exam_2_total_50",
    "quiz_average",
    "internal_total_60",
    "internal_converted_40",
]


def load_dataset() -> pd.DataFrame:
    df = pd.read_csv(DATASET_PATH)
    required = {GROUP_COLUMN, "semester_number", TARGET}
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Dataset missing required columns: {missing}")
    if df.empty:
        raise ValueError("Dataset is empty.")
    if df[GROUP_COLUMN].isna().any():
        raise ValueError("student_id contains missing values.")
    if df[TARGET].isna().any():
        raise ValueError("risk_level contains missing values.")
    if "credits_mean" not in df.columns:
        raise ValueError("Dataset missing generated credits_mean column.")
    invalid_labels = sorted(set(df[TARGET].dropna().unique()) - set(LABELS))
    if invalid_labels:
        raise ValueError(f"Dataset contains unsupported risk labels: {invalid_labels}")
    if df.duplicated(subset=[GROUP_COLUMN, "semester_number"]).any():
        raise ValueError("Duplicate student_id + semester_number pairs found.")

    df = df.rename(columns={
        "semester_number": "semester",
        "average_internal_exam_1": "internal_exam_1",
        "average_quiz_1": "quiz_1",
        "average_internal_exam_2": "internal_exam_2",
        "average_quiz_2": "quiz_2",
        "average_assignment_mark": "assignment_mark",
        "average_seminar_mark": "seminar_mark",
        "average_internal_converted": "internal_converted_40",
    })
    df["internal_exam_1_total_50"] = df["internal_exam_1"] + df["quiz_1"]
    df["internal_exam_2_total_50"] = df["internal_exam_2"] + df["quiz_2"]
    df["internal_total_60"] = (((df["internal_exam_1"] + df["quiz_1"]) + (df["internal_exam_2"] + df["quiz_2"])) / 2) + df["assignment_mark"] + df["seminar_mark"]
    df["internal_converted_40"] = df["internal_converted_40"]
    missing_features = [column for column in FEATURE_COLUMNS if column not in df.columns]
    if missing_features:
        raise ValueError(f"Runtime feature adapter missing generated columns: {missing_features}")
    return df


def build_pipeline(model: Any, scale: bool = False) -> Pipeline:
    numeric_steps: list[tuple[str, Any]] = [("imputer", SimpleImputer(strategy="median"))]
    if scale:
        numeric_steps.append(("scaler", StandardScaler()))
    preprocessor = ColumnTransformer(
        [("numeric", Pipeline(numeric_steps), FEATURE_COLUMNS)],
        remainder="drop",
    )
    return Pipeline([("preprocessor", preprocessor), ("classifier", model)])


def fold_metrics(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, Any]:
    labels = LABELS
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true,
        y_pred,
        labels=labels,
        average=None,
        zero_division=0,
    )
    label_to_stats = dict(zip(labels, zip(precision, recall, f1)))
    metrics = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", labels=labels, zero_division=0)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_true, y_pred)), 4),
        "high_precision": round(float(label_to_stats["HIGH"][0]), 4),
        "high_recall": round(float(label_to_stats["HIGH"][1]), 4),
        "high_f1": round(float(label_to_stats["HIGH"][2]), 4),
        "medium_f1": round(float(label_to_stats["MEDIUM"][2]), 4),
        "low_f1": round(float(label_to_stats["LOW"][2]), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
        "class_distribution": {label: int((y_true == label).sum()) for label in labels},
        "classification_report": classification_report(
            y_true,
            y_pred,
            labels=labels,
            output_dict=True,
            zero_division=0,
        ),
    }
    return metrics


def model_summary_for_fold_results(fold_results: list[dict[str, Any]], metric_key: str) -> tuple[float, float]:
    values = [result["metrics"][metric_key] for result in fold_results]
    return float(np.mean(values)), float(np.std(values))


def select_best_model(results: dict[str, Any]) -> str:
    candidates = []
    for name, result in results.items():
        candidates.append((
            result["mean_metrics"]["macro_f1"],
            result["mean_metrics"]["high_recall"],
            result["mean_metrics"]["accuracy"],
            name,
        ))
    return sorted(candidates, key=lambda row: (-row[0], -row[1], -row[2], row[3]))[0][3]


def train_model() -> dict[str, Any]:
    df = load_dataset()
    X = df[FEATURE_COLUMNS]
    y = df[TARGET]
    groups = df[GROUP_COLUMN]

    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    model_results: dict[str, Any] = {}
    all_folds: list[dict[str, Any]] = []
    leakage_ok = True

    candidate_models = {
        "LogisticRegression": LogisticRegression(max_iter=4000, class_weight="balanced", random_state=RANDOM_STATE),
        "RandomForestClassifier": RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
        "GradientBoostingClassifier": GradientBoostingClassifier(random_state=RANDOM_STATE),
    }

    for model_name, estimator in candidate_models.items():
        fold_results: list[dict[str, Any]] = []
        for fold_number, (train_idx, valid_idx) in enumerate(splitter.split(X, y, groups), start=1):
            train_students = set(groups.iloc[train_idx])
            valid_students = set(groups.iloc[valid_idx])
            overlap = train_students & valid_students
            if overlap:
                leakage_ok = False
                raise AssertionError(f"Student leakage detected in {model_name} fold {fold_number}: {sorted(overlap)}")

            x_train = X.iloc[train_idx]
            y_train = y.iloc[train_idx]
            x_valid = X.iloc[valid_idx]
            y_valid = y.iloc[valid_idx]

            pipeline = build_pipeline(estimator, scale=(model_name == "LogisticRegression"))
            pipeline.fit(x_train, y_train)
            y_pred = pipeline.predict(x_valid)
            metrics = fold_metrics(y_valid, y_pred)
            fold_results.append(
                {
                    "fold": fold_number,
                    "train_student_count": len(train_students),
                    "validation_student_count": len(valid_students),
                    "train_student_ids": sorted(train_students),
                    "validation_student_ids": sorted(valid_students),
                    "intersection_count": len(overlap),
                    "metrics": metrics,
                }
            )

        mean_metrics = {}
        std_metrics = {}
        for metric in [
            "accuracy",
            "macro_f1",
            "balanced_accuracy",
            "high_precision",
            "high_recall",
            "high_f1",
            "medium_f1",
            "low_f1",
        ]:
            values = [entry["metrics"][metric] for entry in fold_results]
            mean_metrics[metric] = round(float(np.mean(values)), 4)
            std_metrics[metric] = round(float(np.std(values)), 4)

        model_results[model_name] = {
            "folds": fold_results,
            "mean_metrics": mean_metrics,
            "std_metrics": std_metrics,
            "selection_key": (
                mean_metrics["macro_f1"],
                mean_metrics["high_recall"],
                mean_metrics["accuracy"],
            ),
        }
        all_folds.extend(fold_results)

    selected_model_name = select_best_model(model_results)
    selected = candidate_models[selected_model_name]
    selected_pipeline = build_pipeline(selected, scale=(selected_model_name == "LogisticRegression"))
    selected_pipeline.fit(X, y)

    bundle = {
        "model": selected_pipeline,
        "model_name": selected_model_name,
        "model_version": "student-risk-v4-runtime-safe-candidate",
        "dataset_path": str(DATASET_PATH),
        "feature_columns": FEATURE_COLUMNS,
        "target_column": TARGET,
        "grouping_column": GROUP_COLUMN,
        "grouping_strategy": "StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=20260908)",
        "random_state": RANDOM_STATE,
        "cv_strategy": "StratifiedGroupKFold",
        "n_splits": 5,
        "student_count": int(groups.nunique()),
        "row_count": int(len(df)),
        "class_distribution": {label: int((y == label).sum()) for label in LABELS},
        "validation_leakage_check": leakage_ok,
    }

    CANDIDATE_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, CANDIDATE_MODEL_PATH)

    metrics_payload = {
        "model_version": bundle["model_version"],
        "dataset_path": str(DATASET_PATH),
        "feature_columns": FEATURE_COLUMNS,
        "target_column": TARGET,
        "grouping_column": GROUP_COLUMN,
        "random_state": RANDOM_STATE,
        "cv_strategy": "StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=20260908)",
        "n_splits": 5,
        "dataset_rows": int(len(df)),
        "unique_students": int(groups.nunique()),
        "feature_count": len(FEATURE_COLUMNS),
        "class_distribution": {label: int((y == label).sum()) for label in LABELS},
        "leakage_check": leakage_ok,
        "model_candidates": model_results,
        "selected_model": selected_model_name,
        "selected_model_metrics": model_results[selected_model_name]["mean_metrics"],
        "selected_model_stds": model_results[selected_model_name]["std_metrics"],
        "production_model_untouched": True,
        "saved_model": str(CANDIDATE_MODEL_PATH),
        "production_model_path": str(MODEL_PATH),
    }
    CANDIDATE_METRICS_PATH.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    print(json.dumps({
        "DATASET_ROWS": int(len(df)),
        "UNIQUE_STUDENTS": int(groups.nunique()),
        "FEATURE_COUNT": len(FEATURE_COLUMNS),
        "GROUPING_COLUMN": GROUP_COLUMN,
        "CV_STRATEGY": "StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=20260908)",
        "LEAKAGE_CHECK": leakage_ok,
        "SELECTED_MODEL": selected_model_name,
        "MACRO_F1_MEAN": model_results[selected_model_name]["mean_metrics"]["macro_f1"],
        "MACRO_F1_STD": model_results[selected_model_name]["std_metrics"]["macro_f1"],
        "HIGH_RECALL_MEAN": model_results[selected_model_name]["mean_metrics"]["high_recall"],
        "HIGH_F1_MEAN": model_results[selected_model_name]["mean_metrics"]["high_f1"],
        "BALANCED_ACCURACY_MEAN": model_results[selected_model_name]["mean_metrics"]["balanced_accuracy"],
        "PRODUCTION_MODEL_CHANGED": False,
        "CANDIDATE_MODEL_PATH": str(CANDIDATE_MODEL_PATH),
        "CANDIDATE_METRICS_PATH": str(CANDIDATE_METRICS_PATH),
    }, indent=2))
    return metrics_payload


if __name__ == "__main__":
    train_model()