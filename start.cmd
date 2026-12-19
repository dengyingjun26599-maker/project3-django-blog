@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
    python -m venv .venv
    if errorlevel 1 goto fail
)
"%PY%" -c "import django; assert django.get_version() == '5.2.20'" >nul 2>&1
if errorlevel 1 (
    "%PY%" -m pip install -r requirements.txt
    if errorlevel 1 goto fail
)
"%PY%" manage.py migrate --noinput
if errorlevel 1 goto fail
"%PY%" manage.py prepare_demo
if errorlevel 1 goto fail
echo.
echo Open http://127.0.0.1:8000/ in your browser.
echo Local sign-in details: .demo-accounts.json
echo Press Ctrl+C to stop.
"%PY%" manage.py runserver 127.0.0.1:8000 --noreload
if not errorlevel 1 exit /b 0
:fail
echo Please see README.md for manual setup and troubleshooting.
pause
exit /b 1
