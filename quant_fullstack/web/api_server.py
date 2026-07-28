from __future__ import annotations

import json
import mimetypes
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from quant_fullstack.backtest.engine import run_vectorbt, signals_to_entries_exits
from quant_fullstack.config import OUTPUT_DIR
from quant_fullstack.data.fundamentals import get_profile
from quant_fullstack.data.market import fetch_multi_close, fetch_ohlcv
from quant_fullstack.execution.paper import PaperBroker
from quant_fullstack.forecast.ts import forecast_close
from quant_fullstack.indicators.ta import add_core_indicators
from quant_fullstack.ml.signal import ml_direction_score
from quant_fullstack.portfolio.optimize import optimize_max_sharpe
from quant_fullstack.report.performance import simple_stats
from quant_fullstack.strategies import STRATEGIES

import os

STATIC_DIR = Path(__file__).resolve().parent / "static"
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8088"))


def _json(handler: BaseHTTPRequestHandler, status: int, payload: Any) -> None:
    body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type")
    handler.end_headers()
    handler.wfile.write(body)


def _read_json(handler: BaseHTTPRequestHandler) -> dict:
    length = int(handler.headers.get("Content-Length", "0") or 0)
    if length <= 0:
        return {}
    raw = handler.rfile.read(length)
    return json.loads(raw.decode("utf-8"))


