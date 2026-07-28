"""Write demo OHLCV parquet so the app works offline / under Yahoo rate limits."""
from __future__ import annotations

import numpy as np
import pandas as pd

from quant_fullstack.config import DATA_DIR


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)
    specs = [("AAPL", 180, 0.0004), ("MSFT", 380, 0.00035), ("GOOGL", 140, 0.0003), ("SPY", 450, 0.0003)]
    for ticker, start, drift in specs:
        idx = pd.date_range("2024-01-02", periods=260, freq="B")
        rets = rng.normal(drift, 0.012, len(idx))
        close = start * np.cumprod(1 + rets)
        high = close * (1 + rng.uniform(0.001, 0.01, len(idx)))
        low = close * (1 - rng.uniform(0.001, 0.01, len(idx)))
        open_ = close * (1 + rng.normal(0, 0.002, len(idx)))
        vol = rng.integers(5_000_000, 50_000_000, len(idx))
        df = pd.DataFrame(
            {"Open": open_, "High": high, "Low": low, "Close": close, "Volume": vol},
            index=idx,
        )
        for period in ["1mo", "3mo", "6mo", "1y", "2y"]:
            path = DATA_DIR / f"{ticker}_{period}_1d.parquet"
            df.to_parquet(path)
            print("wrote", path.name)


if __name__ == "__main__":
    main()
