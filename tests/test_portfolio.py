import numpy as np
import pandas as pd

from quant_fullstack.portfolio.optimize import optimize_max_sharpe


def test_optimize_max_sharpe():
    idx = pd.date_range("2023-01-01", periods=252, freq="B")
    rng = np.random.default_rng(42)
    a = 100 * np.cumprod(1 + rng.normal(0.0005, 0.01, len(idx)))
    b = 100 * np.cumprod(1 + rng.normal(0.0003, 0.012, len(idx)))
    c = 100 * np.cumprod(1 + rng.normal(0.0004, 0.009, len(idx)))
    prices = pd.DataFrame({"A": a, "B": b, "C": c}, index=idx)
    w = optimize_max_sharpe(prices)
    assert abs(float(w.sum()) - 1.0) < 1e-6
    assert set(w.index) == {"A", "B", "C"}
