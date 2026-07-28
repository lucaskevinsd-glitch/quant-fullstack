import numpy as np
import pandas as pd

from quant_fullstack.forecast.ts import forecast_close


def test_forecast_close():
    idx = pd.date_range("2023-01-01", periods=120, freq="B")
    close = pd.Series(np.linspace(100, 130, len(idx)) + np.sin(np.arange(len(idx)) / 5), index=idx)
    out = forecast_close(close, horizon=5)
    assert out["horizon"] == 5
    assert len(out["points"]) == 5
    assert "model" in out
