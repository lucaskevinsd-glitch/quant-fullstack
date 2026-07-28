from __future__ import annotations

import pandas as pd


def optimize_max_sharpe(price_df: pd.DataFrame) -> pd.Series:
    """Max-Sharpe weights from multi-ticker Close price frame."""
    if price_df.shape[1] < 2:
        raise ValueError("need at least 2 tickers")
    returns = price_df.pct_change().dropna()
    try:
        from pypfopt import EfficientFrontier, expected_returns, risk_models

        mu = expected_returns.mean_historical_return(price_df)
        cov = risk_models.sample_cov(price_df)
        ef = EfficientFrontier(mu, cov)
        weights = ef.max_sharpe()
        cleaned = ef.clean_weights()
        return pd.Series(cleaned, dtype=float)
    except Exception:
        vol = returns.std().replace(0, pd.NA)
        inv = 1 / vol
        inv = inv.fillna(0)
        if inv.sum() == 0:
            n = price_df.shape[1]
            return pd.Series({c: 1.0 / n for c in price_df.columns})
        w = inv / inv.sum()
        return w.astype(float)
