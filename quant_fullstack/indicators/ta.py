from __future__ import annotations

import pandas as pd


def add_core_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add SMA20, SMA50, RSI14, MACD columns to OHLCV frame."""
    if "Close" not in df.columns:
        raise ValueError("Close column required")
    out = df.copy()
    close = out["Close"]
    out["SMA20"] = close.rolling(20, min_periods=20).mean()
    out["SMA50"] = close.rolling(50, min_periods=50).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14, min_periods=14).mean()
    loss = (-delta.clip(upper=0)).rolling(14, min_periods=14).mean()
    rs = gain / loss.replace(0, pd.NA)
    out["RSI14"] = 100 - (100 / (1 + rs))
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    out["MACD"] = ema12 - ema26
    out["MACD_SIGNAL"] = out["MACD"].ewm(span=9, adjust=False).mean()
    out["MACD_HIST"] = out["MACD"] - out["MACD_SIGNAL"]
    return out
