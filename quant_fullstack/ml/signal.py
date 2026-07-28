from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score


def _features(df: pd.DataFrame) -> pd.DataFrame:
    close = df["Close"].astype(float)
    feat = pd.DataFrame(index=df.index)
    feat["ret1"] = close.pct_change(1)
    feat["ret5"] = close.pct_change(5)
    feat["ret10"] = close.pct_change(10)
    feat["vol10"] = close.pct_change().rolling(10).std()
    feat["sma_ratio"] = close / close.rolling(20).mean() - 1
    feat["rsi_proxy"] = feat["ret1"].rolling(14).mean() / feat["ret1"].rolling(14).std()
    return feat


def ml_direction_score(df: pd.DataFrame, horizon: int = 5) -> dict[str, Any]:
    """Train a simple RF on lagged returns; score next-day up probability."""
    if "Close" not in df.columns:
        raise ValueError("Close required")
    feat = _features(df)
    future = (df["Close"].shift(-horizon) / df["Close"] - 1) > 0
    data = feat.join(future.rename("y")).dropna()
    if len(data) < 80:
        raise ValueError("need more history for ML score")
    X = data.drop(columns=["y"])
    y = data["y"].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, shuffle=False)
    model = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=5)
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    acc = float(accuracy_score(y_test, pred))
    latest = feat.dropna().iloc[[-1]]
    proba = model.predict_proba(latest)[0]
    classes = list(model.classes_)
    up_idx = classes.index(1) if 1 in classes else -1
    up_prob = float(proba[up_idx]) if up_idx >= 0 else float(proba[-1])
    return {
        "model": "RandomForestClassifier",
        "horizon_days": horizon,
        "test_accuracy": round(acc, 4),
        "up_probability": round(up_prob, 4),
        "signal": "long" if up_prob >= 0.55 else ("short" if up_prob <= 0.45 else "neutral"),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
    }
