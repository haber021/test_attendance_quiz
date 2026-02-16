@echo off
REM Django Server Helper - Windows Batch Version
REM Auto-refresh terminal and smooth data processing

title Django Development Server - Auto Helper

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Set Python unbuffered mode for real-time output
set PYTHONUNBUFFERED=1

:START
cls
echo ================================================================
echo          Django Development Server - Auto Helper
echo          Real-time Data Processing with Auto-Refresh
echo ================================================================
echo.
echo Server will run on: http://0.0.0.0:8000
echo Local Access: http://localhost:8000
echo Network Access: http://[YOUR-IP]:8000
echo.
echo Started: %date% %time%
echo.
echo Press Ctrl+C to stop the server
echo ================================================================
echo.

REM Check for migrations
echo Checking database status...
python manage.py migrate --check >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Pending migrations detected!
    echo.
    choice /C YN /M "Apply migrations now"
    if errorlevel 2 goto RUNSERVER
    echo Applying migrations...
    python manage.py migrate
    echo.
)

:RUNSERVER
echo Starting server with auto-reload enabled...
echo ================================================================
echo.

REM Run server with auto-reload
python manage.py runserver 0.0.0.0:8000

REM If server stops, ask to restart
echo.
echo ================================================================
echo Server stopped at %time%
echo.
choice /C YN /M "Restart server"
if errorlevel 2 goto END
goto START

:END
echo.
echo Server helper closed.
pause
