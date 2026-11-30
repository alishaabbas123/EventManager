@echo off
setlocal
cd /d "%~dp0"
title Event Manager - MySQL
echo ==========================================
echo       EVENT MANAGER - MYSQL EDITION
echo ==========================================
echo.
where python >nul 2>nul
if errorlevel 1 (
 echo ERROR: Python was not found on PATH. Reinstall and tick "Add Python to PATH".
 pause
 exit /b 1
)
if not exist ".env" (
 echo ERROR: .env file not found. Copy .env.example to .env and fill in settings.
 pause
 exit /b 1
)
echo Installing required Python packages...
python -m pip install -r requirements.txt
if errorlevel 1 (echo Package installation failed.& pause & exit /b 1)
echo.
echo Starting Event Manager...
python app.py
if errorlevel 1 echo The application stopped. Check MySQL service, database, .env and errors above.
pause
