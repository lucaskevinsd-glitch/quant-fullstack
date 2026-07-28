import numpy as np
import pandas as pd

from quant_fullstack.ml.signal import ml_direction_score


def test_ml_direction_score():
    idx = pd.date_range("2022-01-01", periods=300, freq="B")
    rng = np.random.default_rng(0)
    close = 100 * np.cumprod(1 + rng.normal(0.0004, 0.01, len(idx)))
    df = pd.DataFrame(
        {
            "Open": close,
            "High": close * 1.01,
            "Low": close * 0.99,
            "Close": close,
            "Volume": 1_000_000,
        },
        index=idx,
    )
    out = ml_direction_score(df, horizon=5)
    assert "up_probability" in out
    assert out["signal"] in {"long", "short", "neutral"}