def _qs(path: str) -> dict[str, str]:
    q = parse_qs(urlparse(path).query)
    return {k: v[0] for k, v in q.items() if v}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        print(f"[api] {self.address_string()} {fmt % args}")

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        try:
            self._route_get()
        except Exception as exc:
            _json(self, 500, {"ok": False, "error": str(exc), "trace": traceback.format_exc()[-1500:]})

    def do_POST(self) -> None:
        try:
            self._route_post()
        except Exception as exc:
            _json(self, 500, {"ok": False, "error": str(exc), "trace": traceback.format_exc()[-1500:]})

    def _route_get(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        q = _qs(self.path)

        if path in ("/", "/index.html"):
            return self._static("index.html")
        if path.startswith("/static/"):
            return self._static(path[len("/static/") :])
        if path == "/api/health":
            return _json(self, 200, {"ok": True, "service": "quant-fullstack", "version": "0.1.0"})
        if path.startswith("/api/analyze/"):
            ticker = unquote(path.split("/")[-1]).upper()
            period = q.get("period", "6mo")
            df = fetch_ohlcv(ticker, period=period)
            ind = add_core_indicators(df)
            rets = ind["Close"].pct_change().dropna()
            tail = ind.tail(120).reset_index()
            date_col = tail.columns[0]
            bars = [
                {
                    "date": str(r[date_col])[:10],
                    "open": float(r["Open"]),
                    "high": float(r["High"]),
                    "low": float(r["Low"]),
                    "close": float(r["Close"]),
                    "volume": float(r["Volume"]),
                    "sma20": None if r.get("SMA20") != r.get("SMA20") else float(r["SMA20"]) if "SMA20" in r else None,
                    "rsi14": None if r.get("RSI14") != r.get("RSI14") else float(r["RSI14"]) if "RSI14" in r else None,
                }
                for _, r in tail.iterrows()
            ]
            # clean nan
            for b in bars:
                for k, v in list(b.items()):
                    if v is not None and isinstance(v, float) and v != v:
                        b[k] = None
            return _json(
                self,
                200,
                {
                    "ok": True,
                    "ticker": ticker,
                    "rows": len(df),
                    "stats": simple_stats(rets),
                    "last": {
                        "close": float(ind["Close"].iloc[-1]),
                        "sma20": float(ind["SMA20"].dropna().iloc[-1]) if ind["SMA20"].notna().any() else None,
                        "rsi14": float(ind["RSI14"].dropna().iloc[-1]) if ind["RSI14"].notna().any() else None,
                    },
                    "bars": bars,
                    "profile": get_profile(ticker),
                },
            )
        if path.startswith("/api/backtest/"):
            ticker = unquote(path.split("/")[-1]).upper()
            strategy = q.get("strategy", "momentum")
            period = q.get("period", "1y")
            if strategy not in STRATEGIES:
                return _json(self, 400, {"ok": False, "error": f"unknown strategy {strategy}"})
            df = fetch_ohlcv(ticker, period=period)
            signals = STRATEGIES[strategy](df)
            entries, exits = signals_to_entries_exits(signals)
            stats = run_vectorbt(df["Close"], entries, exits)
            return _json(self, 200, {"ok": True, "ticker": ticker, "strategy": strategy, "stats": stats})
        if path == "/api/portfolio":
            tickers = [t.strip().upper() for t in q.get("tickers", "AAPL,MSFT,GOOGL").split(",") if t.strip()]
            period = q.get("period", "1y")
            prices = fetch_multi_close(tickers, period=period)
            weights = optimize_max_sharpe(prices)
            return _json(self, 200, {"ok": True, "weights": {k: float(v) for k, v in weights.items()}})
        if path.startswith("/api/forecast/"):
            ticker = unquote(path.split("/")[-1]).upper()
            period = q.get("period", "1y")
            horizon = int(q.get("horizon", "5"))
            df = fetch_ohlcv(ticker, period=period)
            fc = forecast_close(df["Close"], horizon=horizon)
            return _json(self, 200, {"ok": True, "ticker": ticker, **fc})
        if path.startswith("/api/ml/"):
            ticker = unquote(path.split("/")[-1]).upper()
            period = q.get("period", "2y")
            df = fetch_ohlcv(ticker, period=period)
            score = ml_direction_score(df)
            return _json(self, 200, {"ok": True, "ticker": ticker, **score})
        if path == "/api/paper":
            broker = PaperBroker.load()
            marks = {}
            for t in broker.positions:
                try:
                    marks[t] = float(fetch_ohlcv(t, period="1mo")["Close"].iloc[-1])
                except Exception:
                    marks[t] = 0.0
            return _json(self, 200, {"ok": True, **broker.snapshot(marks)})
        if path.startswith("/api/outputs/"):
            name = path.split("/")[-1]
            f = OUTPUT_DIR / name
            if not f.exists() or not f.is_file():
                return _json(self, 404, {"ok": False, "error": "not found"})
            data = f.read_bytes()
            ctype = mimetypes.guess_type(str(f))[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        return _json(self, 404, {"ok": False, "error": "not found"})

    def _route_post(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        body = _read_json(self)
        if path == "/api/paper/order":
            broker = PaperBroker.load()
            ticker = str(body.get("ticker", "")).upper()
            side = str(body.get("side", "buy"))
            qty = float(body.get("qty", 0))
            try:
                price = float(body.get("price") or fetch_ohlcv(ticker, period="1mo")["Close"].iloc[-1])
            except Exception as exc:
                return _json(self, 400, {"ok": False, "error": f"price unavailable: {exc}"})
            marks = {ticker: price}
            result = broker.order(ticker, side, qty, price, marks=marks)
            if result.get("ok"):
                broker.save()
            return _json(self, 200 if result.get("ok") else 400, result)
        if path == "/api/paper/reset":
            broker = PaperBroker()
            broker.save()
            return _json(self, 200, {"ok": True, **broker.snapshot()})
        return _json(self, 404, {"ok": False, "error": "not found"})

    def _static(self, rel: str) -> None:
        target = (STATIC_DIR / rel).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            return _json(self, 404, {"ok": False, "error": "static not found"})
        data = target.read_bytes()
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main(host: str = HOST, port: int = PORT) -> None:
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    # Best-effort demo cache so cold starts still serve analyze/backtest offline-ish
    try:
        from quant_fullstack.config import DATA_DIR

        if not any(DATA_DIR.glob("*.parquet")):
            import runpy
            from pathlib import Path

            seed = Path(__file__).resolve().parents[2] / "scripts" / "seed_demo_data.py"
            if seed.exists():
                runpy.run_path(str(seed))
    except Exception as exc:
        print(f"[api] seed skipped: {exc}")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"quant-fullstack web: http://{host}:{port}/")
    server.serve_forever()


if __name__ == "__main__":
    main()
