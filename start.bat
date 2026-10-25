@echo off
title mail2git - Automated GitHub Email OSINT
cd /d "%~dp0"
echo ========================================================
echo   mail2git - Automated GitHub Email OSINT Engine
echo ========================================================
echo.
echo Starting FastAPI Web Server on http://127.0.0.1:3000 ...
start "" "http://127.0.0.1:3000"
python server.py
pause
