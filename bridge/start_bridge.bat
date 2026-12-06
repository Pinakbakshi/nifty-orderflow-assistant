@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3 -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
echo.
echo Starting local Groww bridge on http://127.0.0.1:8765
echo Keep this window open while using the dashboard.
echo Credentials are stored in bridge\.env and are not committed.
python -m uvicorn server:app --host 127.0.0.1 --port 8765
pause
