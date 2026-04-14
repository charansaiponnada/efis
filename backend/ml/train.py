"""
XGBoost fraud detection model trainer.
Trains on synthetic data, saves model + feature pipeline.
Run once: python ml/train.py
"""

import os
import sys
import numpy as np
import pandas as pd
import joblib
import shap
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.pipeline import Pipeline

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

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

MODEL_PATH = os.path.join(os.path.dirname(__file__), "fraud_model.joblib")
SCALER_PATH = os.path.join(os.path.dirname(__file__), "scaler.joblib")
DATA_PATH = os.path.join(os.path.dirname(__file__), "../../data/synthetic_transactions.csv")


def train():
    # Generate data if not present
    if not os.path.exists(DATA_PATH):
        print("Dataset not found — generating...")
        from ml.data_gen import generate_dataset
        os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
        df = generate_dataset()
        df.to_csv(DATA_PATH, index=False)
    else:
        df = pd.read_csv(DATA_PATH)

    print(f"Loaded {len(df)} transactions | Fraud rate: {df['is_fraud'].mean():.2%}")

    X = df[FEATURE_COLS].values
    y = df["is_fraud"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    model = XGBClassifier(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=(y == 0).sum() / (y == 1).sum(),
        use_label_encoder=False,
        eval_metric="logloss",
        random_state=42,
    )

    model.fit(
        X_train_s, y_train,
        eval_set=[(X_test_s, y_test)],
        verbose=False,
    )

    y_pred = model.predict(X_test_s)
    y_prob = model.predict_proba(X_test_s)[:, 1]

    print("\n=== Model Performance ===")
    print(classification_report(y_test, y_pred, target_names=["Legit", "Fraud"]))
    print(f"ROC-AUC: {roc_auc_score(y_test, y_prob):.4f}")

    # Save
    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    print(f"\nModel saved → {MODEL_PATH}")
    print(f"Scaler saved → {SCALER_PATH}")

    return model, scaler


if __name__ == "__main__":
    train()
