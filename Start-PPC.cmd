@echo off
cd /d "%~dp0"
start "PPC API" /min /D "%~dp0backend" "%~dp0.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
start "PPC Web" /min /D "%~dp0frontend" cmd.exe /c npm.cmd run preview
timeout /t 6 /nobreak >nul
start "" http://127.0.0.1:5173/
