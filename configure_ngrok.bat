@echo off
echo ========================================
echo NGROK SETUP AND CONFIGURATION
echo ========================================
echo.

REM Check if ngrok is installed
where ngrok >nul 2>&1
if %errorlevel% neq 0 (
    echo [X] Ngrok is NOT installed
    echo.
    echo Installation Options:
    echo.
    echo Option 1 - Chocolatey (Recommended):
    echo   choco install ngrok
    echo.
    echo Option 2 - Manual Download:
    echo   1. Visit: https://ngrok.com/download
    echo   2. Download the Windows version
    echo   3. Extract ngrok.exe to this folder or add to PATH
    echo.
    pause
    exit /b 1
) else (
    echo [✓] Ngrok is installed
    ngrok version
    echo.
)

echo ========================================
echo AUTHENTICATION (Recommended)
echo ========================================
echo.
echo Free ngrok accounts get better features:
echo   • Longer session times
echo   • More connections
echo   • Reserved domains (paid plans)
echo.
echo To authenticate:
echo   1. Sign up: https://dashboard.ngrok.com/signup
echo   2. Get your authtoken from dashboard
echo   3. Run: ngrok config add-authtoken YOUR_TOKEN
echo.
echo Already have a token? Enter it now (or press Enter to skip):
set /p authtoken=

if not "%authtoken%"=="" (
    echo.
    echo Configuring ngrok with your authtoken...
    ngrok config add-authtoken %authtoken%
    echo.
    if %errorlevel% equ 0 (
        echo [✓] Authtoken configured successfully!
    ) else (
        echo [X] Failed to configure authtoken
    )
) else (
    echo.
    echo Skipping authentication setup
)

echo.
echo ========================================
echo CONFIGURATION COMPLETE
echo ========================================
echo.
echo You can now run the server with tunnel:
echo   • Windows: run_with_ngrok.bat
echo   • PowerShell: setup_ngrok_tunnel.ps1
echo.
pause
