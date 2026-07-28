from __future__ import annotations

import os
from typing import Any


def get_profile(ticker: str) -> dict[str, Any]:
    """Best-effort company profile via fundamentalanalysis.

    Requires env FINANCIAL_MODELING_PREP_API_KEY (or FA key).
    Returns empty dict with error note when unavailable.
    """
    ticker = ticker.upper().strip()
    api_key = (
        os.getenv("FINANCIAL_MODELING_PREP_API_KEY")
        or os.getenv("FMP_API_KEY")
        or os.getenv("FA_API_KEY")
    )
    if not api_key:
        return {
            "ticker": ticker,
            "error": "missing API key; set FINANCIAL_MODELING_PREP_API_KEY",
        }
    try:
        import FundamentalAnalysis as fa

        profile = fa.profile(ticker, api_key)
        if profile is None or (hasattr(profile, "empty") and profile.empty):
            return {"ticker": ticker, "error": "no profile data"}
        if hasattr(profile, "to_dict"):
            data = profile.iloc[:, 0].to_dict() if profile.shape[1] >= 1 else profile.to_dict()
            return {"ticker": ticker, **{str(k): v for k, v in data.items()}}
        return {"ticker": ticker, "raw": str(profile)}
    except Exception as exc:  # soft-fail for optional dependency/network
        return {"ticker": ticker, "error": str(exc)}
