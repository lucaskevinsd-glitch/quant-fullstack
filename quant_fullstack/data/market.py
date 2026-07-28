from __future__ import annotations

from pathlib import Path

import pandas as pd
import yfinance as yf

from quant_fullstack.config import CACHE_ENABLED, DATA_DIR, DEFAULT_INTERVAL, DEFAULT_PERIOD


def _cache_path(ticker: str, period: str, interval: str) -> Path:
    safe = ticker.upper().replace("/", "-")
    return DATA_DIR / f"{safe}_{period}_{interval}.parquet"


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError("empty OHLCV dataframe")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]
    rename = {c: str(c).title() for c in df.columns}
    df = df.rename(columns=rename)
    needed = ["Open", "High", "Low", "Close", "Volume"]
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    out = df[needed].copy()
    out.index = pd.to_datetime(out.index).tz_localize(None)
    out = out.sort_index().dropna(how="any")
    return out


def fetch_ohlcv(
    ticker: str,
    period: str = DEFAULT_PERIOD,
    interval: str = DEFAULT_INTERVAL,
    use_cache: bool = CACHE_ENABLED,
) -> pd.DataFrame:
    ticker = ticker.upper().strip()
    path = _cache_path(ticker, period, interval)
    if use_cache and path.exists():
        cached = pd.read_parquet(path)
        return _normalize(cached)

    try:
        raw = yf.download(
            ticker,
            period=period,
            interval=interval,
            auto_adjust=True,
            progress=False,
            threads=False,
        )
        if raw is None or raw.empty:
            t = yf.Ticker(ticker)
            raw = t.history(period=period, interval=interval, auto_adjust=True)
    except Exception as exc:
        if use_cache and path.exists():
            return _normalize(pd.read_parquet(path))
        raise ValueError(f"download failed for {ticker}: {exc}") from exc
    if raw is None or raw.empty:
        if use_cache and path.exists():
            return _normalize(pd.read_parquet(path))
        raise ValueError(f"empty OHLCV for {ticker} (rate limit or no data)")
    df = _normalize(raw)
    if use_cache:
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(path)
    return df


def fetch_multi_close(
    tickers: list[str],
    period: str = DEFAULT_PERIOD,
    interval: str = DEFAULT_INTERVAL,
    use_cache: bool = CACHE_ENABLED,
) -> pd.DataFrame:
    frames = {}
    for t in tickers:
        df = fetch_ohlcv(t, period=period, interval=interval, use_cache=use_cache)
        frames[t.upper()] = df["Close"]
    prices = pd.DataFrame(frames).dropna(how="any")
    if prices.empty:
        raise ValueError("no overlapping price history for tickers")
    return prices
