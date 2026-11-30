@echo off
setlocal
cd /d "%~dp0"
echo === Event Manager MySQL startup ===
echo Checking Python...
python --version
if errorlevel 1 goto python_error
echo Installing dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 goto install_error
echo Starting application...
python app.py
if errorlevel 1 goto app_error
echo Application stopped.
pause
exit /b 0
:python_error
echo Python was not found. Confirm Python is installed and added to PATH.
pause
exit /b 1
:install_error
echo Dependency installation failed.
pause
exit /b 1
:app_error
echo Application failed to start. Copy the error above and send it for help.
pause
exit /b 1
