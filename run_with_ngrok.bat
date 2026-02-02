@echo off
setlocal enabledelayedexpansion

echo ========================================
echo DJANGO SERVER WITH NGROK TUNNEL
echo ========================================
echo.

REM Check if ngrok is installed
where ngrok >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: ngrok is not installed or not in PATH
    echo.
    echo Please install ngrok:
    echo   1. Download from: https://ngrok.com/download
    echo   2. Extract ngrok.exe to a folder
    echo   3. Add that folder to your system PATH
    echo      OR copy ngrok.exe to this project folder
    echo.
    pause
    exit /b 1
)

REM Activate virtual environment if it exists
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
)

echo Starting Django server in background...
echo.

REM Start Django server in a new window
start "Django Server" /min cmd /c "python manage.py runserver 0.0.0.0:8000"

REM Wait a few seconds for server to start
timeout /t 3 /nobreak >nul

echo Starting ngrok tunnel...
echo.
echo ========================================
echo TUNNEL INFORMATION
echo ========================================
echo.
echo The ngrok URL will appear below.
echo Share that URL with students for remote access.
echo.
echo IMPORTANT: 
echo   - Keep this window open to maintain the tunnel
echo   - Press CTRL+C to stop both ngrok and the server
echo.
echo ========================================
echo.

REM Start ngrok (this will show the forwarding URL)
ngrok http 8000

REM When ngrok exits, kill the Django server
echo.
echo Stopping Django server...
taskkill /FI "WindowTitle eq Django Server*" /F >nul 2>&1

endlocal
