from __future__ import annotations

from typing import Protocol

import pandas as pd


class Strategy(Protocol):
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """Return Series of -1, 0, 1 aligned to df index."""
