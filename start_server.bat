@echo off
setlocal enabledelayedexpansion

:menu
cls
echo ========================================
echo  DJANGO SERVER - QUICK START MENU
echo ========================================
echo.
echo How do you want to run the server?
echo.
echo [1] Local Only (This Computer)
echo     Access: http://localhost:8000
echo.
echo [2] Network Access (Same WiFi/LAN)
echo     Access: http://YOUR_IP:8000
echo     For: Classroom setting, all students same WiFi
echo.
echo [3] Internet Tunnel - Ngrok (Remote Students)
echo     Access: https://xxxx.ngrok.io
echo     For: Students accessing from home/internet
echo     Requires: Ngrok installation
echo.
echo [4] Configure Ngrok (First Time Setup)
echo.
echo [5] Show All Access Methods Guide
echo.
echo [0] Exit
echo.
echo ========================================
set /p choice=Enter your choice (0-5): 

if "%choice%"=="1" goto local
if "%choice%"=="2" goto network
if "%choice%"=="3" goto tunnel
if "%choice%"=="4" goto configure
if "%choice%"=="5" goto guide
if "%choice%"=="0" goto end

echo Invalid choice! Press any key to try again...
pause >nul
goto menu

:local
cls
echo ========================================
echo Starting LOCAL SERVER
echo ========================================
echo.
python manage.py runserver
goto end

:network
cls
echo ========================================
echo Starting NETWORK-ACCESSIBLE SERVER
echo ========================================
echo.
call run_server_enhanced.bat
goto end

:tunnel
cls
echo ========================================
echo Starting with NGROK TUNNEL
echo ========================================
echo.

REM Check if ngrok is installed
where ngrok >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Ngrok is not installed!
    echo.
    echo Please run option [4] to configure ngrok first.
    echo Or install manually from: https://ngrok.com/download
    echo.
    pause
    goto menu
)

echo Using PowerShell script for better experience...
powershell -ExecutionPolicy Bypass -File setup_ngrok_tunnel.ps1
goto end

:configure
cls
call configure_ngrok.bat
pause
goto menu

:guide
cls
echo.
echo Opening access guide in notepad...
if exist "TUNNEL_ACCESS_GUIDE.md" (
    start notepad TUNNEL_ACCESS_GUIDE.md
) else (
    echo Guide not found. Check TUNNEL_ACCESS_GUIDE.md
)
echo.
pause
goto menu

:end
endlocal
