"""Fraud detection using Random Forest + Isolation Forest ensemble."""
import os
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest

MODEL_DIR = Path(__file__).parent / "artifacts"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
RF_PATH = MODEL_DIR / "fraud_rf.joblib"
IF_PATH = MODEL_DIR / "fraud_if.joblib"


def _generate_training_data(n: int = 2000):
    rng = np.random.default_rng(42)
    # features: amount_norm, hour, is_foreign, device_mismatch, velocity_24h
    X = rng.random((n, 5))
    y = ((X[:, 0] > 0.85) & (X[:, 2] > 0.5)) | ((X[:, 4] > 0.9) & (X[:, 3] > 0.6))
    y = y.astype(int)
    return X, y


def train_models():
    X, y = _generate_training_data()
    rf = RandomForestClassifier(n_estimators=100, random_state=42)
    rf.fit(X, y)
    iso = IsolationForest(contamination=0.05, random_state=42)
    iso.fit(X)
    joblib.dump(rf, RF_PATH)
    joblib.dump(iso, IF_PATH)
    return rf, iso


def load_models():
    if not RF_PATH.exists() or not IF_PATH.exists():
        return train_models()
    return joblib.load(RF_PATH), joblib.load(IF_PATH)


_rf, _iso = None, None


def get_models():
    global _rf, _iso
    if _rf is None:
        _rf, _iso = load_models()
    return _rf, _iso


def extract_features(
    amount: float,
    hour: int,
    is_foreign: bool,
    device_mismatch: bool,
    velocity_24h: int,
    max_amount: float = 100000.0,
) -> np.ndarray:
    return np.array(
        [[
            min(amount / max_amount, 1.0),
            hour / 24.0,
            1.0 if is_foreign else 0.0,
            1.0 if device_mismatch else 0.0,
            min(velocity_24h / 20.0, 1.0),
        ]]
    )


def score_transaction(
    amount: float,
    hour: int = 12,
    is_foreign: bool = False,
    device_mismatch: bool = False,
    velocity_24h: int = 1,
) -> dict:
    rf, iso = get_models()
    features = extract_features(amount, hour, is_foreign, device_mismatch, velocity_24h)
    rf_prob = float(rf.predict_proba(features)[0][1])
    iso_score = float(iso.decision_function(features)[0])
    iso_norm = max(0.0, min(1.0, 0.5 - iso_score))
    combined = 0.7 * rf_prob + 0.3 * iso_norm
    action = "allow"
    if combined >= 0.85:
        action = "block"
    elif combined >= 0.55:
        action = "verify"
    elif combined >= 0.35:
        action = "alert"
    return {
        "fraud_score": round(combined, 4),
        "rf_score": round(rf_prob, 4),
        "isolation_score": round(iso_norm, 4),
        "action": action,
        "model": "RandomForest+IsolationForest",
    }
