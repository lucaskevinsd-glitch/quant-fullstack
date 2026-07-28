from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from quant_fullstack.config import OUTPUT_DIR


@dataclass
class RiskLimits:
    max_position_pct: float = 0.25
    max_daily_loss_pct: float = 0.05
    paper_only: bool = True


@dataclass
class PaperBroker:
    cash: float = 100_000.0
    positions: dict[str, float] = field(default_factory=dict)
    fills: list[dict[str, Any]] = field(default_factory=list)
    start_equity: float | None = None
    day_start_equity: float | None = None
    limits: RiskLimits = field(default_factory=RiskLimits)
    halted: bool = False

    def __post_init__(self) -> None:
        if self.start_equity is None:
            self.start_equity = float(self.cash)
        if self.day_start_equity is None:
            self.day_start_equity = float(self.cash)

    def equity(self, marks: dict[str, float]) -> float:
        eq = self.cash
        for t, qty in self.positions.items():
            eq += qty * float(marks.get(t, 0.0))
        return eq

    def _check_risk(self, marks: dict[str, float]) -> None:
        eq = self.equity(marks)
        if eq <= 0:
            self.halted = True
            return
        base = float(self.day_start_equity or self.start_equity or self.cash or 1.0)
        dd = (eq / base) - 1.0
        if dd <= -abs(self.limits.max_daily_loss_pct):
            self.halted = True

    def order(self, ticker: str, side: str, qty: float, price: float, marks: dict[str, float] | None = None) -> dict[str, Any]:
        if not self.limits.paper_only:
            raise RuntimeError("live trading disabled in this build")
        if self.halted:
            return {"ok": False, "error": "trading halted by risk limits"}
        ticker = ticker.upper()
        side = side.lower()
        qty = float(qty)
        price = float(price)
        if qty <= 0 or price <= 0:
            return {"ok": False, "error": "invalid qty/price"}
        marks = dict(marks or {})
        marks.setdefault(ticker, price)
        eq = self.equity(marks)
        notional = qty * price
        if notional / max(eq, 1e-9) > self.limits.max_position_pct + 1e-9 and side == "buy":
            return {"ok": False, "error": f"exceeds max_position_pct={self.limits.max_position_pct}"}
        if side == "buy":
            if notional > self.cash:
                return {"ok": False, "error": "insufficient cash"}
            self.cash -= notional
            self.positions[ticker] = self.positions.get(ticker, 0.0) + qty
        elif side == "sell":
            held = self.positions.get(ticker, 0.0)
            if qty > held:
                return {"ok": False, "error": "insufficient position"}
            self.cash += notional
            left = held - qty
            if left <= 1e-12:
                self.positions.pop(ticker, None)
            else:
                self.positions[ticker] = left
        else:
            return {"ok": False, "error": "side must be buy/sell"}
        fill = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "ticker": ticker,
            "side": side,
            "qty": qty,
            "price": price,
            "notional": notional,
        }
        self.fills.append(fill)
        self._check_risk(marks)
        return {"ok": True, "fill": fill, "cash": self.cash, "positions": dict(self.positions), "halted": self.halted}

    def snapshot(self, marks: dict[str, float] | None = None) -> dict[str, Any]:
        marks = marks or {}
        return {
            "cash": self.cash,
            "positions": dict(self.positions),
            "equity": self.equity(marks),
            "halted": self.halted,
            "limits": asdict(self.limits),
            "fills": list(self.fills[-50:]),
        }

    def save(self, path: Path | None = None) -> Path:
        path = path or (OUTPUT_DIR / "paper_broker.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "cash": self.cash,
            "positions": self.positions,
            "fills": self.fills,
            "start_equity": self.start_equity,
            "day_start_equity": self.day_start_equity,
            "limits": asdict(self.limits),
            "halted": self.halted,
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: Path | None = None) -> "PaperBroker":
        path = path or (OUTPUT_DIR / "paper_broker.json")
        if not path.exists():
            return cls()
        raw = json.loads(path.read_text(encoding="utf-8"))
        limits = RiskLimits(**raw.get("limits", {}))
        cash = float(raw.get("cash", 100_000))
        return cls(
            cash=cash,
            positions={k: float(v) for k, v in raw.get("positions", {}).items()},
            fills=list(raw.get("fills", [])),
            start_equity=float(raw.get("start_equity", cash)),
            day_start_equity=float(raw.get("day_start_equity", cash)),
            limits=limits,
            halted=bool(raw.get("halted", False)),
        )
