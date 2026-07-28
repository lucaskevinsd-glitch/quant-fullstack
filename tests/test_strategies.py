import numpy as np
import pandas as pd

from quant_fullstack.strategies.mean_reversion import mean_reversion_signals
from quant_fullstack.strategies.momentum import momentum_signals


def _synthetic():
    idx = pd.date_range("2024-01-01", periods=60, freq="B")
    close = pd.Series(np.linspace(100, 110, 30).tolist() + np.linspace(110, 90, 30).tolist(), index=idx)
    return pd.DataFrame(
        {
            "Open": close,
            "High": close * 1.01,
            "Low": close * 0.99,
            "Close": close,
            "Volume": 1_000_000,
        },
        index=idx,
    )


def test_momentum_signals_values():
    df = _synthetic()
    sig = momentum_signals(df, lookback=5)
    assert set(sig.unique()).issubset({-1, 0, 1})
    assert sig.sum() != 0


def test_mean_reversion_signals_values():
    df = _synthetic()
    sig = mean_reversion_signals(df, lookback=5, z=0.5)
    assert set(sig.unique()).issubset({-1, 0, 1})
