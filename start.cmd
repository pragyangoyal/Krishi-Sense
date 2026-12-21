@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Create the project environment first. See README.md.
    exit /b 1
)
if not exist "frontend\dist\index.html" (
    echo Build the dashboard with npm run build --prefix frontend first.
    exit /b 1
)
".venv\Scripts\python.exe" -m alembic -c backend/alembic.ini upgrade head
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
