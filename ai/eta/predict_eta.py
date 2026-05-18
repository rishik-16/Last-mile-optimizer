"""
LightGBM ETA predictor.

Features:
  - Distance (haversine km)
  - Time of day (cyclic sin/cos encoding)
  - Day of week
  - Weather code (0=clear, 1=rain, 2=heavy rain)
  - Agent historical speed in zone
  - Number of stops before this delivery

Target: actual delivery time in minutes (regression).
"""
from __future__ import annotations
import math
import os
import joblib
import numpy as np
from datetime import datetime
from typing import Optional

MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "eta_model.pkl")


def _haversine(lat1, lng1, lat2, lng2) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(dlng/2)**2
    return R * 2 * math.asin(math.sqrt(a))


def _cyclic_encode(val: float, period: float):
    """Encode cyclic features (hour, day) as (sin, cos) pair."""
    angle = 2 * math.pi * val / period
    return math.sin(angle), math.cos(angle)


def build_features(
    agent_lat: float,
    agent_lng: float,
    dest_lat: float,
    dest_lng: float,
    weather_code: int = 0,
    n_stops_before: int = 0,
    agent_zone_speed_kmh: float = 20.0,
    timestamp: Optional[datetime] = None,
) -> np.ndarray:
    ts = timestamp or datetime.now()
    dist_km = _haversine(agent_lat, agent_lng, dest_lat, dest_lng)

    hour_sin, hour_cos = _cyclic_encode(ts.hour + ts.minute / 60, 24)
    dow_sin, dow_cos = _cyclic_encode(ts.weekday(), 7)

    # Weather slowdown factor
    weather_factor = {0: 1.0, 1: 1.35, 2: 1.8}.get(weather_code, 1.0)

    return np.array([[
        dist_km,
        hour_sin, hour_cos,
        dow_sin, dow_cos,
        weather_code,
        weather_factor,
        n_stops_before,
        agent_zone_speed_kmh,
        ts.hour,
        int(ts.weekday() >= 5),  # is_weekend
    ]])


class ETAPredictor:
    """Thin wrapper around a trained LightGBM model."""

    def __init__(self):
        self._model = None
        self._load()

    def _load(self):
        if os.path.exists(MODEL_PATH):
            self._model = joblib.load(MODEL_PATH)

    def predict(self, features: np.ndarray) -> float:
        """Returns predicted ETA in minutes."""
        if self._model is None:
            # Fallback: physics-based estimate (speed = 20 km/h in city)
            dist_km = float(features[0, 0])
            return (dist_km / 20.0) * 60 + 5  # +5min handling
        return float(self._model.predict(features)[0])

    def predict_for_trip(
        self,
        agent_lat: float, agent_lng: float,
        dest_lat: float, dest_lng: float,
        **kwargs,
    ) -> float:
        feats = build_features(agent_lat, agent_lng, dest_lat, dest_lng, **kwargs)
        return max(1.0, self.predict(feats))


def train_model(training_csv: str, output_path: str = MODEL_PATH):
    """
    Train the ETA model on synthetic or real data.
    Run: python -m ai.eta.predict_eta --train data/processed/training_data.csv
    """
    import lightgbm as lgb
    import pandas as pd
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import mean_absolute_error

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    df = pd.read_csv(training_csv)
    feature_cols = [
        "dist_km", "hour_sin", "hour_cos", "dow_sin", "dow_cos",
        "weather_code", "weather_factor", "n_stops_before",
        "agent_zone_speed_kmh", "hour", "is_weekend",
    ]
    X = df[feature_cols].values
    y = df["actual_eta_minutes"].values

    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)

    model = lgb.LGBMRegressor(
        n_estimators=500,
        learning_rate=0.05,
        num_leaves=63,
        min_child_samples=20,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        n_jobs=-1,
        verbose=-1,
    )
    model.fit(
        X_train, y_train,
        eval_set=[(X_val, y_val)],
        callbacks=[lgb.early_stopping(50, verbose=False)],
    )

    preds = model.predict(X_val)
    mae = mean_absolute_error(y_val, preds)
    print(f"Validation MAE: {mae:.2f} minutes")

    joblib.dump(model, output_path)
    print(f"Model saved to {output_path}")
    return model


# Singleton
_predictor: Optional[ETAPredictor] = None

def get_eta_predictor() -> ETAPredictor:
    global _predictor
    if _predictor is None:
        _predictor = ETAPredictor()
    return _predictor
