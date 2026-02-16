# ===========================================================
# Robust Django Server Startup Script for Windows PowerShell
# Handles multiple connections and prevents broken pipe errors
# ===========================================================

# Enable delayed expansion
$ErrorActionPreference = "Continue"

Write-Host ""
Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host "  Starting Django Server with Enhanced Connection Handling" -ForegroundColor Cyan
Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host ""

# Create logs directory if it doesn't exist
if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Path "logs" -Force | Out-Null
    Write-Host "Created logs directory" -ForegroundColor Green
}

# Activate virtual environment if it exists
if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    & .\.venv\Scripts\Activate.ps1
} elseif (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    & .\venv\Scripts\Activate.ps1
} else {
    Write-Host "Warning: No virtual environment found. Using system Python." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Server Features:" -ForegroundColor Green
Write-Host "  - Broken pipe error handling" -ForegroundColor White
Write-Host "  - Connection pooling" -ForegroundColor White
Write-Host "  - Request optimization" -ForegroundColor White
Write-Host "  - Mobile device support" -ForegroundColor White
Write-Host "  - Cross-device access" -ForegroundColor White
Write-Host "  - Automatic connection recovery" -ForegroundColor White
Write-Host ""

# Get local IP addresses
Write-Host "Detecting network addresses..." -ForegroundColor Yellow
$ips = Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike "127.*" } | Select-Object -ExpandProperty IPAddress

Write-Host "  Localhost:  http://127.0.0.1:8000" -ForegroundColor Cyan
Write-Host "  Local:      http://localhost:8000" -ForegroundColor Cyan

foreach ($ip in $ips) {
    if ($ip -and $ip -ne "") {
        Write-Host "  Network IP: http://$($ip):8000" -ForegroundColor Cyan
    }
}

Write-Host ""
Write-Host "Connection Info:" -ForegroundColor Green
Write-Host "  - Connection errors will be logged to: logs/connections.log" -ForegroundColor White
Write-Host "  - Server logs saved to: logs/django.log" -ForegroundColor White
Write-Host "  - Press Ctrl+C to stop the server" -ForegroundColor White
Write-Host ""
Write-Host "=========================================================" -ForegroundColor Cyan
Write-Host ""

# Run Django development server
try {
    python manage.py runserver 0.0.0.0:8000
    $exitCode = $LASTEXITCODE
    
    if ($exitCode -eq 0) {
        Write-Host ""
        Write-Host "Server stopped normally." -ForegroundColor Green
    } else {
        Write-Host ""
        Write-Host "[ERROR] Server exited with errors. Check logs/django.log" -ForegroundColor Red
        Write-Host ""
    }
} catch {
    Write-Host ""
    Write-Host "[ERROR] Failed to start server: $_" -ForegroundColor Red
    Write-Host ""
}

Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
