@echo off
setlocal enabledelayedexpansion

echo ========================================
echo ENHANCED MULTI-ACCESS DJANGO SERVER
echo ========================================
echo.

REM Activate virtual environment if it exists
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
)

echo [1/3] Detecting Network Configuration...
echo.

REM Get local IP address
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    set "ip=%%a"
    set "ip=!ip:~1!"
    if not "!ip!"=="" (
        if not "!ip:~0,3!"=="169" (
            set "LOCAL_IP=!ip!"
        )
    )
)

echo [2/3] Server Access Points
echo ========================================
echo.
echo LOCAL ACCESS (Same Computer):
echo   http://localhost:8000
echo   http://127.0.0.1:8000
echo.
if defined LOCAL_IP (
    echo NETWORK ACCESS (Same WiFi/LAN):
    echo   http://!LOCAL_IP!:8000
    echo.
    echo MOBILE DEVICES:
    echo   1. Connect to same WiFi network
    echo   2. Open browser and navigate to:
    echo      http://!LOCAL_IP!:8000
    echo.
) else (
    echo WARNING: Could not detect local IP
    echo Run 'ipconfig' to find your IPv4 address
    echo.
)

echo TUNNEL ACCESS (Internet - Remote Students):
echo.
echo   Option A - Ngrok (Recommended):
echo   1. Install: https://ngrok.com/download
echo   2. Run: ngrok http 8000
echo   3. Use the forwarding URL (e.g., https://xxxx.ngrok.io)
echo.
echo   Option B - Cloudflare Tunnel:
echo   1. Install: https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/install-and-setup/installation/
echo   2. Run: cloudflared tunnel --url http://localhost:8000
echo.
echo   Option C - LocalTunnel:
echo   1. Install: npm install -g localtunnel
echo   2. Run: lt --port 8000
echo.
echo ========================================

echo.
echo [3/3] Starting Django Development Server...
echo.
echo Press CTRL+C to stop the server
echo ========================================
echo.

REM Start the server with enhanced settings
python manage.py runserver 0.0.0.0:8000

endlocal
