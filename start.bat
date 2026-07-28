@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  python -m venv .venv
  .\.venv\Scripts\python -m pip install -r requirements.txt
  .\.venv\Scripts\python -m pip install -e ".[dev]"
)
echo Starting Quant Fullstack at http://127.0.0.1:8088/
.\.venv\Scripts\python -m quant_fullstack serve --host 127.0.0.1 --port 8088
