from __future__ import annotations

from typing import Any

import pandas as pd


def signals_to_entries_exits(signals: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Convert position signals {-1,0,1} to long-only entries/exits for vectorbt."""
    pos = signals.fillna(0).astype(int).clip(lower=0)
    prev = pos.shift(1).fillna(0).astype(int)
    entries = (pos == 1) & (prev == 0)
    exits = (pos == 0) & (prev == 1)
    return entries, exits


def run_vectorbt(close: pd.Series, entries: pd.Series, exits: pd.Series) -> dict[str, Any]:
    try:
        import vectorbt as vbt

        pf = vbt.Portfolio.from_signals(close, entries, exits, freq="1D")
        stats = pf.stats()
        return {
            "total_return": float(stats.get("Total Return [%]", 0.0)) / 100.0
            if "Total Return [%]" in stats.index
            else float(pf.total_return()),
            "sharpe": float(stats.get("Sharpe Ratio", 0.0)) if "Sharpe Ratio" in stats.index else float("nan"),
            "max_drawdown": float(stats.get("Max Drawdown [%]", 0.0)) / 100.0
            if "Max Drawdown [%]" in stats.index
            else float(pf.max_drawdown()),
            "engine": "vectorbt",
        }
    except Exception:
        return _fallback_backtest(close, entries, exits)


def _fallback_backtest(close: pd.Series, entries: pd.Series, exits: pd.Series) -> dict[str, Any]:
    position = 0
    rets = []
    for i in range(1, len(close)):
        if entries.iloc[i - 1]:
            position = 1
        if exits.iloc[i - 1]:
            position = 0
        daily = float(close.iloc[i] / close.iloc[i - 1] - 1) * position
        rets.append(daily)
    series = pd.Series(rets, index=close.index[1:])
    from quant_fullstack.report.performance import simple_stats

    stats = simple_stats(series)
    stats["engine"] = "fallback"
    return stats
