from __future__ import annotations

from pathlib import Path

import pandas as pd

from quant_fullstack.config import OUTPUT_DIR


def simple_stats(returns: pd.Series) -> dict[str, float]:
    r = returns.dropna()
    if r.empty:
        return {"total_return": 0.0, "sharpe": 0.0, "max_drawdown": 0.0, "volatility": 0.0}
    total = float((1 + r).prod() - 1)
    vol = float(r.std() * (252 ** 0.5)) if len(r) > 1 else 0.0
    sharpe = float((r.mean() * 252) / (r.std() * (252 ** 0.5))) if r.std() and r.std() > 0 else 0.0
    equity = (1 + r).cumprod()
    drawdown = equity / equity.cummax() - 1
    return {
        "total_return": total,
        "sharpe": sharpe,
        "max_drawdown": float(drawdown.min()) if len(drawdown) else 0.0,
        "volatility": vol,
    }


def save_tearsheet(returns: pd.Series, ticker: str, path: Path | None = None) -> Path:
    ticker = ticker.upper()
    out = path or (OUTPUT_DIR / f"{ticker}_tearsheet.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        import quantstats as qs

        qs.reports.html(returns.dropna(), output=str(out), title=f"{ticker} Tearsheet")
    except Exception:
        stats = simple_stats(returns)
        html = (
            f"<html><body><h1>{ticker} Tearsheet</h1><ul>"
            f"<li>total_return: {stats['total_return']:.4f}</li>"
            f"<li>sharpe: {stats['sharpe']:.4f}</li>"
            f"<li>max_drawdown: {stats['max_drawdown']:.4f}</li>"
            f"<li>volatility: {stats['volatility']:.4f}</li>"
            f"</ul></body></html>"
        )
        out.write_text(html, encoding="utf-8")
    return out
