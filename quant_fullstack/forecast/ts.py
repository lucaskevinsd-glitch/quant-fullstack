from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def forecast_close(close: pd.Series, horizon: int = 5) -> dict[str, Any]:
    """Simple next-N-day close forecast.

    Prefers statsmodels ARIMA(1,1,1); falls back to linear trend.
    """
    s = close.dropna().astype(float)
    if len(s) < 30:
        raise ValueError("need at least 30 observations")
    horizon = max(1, min(int(horizon), 30))
    model_name = "trend"
    preds: list[float]
    try:
        from statsmodels.tsa.arima.model import ARIMA

        fit = ARIMA(s.values, order=(1, 1, 1)).fit()
        fc = fit.forecast(steps=horizon)
        preds = [float(x) for x in fc]
        model_name = "arima(1,1,1)"
    except Exception:
        x = np.arange(len(s), dtype=float)
        coef = np.polyfit(x, s.values, 1)
        future_x = np.arange(len(s), len(s) + horizon, dtype=float)
        preds = [float(np.polyval(coef, xi)) for xi in future_x]
        model_name = "linear_trend"

    last = float(s.iloc[-1])
    last_date = pd.Timestamp(s.index[-1])
    dates = pd.bdate_range(last_date + pd.Timedelta(days=1), periods=horizon)
    points = [
        {"date": d.strftime("%Y-%m-%d"), "close": round(p, 4), "change_pct": round((p / last - 1) * 100, 4)}
        for d, p in zip(dates, preds)
    ]
    return {
        "model": model_name,
        "last_close": last,
        "horizon": horizon,
        "points": points,
    }
