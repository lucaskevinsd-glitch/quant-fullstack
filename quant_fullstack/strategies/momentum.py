from __future__ import annotations

import pandas as pd


def momentum_signals(df: pd.DataFrame, lookback: int = 20) -> pd.Series:
    """Long when Close > SMA(lookback), else flat."""
    if "Close" not in df.columns:
        raise ValueError("Close required")
    close = df["Close"]
    sma = close.rolling(lookback, min_periods=lookback).mean()
    signals = pd.Series(0, index=df.index, dtype=int)
    signals = signals.mask(close > sma, 1)
    signals = signals.fillna(0).astype(int)
    return signals
