@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" backend\create_admin.py
pause
