from __future__ import annotations

from pathlib import Path

import mplfinance as mpf
import pandas as pd

from quant_fullstack.config import OUTPUT_DIR


def save_candlestick(
    df: pd.DataFrame,
    ticker: str,
    path: Path | None = None,
    mav: tuple[int, ...] = (20, 50),
) -> Path:
    ticker = ticker.upper()
    out = path or (OUTPUT_DIR / f"{ticker}_chart.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    plot_df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
    mpf.plot(
        plot_df,
        type="candle",
        style="yahoo",
        mav=mav,
        volume=True,
        title=f"{ticker}",
        savefig=dict(fname=str(out), dpi=120, bbox_inches="tight"),
    )
    return out
