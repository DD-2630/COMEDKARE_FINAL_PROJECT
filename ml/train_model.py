"""Explainable Risk Prediction Model Training for SAHAYAK-AI.

Trains a 3-tier risk classifier (Low, Moderate, High) using XGBoost
(with RandomForest fallback for resilience) and builds a SHAP TreeExplainer.
Saves model, explainer, and performance metrics to ml/artifacts/.
"""

import json
import os
import sys
from typing import Any, Dict, List, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

# Add repo root to Python path
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

FEATURE_COLS = [
    "weekly_duty_hours",
    "days_since_last_leave",
    "leave_requests_denied",
    "hard_posting_months",
    "night_shift_ratio",
    "transfers_3yr",
    "family_separation_months",
    "sleep_hours_avg",
    "pss10_score",
]

TIER_MAP = {"Low": 0, "Moderate": 1, "High": 2}
REV_TIER_MAP = {0: "Low", 1: "Moderate", 2: "High"}

FEATURE_NAMES_MAP = {
    "weekly_duty_hours": "Weekly Duty Hours",
    "days_since_last_leave": "Days Since Last Leave",
    "leave_requests_denied": "Denied Leave Requests",
    "hard_posting_months": "Hard Posting Tenure (Mos)",
    "night_shift_ratio": "Night Shift Ratio",
    "transfers_3yr": "Transfers in 3 Years",
    "family_separation_months": "Family Separation (Mos)",
    "sleep_hours_avg": "Average Sleep Hours",
    "pss10_score": "PSS-10 Stress Score",
}

ARTIFACTS_DIR = os.path.join(REPO_ROOT, "ml", "artifacts")
DATA_PATH = os.path.join(REPO_ROOT, "data", "synthetic_hrms.csv")


def load_and_preprocess_data(data_path: str = DATA_PATH) -> Tuple[pd.DataFrame, pd.Series, float]:
    """Load synthetic HRMS dataset and prepare feature matrix X and target y."""
    df = pd.read_csv(data_path)

    X = df[FEATURE_COLS].copy()
    # Impute missing PSS-10 scores with baseline median
    median_pss = float(X["pss10_score"].median(skipna=True))
    if pd.isna(median_pss):
        median_pss = 16.0
    X["pss10_score"] = X["pss10_score"].fillna(median_pss)

    y = df["risk_tier"].map(TIER_MAP)
    return X, y, median_pss


def train_model_and_explainer(X: pd.DataFrame, y: pd.Series):
    """Train XGBClassifier with RandomForest fallback and initialize SHAP TreeExplainer."""
    import shap

    model = None
    model_type = "XGBoost"

    # Try XGBoost first
    try:
        from xgboost import XGBClassifier
        model = XGBClassifier(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=42,
            eval_metric="mlogloss",
        )
        model.fit(X, y)
        print(" Successfully trained XGBClassifier.")
    except Exception as e:
        print(f" XGBoost training failed or unavailable ({e}). Falling back to RandomForestClassifier.")
        model = RandomForestClassifier(
            n_estimators=200,
            max_depth=6,
            random_state=42,
            class_weight="balanced",
        )
        model.fit(X, y)
        model_type = "RandomForest"

    # Initialize SHAP TreeExplainer
    try:
        explainer = shap.TreeExplainer(model)
    except Exception as e:
        print(f" TreeExplainer failed ({e}). Using KernelExplainer fallback.")
        explainer = shap.KernelExplainer(model.predict_proba, shap.sample(X, 20))

    return model, explainer, model_type


def calculate_risk_index(probs: np.ndarray) -> np.ndarray:
    """Calculate 0-100 continuous Stress Risk Index from class probabilities (P_low, P_moderate, P_high)."""
    # probs shape: (n_samples, 3)
    # 0.0 * P_low + 0.5 * P_moderate + 1.0 * P_high
    risk_indices = (0.0 * probs[:, 0] + 0.5 * probs[:, 1] + 1.0 * probs[:, 2]) * 100.0
    return np.round(risk_indices, 1)


