# Quick Start Server Menu - PowerShell Version

function Show-Menu {
    Clear-Host
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "  DJANGO SERVER - QUICK START MENU" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "How do you want to run the server?" -ForegroundColor White
    Write-Host ""
    Write-Host "[1] " -ForegroundColor Yellow -NoNewline
    Write-Host "Local Only (This Computer)"
    Write-Host "    Access: http://localhost:8000" -ForegroundColor Gray
    Write-Host ""
    Write-Host "[2] " -ForegroundColor Yellow -NoNewline
    Write-Host "Network Access (Same WiFi/LAN)"
    Write-Host "    Access: http://YOUR_IP:8000" -ForegroundColor Gray
    Write-Host "    For: Classroom setting, all students same WiFi" -ForegroundColor Gray
    Write-Host ""
    Write-Host "[3] " -ForegroundColor Yellow -NoNewline
    Write-Host "Internet Tunnel - Ngrok (Remote Students)"
    Write-Host "    Access: https://xxxx.ngrok.io" -ForegroundColor Gray
    Write-Host "    For: Students accessing from home/internet" -ForegroundColor Gray
    Write-Host "    Requires: Ngrok installation" -ForegroundColor Gray
    Write-Host ""
    Write-Host "[4] " -ForegroundColor Yellow -NoNewline
    Write-Host "Configure Ngrok (First Time Setup)"
    Write-Host ""
    Write-Host "[5] " -ForegroundColor Yellow -NoNewline
    Write-Host "Show All Access Methods Guide"
    Write-Host ""
    Write-Host "[0] " -ForegroundColor Red -NoNewline
    Write-Host "Exit"
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
}

function Start-LocalServer {
    Clear-Host
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Starting LOCAL SERVER" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    
    # Activate venv if exists
    if (Test-Path ".venv\Scripts\Activate.ps1") {
        & .venv\Scripts\Activate.ps1
    }
    
    python manage.py runserver
}

function Start-NetworkServer {
    Clear-Host
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Starting NETWORK-ACCESSIBLE SERVER" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    
    & .\run_server_enhanced.bat
}

function Start-TunnelServer {
    Clear-Host
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Starting with NGROK TUNNEL" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    
    # Check if ngrok is installed
    if (-not (Get-Command ngrok -ErrorAction SilentlyContinue)) {
        Write-Host "ERROR: Ngrok is not installed!" -ForegroundColor Red
        Write-Host ""
        Write-Host "Please run option [4] to configure ngrok first." -ForegroundColor Yellow
        Write-Host "Or install manually from: https://ngrok.com/download" -ForegroundColor Yellow
        Write-Host ""
        pause
        return
    }
    
    & .\setup_ngrok_tunnel.ps1
}

function Configure-Ngrok {
    Clear-Host
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "NGROK SETUP AND CONFIGURATION" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    
    # Check if ngrok is installed
    if (-not (Get-Command ngrok -ErrorAction SilentlyContinue)) {
        Write-Host "[X] Ngrok is NOT installed" -ForegroundColor Red
        Write-Host ""
        Write-Host "Installation Options:" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "Option 1 - Chocolatey (Recommended):"
        Write-Host "  choco install ngrok"
        Write-Host ""
        Write-Host "Option 2 - Manual Download:"
        Write-Host "  1. Visit: https://ngrok.com/download"
        Write-Host "  2. Download the Windows version"
        Write-Host "  3. Extract and add to PATH"
        Write-Host ""
        pause
        return
    }
    
    Write-Host "[✓] Ngrok is installed" -ForegroundColor Green
    ngrok version
    Write-Host ""
    
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "AUTHENTICATION (Recommended)" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Free ngrok accounts get better features:"
    Write-Host "  • Longer session times"
    Write-Host "  • More connections"
    Write-Host "  • Reserved domains (paid plans)"
    Write-Host ""
    Write-Host "To authenticate:"
    Write-Host "  1. Sign up: https://dashboard.ngrok.com/signup"
    Write-Host "  2. Get your authtoken from dashboard"
    Write-Host "  3. Enter it below"
    Write-Host ""
    
    $authtoken = Read-Host "Enter your authtoken (or press Enter to skip)"
    
    if ($authtoken) {
        Write-Host ""
        Write-Host "Configuring ngrok with your authtoken..." -ForegroundColor Yellow
        ngrok config add-authtoken $authtoken
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "[✓] Authtoken configured successfully!" -ForegroundColor Green
        } else {
            Write-Host "[X] Failed to configure authtoken" -ForegroundColor Red
        }
    } else {
        Write-Host ""
        Write-Host "Skipping authentication setup" -ForegroundColor Gray
    }
    
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "CONFIGURATION COMPLETE" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    pause
}

function Show-Guide {
    Clear-Host
    Write-Host ""
    Write-Host "Opening access guide..." -ForegroundColor Green
    
    if (Test-Path "TUNNEL_ACCESS_GUIDE.md") {
        Start-Process notepad "TUNNEL_ACCESS_GUIDE.md"
    } else {
        Write-Host "Guide not found. Check TUNNEL_ACCESS_GUIDE.md" -ForegroundColor Red
    }
    
    Write-Host ""
    pause
}

# Main loop
do {
    Show-Menu
    $choice = Read-Host "Enter your choice (0-5)"
    
    switch ($choice) {
        "1" { Start-LocalServer }
        "2" { Start-NetworkServer }
        "3" { Start-TunnelServer }
        "4" { Configure-Ngrok }
        "5" { Show-Guide }
        "0" { 
            Write-Host "Goodbye!" -ForegroundColor Green
            break 
        }
        default { 
            Write-Host "Invalid choice! Press any key to try again..." -ForegroundColor Red
            pause 
        }
    }
} while ($choice -ne "0")
