from __future__ import annotations

import argparse
import json
from pathlib import Path

from quant_fullstack.backtest.engine import run_vectorbt, signals_to_entries_exits
from quant_fullstack.config import DEFAULT_INTERVAL, DEFAULT_PERIOD, OUTPUT_DIR
from quant_fullstack.data.fundamentals import get_profile
from quant_fullstack.data.market import fetch_multi_close, fetch_ohlcv
from quant_fullstack.execution.paper import PaperBroker
from quant_fullstack.forecast.ts import forecast_close
from quant_fullstack.indicators.ta import add_core_indicators
from quant_fullstack.ml.signal import ml_direction_score
from quant_fullstack.portfolio.optimize import optimize_max_sharpe
from quant_fullstack.report.performance import save_tearsheet, simple_stats
from quant_fullstack.strategies import STRATEGIES
from quant_fullstack.viz.charts import save_candlestick


def cmd_analyze(args: argparse.Namespace) -> int:
    df = fetch_ohlcv(args.ticker, period=args.period, interval=args.interval, use_cache=not args.no_cache)
    ind = add_core_indicators(df)
    chart = save_candlestick(ind, args.ticker)
    rets = ind["Close"].pct_change().dropna()
    tear = save_tearsheet(rets, args.ticker)
    stats = simple_stats(rets)
    print(f"ticker={args.ticker.upper()} rows={len(df)}")
    print(f"chart={chart}")
    print(f"tearsheet={tear}")
    print(json.dumps(stats, indent=2))
    if args.fundamentals:
        print(json.dumps(get_profile(args.ticker), indent=2, default=str))
    return 0


def cmd_backtest(args: argparse.Namespace) -> int:
    name = args.strategy
    if name not in STRATEGIES:
        raise SystemExit(f"unknown strategy: {name}; choose from {list(STRATEGIES)}")
    df = fetch_ohlcv(args.ticker, period=args.period, interval=args.interval, use_cache=not args.no_cache)
    signals = STRATEGIES[name](df)
    entries, exits = signals_to_entries_exits(signals)
    stats = run_vectorbt(df["Close"], entries, exits)
    out = OUTPUT_DIR / f"{args.ticker.upper()}_{name}_stats.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=2))
    print(f"saved={out}")
    return 0


def cmd_portfolio(args: argparse.Namespace) -> int:
    prices = fetch_multi_close(args.tickers, period=args.period, interval=args.interval, use_cache=not args.no_cache)
    weights = optimize_max_sharpe(prices)
    result = {k: float(v) for k, v in weights.items()}
    out = OUTPUT_DIR / "portfolio_weights.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"saved={out}")
    return 0


def cmd_forecast(args: argparse.Namespace) -> int:
    df = fetch_ohlcv(args.ticker, period=args.period, interval=args.interval, use_cache=not args.no_cache)
    result = forecast_close(df["Close"], horizon=args.horizon)
    print(json.dumps(result, indent=2))
    return 0


def cmd_ml(args: argparse.Namespace) -> int:
    df = fetch_ohlcv(args.ticker, period=args.period, interval=args.interval, use_cache=not args.no_cache)
    result = ml_direction_score(df, horizon=args.horizon)
    print(json.dumps(result, indent=2))
    return 0


def cmd_paper(args: argparse.Namespace) -> int:
    broker = PaperBroker.load()
    if args.reset:
        broker = PaperBroker()
        broker.save()
        print(json.dumps(broker.snapshot(), indent=2))
        return 0
    if args.side:
        price = args.price
        if price is None:
            price = float(fetch_ohlcv(args.ticker, period="1mo")["Close"].iloc[-1])
        result = broker.order(args.ticker, args.side, args.qty, price, marks={args.ticker.upper(): price})
        if result.get("ok"):
            broker.save()
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1
    marks = {}
    for t in broker.positions:
        try:
            marks[t] = float(fetch_ohlcv(t, period="1mo")["Close"].iloc[-1])
        except Exception:
            marks[t] = 0.0
    print(json.dumps(broker.snapshot(marks), indent=2))
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    import os

    from quant_fullstack.web.api_server import main as serve_main

    host = args.host or os.environ.get("HOST", "0.0.0.0")
    port = args.port or int(os.environ.get("PORT", "8088"))
    serve_main(host=host, port=port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="quant-fullstack", description="US equities quant toolkit")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("analyze", help="OHLCV + indicators + chart + tearsheet")
    a.add_argument("ticker")
    a.add_argument("--period", default=DEFAULT_PERIOD)
    a.add_argument("--interval", default=DEFAULT_INTERVAL)
    a.add_argument("--no-cache", action="store_true")
    a.add_argument("--fundamentals", action="store_true")
    a.set_defaults(func=cmd_analyze)

    b = sub.add_parser("backtest", help="Run sample strategy backtest")
    b.add_argument("ticker")
    b.add_argument("--strategy", default="momentum", choices=sorted(STRATEGIES))
    b.add_argument("--period", default=DEFAULT_PERIOD)
    b.add_argument("--interval", default=DEFAULT_INTERVAL)
    b.add_argument("--no-cache", action="store_true")
    b.set_defaults(func=cmd_backtest)

    c = sub.add_parser("portfolio", help="Max-Sharpe portfolio weights")
    c.add_argument("tickers", nargs="+")
    c.add_argument("--period", default=DEFAULT_PERIOD)
    c.add_argument("--interval", default=DEFAULT_INTERVAL)
    c.add_argument("--no-cache", action="store_true")
    c.set_defaults(func=cmd_portfolio)

    f = sub.add_parser("forecast", help="ARIMA/trend close forecast")
    f.add_argument("ticker")
    f.add_argument("--horizon", type=int, default=5)
    f.add_argument("--period", default=DEFAULT_PERIOD)
    f.add_argument("--interval", default=DEFAULT_INTERVAL)
    f.add_argument("--no-cache", action="store_true")
    f.set_defaults(func=cmd_forecast)

    m = sub.add_parser("ml", help="ML direction score")
    m.add_argument("ticker")
    m.add_argument("--horizon", type=int, default=5)
    m.add_argument("--period", default="2y")
    m.add_argument("--interval", default=DEFAULT_INTERVAL)
    m.add_argument("--no-cache", action="store_true")
    m.set_defaults(func=cmd_ml)

    ppr = sub.add_parser("paper", help="Paper broker snapshot / order")
    ppr.add_argument("--ticker", default="AAPL")
    ppr.add_argument("--side", choices=["buy", "sell"])
    ppr.add_argument("--qty", type=float, default=1.0)
    ppr.add_argument("--price", type=float)
    ppr.add_argument("--reset", action="store_true")
    ppr.set_defaults(func=cmd_paper)

    srv = sub.add_parser("serve", help="Start web UI + API")
    srv.add_argument("--host", default=None)
    srv.add_argument("--port", type=int, default=None)
    srv.set_defaults(func=cmd_serve)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
