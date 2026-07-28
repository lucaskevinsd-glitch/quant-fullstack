from __future__ import annotations

import pandas as pd


def mean_reversion_signals(df: pd.DataFrame, lookback: int = 5, z: float = 1.0) -> pd.Series:
    """Long when z-score of Close vs rolling mean is below -z; short above +z."""
    if "Close" not in df.columns:
        raise ValueError("Close required")
    close = df["Close"]
    mean = close.rolling(lookback, min_periods=lookback).mean()
    std = close.rolling(lookback, min_periods=lookback).std()
    zscore = (close - mean) / std.replace(0, pd.NA)
    signals = pd.Series(0, index=df.index, dtype=int)
    signals = signals.mask(zscore < -z, 1)
    signals = signals.mask(zscore > z, -1)
    signals = signals.fillna(0).astype(int)
    return signals
