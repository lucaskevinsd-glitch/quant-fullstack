import numpy as np
import pandas as pd

from quant_fullstack.indicators.ta import add_core_indicators


def test_add_core_indicators():
    idx = pd.date_range("2024-01-01", periods=80, freq="B")
    close = pd.Series(np.linspace(100, 120, len(idx)) + np.sin(np.arange(len(idx))) , index=idx)
    df = pd.DataFrame(
        {
            "Open": close,
            "High": close * 1.01,
            "Low": close * 0.99,
            "Close": close,
            "Volume": 1_000_000,
        },
        index=idx,
    )
    out = add_core_indicators(df)
    for col in ["SMA20", "SMA50", "RSI14", "MACD", "MACD_SIGNAL", "MACD_HIST"]:
        assert col in out.columns
    assert out["SMA20"].iloc[-1] == out["SMA20"].iloc[-1]  # not NaN at end
    assert 0 <= float(out["RSI14"].dropna().iloc[-1]) <= 100
