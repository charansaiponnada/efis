"""
Inference module: loads trained XGBoost model, runs predictions, computes SHAP values.
"""

import os
import numpy as np
import joblib
import shap
from typing import Optional

FEATURE_COLS = [
    "amount_deviation",
    "tx_frequency_24h",
    "geo_mismatch",
    "device_mismatch",
    "hour_anomaly",
    "merchant_risk_score",
    "new_payee",
    "velocity_spike",
]

FEATURE_LABELS = {
    "amount_deviation": "Amount anomaly",
    "tx_frequency_24h": "Transaction frequency (24h)",
    "geo_mismatch": "Location mismatch",
    "device_mismatch": "Unknown device",
    "hour_anomaly": "Unusual transaction time",
    "merchant_risk_score": "Merchant risk level",
    "new_payee": "New merchant category",
    "velocity_spike": "Spending velocity spike",
}

MODEL_DIR = os.path.dirname(__file__)
MODEL_PATH = os.path.join(MODEL_DIR, "fraud_model.joblib")
SCALER_PATH = os.path.join(MODEL_DIR, "scaler.joblib")

_model = None
_scaler = None
_explainer = None


def _load():
    global _model, _scaler, _explainer
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            from ml.train import train
            train()
        _model = joblib.load(MODEL_PATH)
        _scaler = joblib.load(SCALER_PATH)
        _explainer = shap.TreeExplainer(_model)


def predict(features: dict) -> dict:
    """
    features: dict with keys matching FEATURE_COLS
    Returns: risk_score, flagged, confidence, top_features, stabilizing_features
    """
    _load()

    X = np.array([[features.get(f, 0.0) for f in FEATURE_COLS]])
    X_scaled = _scaler.transform(X)

    proba = _model.predict_proba(X_scaled)[0]
    risk_score = float(proba[1])
    confidence = float(max(proba))
    flagged = risk_score >= float(os.getenv("FRAUD_THRESHOLD", 0.70))

    # SHAP values
    shap_values = _explainer.shap_values(X_scaled)
    if isinstance(shap_values, list):
        sv = shap_values[1][0]
    else:
        sv = shap_values[0]

    feature_contributions = [
        {
            "name": f,
            "label": FEATURE_LABELS[f],
            "shap_value": round(float(sv[i]), 4),
            "raw_value": round(float(X[0][i]), 4),
            "direction": "fraud" if sv[i] > 0 else "legitimate",
        }
        for i, f in enumerate(FEATURE_COLS)
    ]

    sorted_contributions = sorted(feature_contributions, key=lambda x: abs(x["shap_value"]), reverse=True)

    top_features = [f for f in sorted_contributions if f["direction"] == "fraud"][:3]
    stabilizing_features = [f for f in sorted_contributions if f["direction"] == "legitimate"][:3]

    return {
        "risk_score": round(risk_score, 4),
        "confidence": round(confidence, 4),
        "flagged": flagged,
        "top_features": top_features,
        "stabilizing_features": stabilizing_features,
        "all_features": sorted_contributions,
    }


def predict_from_transaction(tx: dict) -> dict:
    """Compute derived features from raw transaction fields and run prediction."""
    features = {
        "amount_deviation": tx.get("amount_deviation", 0.0),
        "tx_frequency_24h": tx.get("tx_frequency_24h", 1),
        "geo_mismatch": float(tx.get("geo_mismatch", 0)),
        "device_mismatch": float(tx.get("device_mismatch", 0)),
        "hour_anomaly": float(tx.get("hour_anomaly", 0)),
        "merchant_risk_score": tx.get("merchant_risk_score", 0.1),
        "new_payee": float(tx.get("new_payee", 0)),
        "velocity_spike": float(tx.get("velocity_spike", 0)),
    }
    return predict(features)
