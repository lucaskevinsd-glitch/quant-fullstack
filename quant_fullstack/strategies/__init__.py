from .mean_reversion import mean_reversion_signals
from .momentum import momentum_signals

STRATEGIES = {
    "momentum": momentum_signals,
    "mean_reversion": mean_reversion_signals,
}

__all__ = ["STRATEGIES", "momentum_signals", "mean_reversion_signals"]
