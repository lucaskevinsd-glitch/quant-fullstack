import pandas as pd
import pytest

from quant_fullstack.data.market import _normalize, fetch_ohlcv


def test_normalize_columns():
    idx = pd.date_range("2024-01-01", periods=10, freq="B")
    raw = pd.DataFrame(
        {
            "open": range(10, 20),
            "high": range(11, 21),
            "low": range(9, 19),
            "close": range(10, 20),
            "volume": [1000] * 10,
        },
        index=idx,
    )
    df = _normalize(raw)
    for col in ["Open", "High", "Low", "Close", "Volume"]:
        assert col in df.columns
    assert len(df) == 10


def test_fetch_ohlcv_columns():
    try:
        df = fetch_ohlcv("AAPL", period="1mo", use_cache=True)
    except Exception as exc:
        pytest.skip(f"network/data unavailable: {exc}")
    if df is None or df.empty:
        pytest.skip("empty OHLCV (rate limit or no data)")
    for col in ["Open", "High", "Low", "Close", "Volume"]:
        assert col in df.columns
    assert len(df) > 5
