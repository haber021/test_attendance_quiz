# PowerShell Script for Django + Ngrok Setup
# More robust than batch file for error handling and process management

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "DJANGO SERVER WITH NGROK TUNNEL" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if ngrok is installed
if (-not (Get-Command ngrok -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: ngrok is not installed or not in PATH" -ForegroundColor Red
    Write-Host ""
    Write-Host "Installation Options:" -ForegroundColor Yellow
    Write-Host "  Option 1 - Using Chocolatey (Recommended):"
    Write-Host "    choco install ngrok"
    Write-Host ""
    Write-Host "  Option 2 - Manual Install:"
    Write-Host "    1. Download from: https://ngrok.com/download"
    Write-Host "    2. Extract and add to PATH"
    Write-Host ""
    pause
    exit 1
}

# Activate virtual environment if it exists
if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..." -ForegroundColor Green
    & .venv\Scripts\Activate.ps1
}

Write-Host "[1/3] Starting Django Development Server..." -ForegroundColor Yellow
Write-Host ""

# Start Django server as a background job
$djangoJob = Start-Job -ScriptBlock {
    param($projectPath)
    Set-Location $projectPath
    & python manage.py runserver 0.0.0.0:8000
} -ArgumentList $PSScriptRoot

# Wait for server to start
Start-Sleep -Seconds 3

Write-Host "[2/3] Checking Django Server Status..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000" -TimeoutSec 2 -ErrorAction SilentlyContinue
    Write-Host "✓ Django server is running" -ForegroundColor Green
} catch {
    Write-Host "⚠ Server may still be starting..." -ForegroundColor Yellow
}
Write-Host ""

Write-Host "[3/3] Starting Ngrok Tunnel..." -ForegroundColor Yellow
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "TUNNEL ACCESS INFORMATION" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "The ngrok forwarding URL will appear below." -ForegroundColor White
Write-Host "Share that HTTPS URL with remote students." -ForegroundColor Green
Write-Host ""
Write-Host "IMPORTANT NOTES:" -ForegroundColor Yellow
Write-Host "  • Keep this window open to maintain the tunnel"
Write-Host "  • Press CTRL+C to stop both ngrok and Django server"
Write-Host "  • Free ngrok sessions expire after 2 hours"
Write-Host "  • The URL changes each time you restart (unless using paid plan)"
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Start ngrok and capture the process
try {
    # Run ngrok and wait for it
    ngrok http 8000
} finally {
    # Cleanup: Stop Django server when ngrok exits
    Write-Host ""
    Write-Host "Stopping Django server..." -ForegroundColor Yellow
    Stop-Job -Job $djangoJob
    Remove-Job -Job $djangoJob
    Write-Host "✓ Server stopped" -ForegroundColor Green
}
