# quant-fullstack

Independent US equities quant toolkit assembled from the best single tool per capability in [awesome-systematic-trading](https://github.com/paperswithbacktest/awesome-systematic-trading).

## Stack

| Layer | Tool |
|-------|------|
| Data | yfinance |
| Fundamentals | fundamentalanalysis (optional API key) |
| Indicators | pandas-ta style core (SMA/RSI/MACD) |
| Charts | mplfinance |
| Backtest | vectorbt (+ fallback) |
| Report | quantstats |
| Portfolio | PyPortfolioOpt |
| Broker (later) | ib_insync |

## Install

```powershell
cd quant-fullstack
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\pip install -e ".[dev]"
```

### Python 3.14 note

`vectorbt` / `pandas-ta` / `numba` currently need Python `<3.14`.  
On 3.14 the core stack still runs: indicators are pure pandas; backtest uses a built-in fallback engine.  
Optional numba stack (when on 3.11–3.13):

```powershell
.\.venv\Scripts\pip install -e ".[numba-stack]"
```

## Commands

```powershell
.\.venv\Scripts\python -m quant_fullstack analyze AAPL
.\.venv\Scripts\python -m quant_fullstack backtest AAPL --strategy momentum
.\.venv\Scripts\python -m quant_fullstack backtest AAPL --strategy mean_reversion
.\.venv\Scripts\python -m quant_fullstack portfolio AAPL MSFT GOOGL
.\.venv\Scripts\python -m quant_fullstack forecast AAPL
.\.venv\Scripts\python -m quant_fullstack ml AAPL
.\.venv\Scripts\python -m quant_fullstack paper --side buy --ticker AAPL --qty 1
.\.venv\Scripts\python -m quant_fullstack serve
```

Web UI: http://127.0.0.1:8088/

Outputs go to `outputs/`. Cached OHLCV goes to `data/`.

If Yahoo Finance rate-limits you, re-run later; successful downloads are cached as parquet under `data/` and reused automatically.

## Tests

```powershell
.\.venv\Scripts\pytest -v
```

## Deploy

### Local one-click

```powershell
.\start.bat
```

### Render.com (free web)

1. Push this folder to GitHub
2. New Web Service → connect repo → runtime Python
3. Build: `pip install -r requirements.txt && pip install -e .`
4. Start: `python -m quant_fullstack serve --host 0.0.0.0 --port $PORT`
5. Or use `render.yaml` blueprint

### Fly.io

```powershell
fly launch --no-deploy
fly deploy
```

### Docker

```powershell
docker build -t quant-fullstack .
docker run -p 8088:8088 quant-fullstack
```

## Design / plan

- Spec: `../docs/superpowers/specs/2026-07-28-us-quant-fullstack-tooling-design.md`
- Plan: `../docs/superpowers/plans/2026-07-28-quant-fullstack.md`
