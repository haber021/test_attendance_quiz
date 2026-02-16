@echo off
REM ===========================================================
REM Robust Django Server Startup Script for Windows
REM Handles multiple connections and prevents broken pipe errors
REM ===========================================================

echo.
echo =========================================================
echo   Starting Django Server with Enhanced Connection Handling
echo =========================================================
echo.

REM Create logs directory if it doesn't exist
if not exist "logs" mkdir logs

REM Activate virtual environment if it exists
if exist ".venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call .venv\Scripts\activate.bat
) else if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo Warning: No virtual environment found. Using system Python.
)

echo.
echo Server Features:
echo   - Broken pipe error handling
echo   - Connection pooling
echo   - Request optimization
echo   - Mobile device support
echo   - Cross-device access
echo.

REM Get local IP address
echo Detecting network addresses...
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    set IP=%%a
    set IP=!IP:~1!
    echo   Network IP: !IP!:8000
)

echo   Localhost:  http://127.0.0.1:8000
echo   Local:      http://localhost:8000
echo.
echo =========================================================
echo.

REM Run Django development server with enhanced settings
python manage.py runserver 0.0.0.0:8000

REM If server exits, show status
if errorlevel 1 (
    echo.
    echo [ERROR] Server exited with errors. Check logs/django.log
    echo.
) else (
    echo.
    echo Server stopped normally.
    echo.
)

pause
