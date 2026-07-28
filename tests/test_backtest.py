import numpy as np
import pandas as pd

from quant_fullstack.backtest.engine import run_vectorbt, signals_to_entries_exits
from quant_fullstack.strategies.momentum import momentum_signals


def test_backtest_runs():
    idx = pd.date_range("2024-01-01", periods=80, freq="B")
    close = pd.Series(np.linspace(100, 130, len(idx)), index=idx)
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
    signals = momentum_signals(df, lookback=10)
    entries, exits = signals_to_entries_exits(signals)
    stats = run_vectorbt(df["Close"], entries, exits)
    assert "total_return" in stats
    assert "engine" in stats