def explain_record(model: Any, explainer: Any, row_df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Generate structured SHAP explanations for a single row for the High Risk class (index 2)."""
    import shap

    X_input = row_df[FEATURE_COLS].copy()
    # Handle NaNs in PSS-10
    if X_input["pss10_score"].isna().any():
        X_input["pss10_score"] = X_input["pss10_score"].fillna(16.0)

    raw_shap = None
    try:
        raw_shap = explainer(X_input)
    except Exception:
        try:
            raw_shap = explainer.shap_values(X_input)
        except Exception:
            raw_shap = None

    high_risk_shap = None

    if raw_shap is not None:
        if hasattr(raw_shap, "values"):
            vals = raw_shap.values
            if vals.ndim == 3:
                c_idx = 2 if vals.shape[2] > 2 else vals.shape[2] - 1
                high_risk_shap = vals[0, :, c_idx]
            elif vals.ndim == 2:
                high_risk_shap = vals[0, :]
        elif isinstance(raw_shap, list):
            c_idx = 2 if len(raw_shap) > 2 else len(raw_shap) - 1
            arr = raw_shap[c_idx]
            if arr.ndim == 2:
                high_risk_shap = arr[0]
            else:
                high_risk_shap = arr
        elif isinstance(raw_shap, np.ndarray):
            if raw_shap.ndim == 3:
                c_idx = 2 if raw_shap.shape[2] > 2 else raw_shap.shape[2] - 1
                high_risk_shap = raw_shap[0, :, c_idx]
            elif raw_shap.ndim == 2:
                high_risk_shap = raw_shap[0, :]

    if high_risk_shap is None or len(high_risk_shap) != len(FEATURE_COLS):
        high_risk_shap = np.zeros(len(FEATURE_COLS))

    drivers = []
    for col, shap_val in zip(FEATURE_COLS, high_risk_shap):
        raw_val = float(X_input[col].iloc[0]) if col in X_input.columns else None
        drivers.append({
            "feature": col,
            "feature_name": FEATURE_NAMES_MAP.get(col, col),
            "shap_value": float(shap_val),
            "raw_value": raw_val,
        })

    # Sort descending by absolute SHAP impact
    drivers.sort(key=lambda x: abs(x["shap_value"]), reverse=True)
    return drivers


def main():
    """Execute model training pipeline, save artifacts, and output metrics."""
    print("=" * 60)
    print("SAHAYAK-AI: Training Explainable Risk Prediction Engine")
    print("=" * 60)

    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}. Run data/generate_data.py first.")

    os.makedirs(ARTIFACTS_DIR, exist_ok=True)

    X, y, median_pss = load_and_preprocess_data(DATA_PATH)

    # Train-test split (80/20 stratified)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model, explainer, model_type = train_model_and_explainer(X_train, y_train)

    # Predictions & probabilities on test set
    y_pred = model.predict(X_test)
    probs = model.predict_proba(X_test)
    risk_indices = calculate_risk_index(probs)

    # Calculate metrics
    acc = float(accuracy_score(y_test, y_pred))
    macro_f1 = float(f1_score(y_test, y_pred, average="macro"))

    # High-Risk class metrics (class 2)
    hr_recall = float(recall_score(y_test, y_pred, labels=[2], average="macro", zero_division=0))
    hr_precision = float(precision_score(y_test, y_pred, labels=[2], average="macro", zero_division=0))

    cm = confusion_matrix(y_test, y_pred, labels=[0, 1, 2]).tolist()

    # Global feature importance
    if hasattr(model, "feature_importances_"):
        importances = model.feature_importances_.tolist()
    else:
        importances = [1.0 / len(FEATURE_COLS)] * len(FEATURE_COLS)

    feature_importance_dict = {
        FEATURE_NAMES_MAP.get(col, col): float(imp)
        for col, imp in zip(FEATURE_COLS, importances)
    }

    metrics = {
        "model_type": model_type,
        "accuracy": round(acc, 4),
        "macro_f1": round(macro_f1, 4),
        "high_risk_recall": round(hr_recall, 4),
        "high_risk_precision": round(hr_precision, 4),
        "confusion_matrix": cm,
        "global_feature_importance": feature_importance_dict,
        "median_pss10_imputed": median_pss,
    }

    # Save artifacts
    model_path = os.path.join(ARTIFACTS_DIR, "stress_model.joblib")
    explainer_path = os.path.join(ARTIFACTS_DIR, "explainer.joblib")
    metrics_path = os.path.join(ARTIFACTS_DIR, "metrics.json")

    joblib.dump(model, model_path)
    joblib.dump(explainer, explainer_path)
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(f"\n Artifacts saved to {ARTIFACTS_DIR}:")
    print(f"  - Model: {model_path}")
    print(f"  - Explainer: {explainer_path}")
    print(f"  - Metrics: {metrics_path}")

    print("\nModel Evaluation Metrics:")
    print(f"  - Accuracy:           {acc * 100:.2f}% (Target: >80%)")
    print(f"  - Macro F1:           {macro_f1:.4f}")
    print(f"  - High-Risk Recall:    {hr_recall * 100:.2f}% (Target: >80%)")
    print(f"  - High-Risk Precision: {hr_precision * 100:.2f}%")

    print("\nTraining complete.")


if __name__ == "__main__":
    main()
