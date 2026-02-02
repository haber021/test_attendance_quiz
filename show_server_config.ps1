# Display Current Server Configuration
# Shows all available access points for the Django server

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "DJANGO SERVER CONFIGURATION" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if virtual environment is activated
if ($env:VIRTUAL_ENV) {
    Write-Host "[✓] Virtual Environment: Activated" -ForegroundColor Green
    Write-Host "    Path: $env:VIRTUAL_ENV" -ForegroundColor Gray
} else {
    Write-Host "[!] Virtual Environment: Not Activated" -ForegroundColor Yellow
    Write-Host "    Activate with: .venv\Scripts\Activate.ps1" -ForegroundColor Gray
}
Write-Host ""

# Get local IP address
$localIP = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.InterfaceAlias -notlike "*Loopback*" -and 
    $_.IPAddress -notlike "169.254.*"
} | Select-Object -First 1).IPAddress

Write-Host "Network Information:" -ForegroundColor Cyan
Write-Host "-------------------" -ForegroundColor Cyan
Write-Host "Local IP Address: " -NoNewline
if ($localIP) {
    Write-Host $localIP -ForegroundColor Green
} else {
    Write-Host "Not detected" -ForegroundColor Red
}
Write-Host ""

Write-Host "Available Access Points:" -ForegroundColor Cyan
Write-Host "------------------------" -ForegroundColor Cyan
Write-Host ""

Write-Host "1. Local Access (This Computer)" -ForegroundColor Yellow
Write-Host "   http://localhost:8000" -ForegroundColor White
Write-Host "   http://127.0.0.1:8000" -ForegroundColor White
Write-Host ""

if ($localIP) {
    Write-Host "2. Network Access (Same WiFi/LAN)" -ForegroundColor Yellow
    Write-Host "   http://$localIP:8000" -ForegroundColor White
    Write-Host ""
}

Write-Host "3. Internet Tunnel Access" -ForegroundColor Yellow
Write-Host "   Setup required - see options below" -ForegroundColor Gray
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "CSRF TRUSTED ORIGINS (Configured)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "The following origins are trusted:" -ForegroundColor White
Write-Host "  • http://localhost:8000" -ForegroundColor Green
Write-Host "  • http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "  • http://0.0.0.0:8000" -ForegroundColor Green
Write-Host "  • http://attendance-monitor.local:8000" -ForegroundColor Green

if ($localIP) {
    Write-Host "  • http://$localIP:8000" -ForegroundColor Green
    Write-Host "  • https://$localIP:8000" -ForegroundColor Green
}

Write-Host ""
Write-Host "Additional origins can be added via environment variable:" -ForegroundColor Gray
Write-Host "  `$env:CSRF_TRUSTED_ORIGINS='https://xxx.ngrok.io,https://yyy.com'" -ForegroundColor Gray
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "TUNNEL OPTIONS" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if ngrok is installed
if (Get-Command ngrok -ErrorAction SilentlyContinue) {
    Write-Host "[✓] Ngrok: Installed" -ForegroundColor Green
    $ngrokVersion = (ngrok version) 2>$null
    if ($ngrokVersion) {
        Write-Host "    Version: $ngrokVersion" -ForegroundColor Gray
    }
    Write-Host "    Start with: .\setup_ngrok_tunnel.ps1" -ForegroundColor Gray
} else {
    Write-Host "[X] Ngrok: Not Installed" -ForegroundColor Red
    Write-Host "    Install: choco install ngrok" -ForegroundColor Gray
    Write-Host "    Or download: https://ngrok.com/download" -ForegroundColor Gray
}
Write-Host ""

# Check if cloudflared is installed
if (Get-Command cloudflared -ErrorAction SilentlyContinue) {
    Write-Host "[✓] Cloudflare Tunnel: Installed" -ForegroundColor Green
    Write-Host "    Start with: cloudflared tunnel --url http://localhost:8000" -ForegroundColor Gray
} else {
    Write-Host "[X] Cloudflare Tunnel: Not Installed" -ForegroundColor Yellow
    Write-Host "    Install: https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/" -ForegroundColor Gray
}
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "RECOMMENDED NEXT STEPS" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

if (-not $env:VIRTUAL_ENV) {
    Write-Host "1. Activate virtual environment:" -ForegroundColor Yellow
    Write-Host "   .\.venv\Scripts\Activate.ps1" -ForegroundColor White
    Write-Host ""
}

Write-Host "Choose your access method:" -ForegroundColor Yellow
Write-Host ""
Write-Host "  For classroom (same WiFi):" -ForegroundColor White
Write-Host "    .\run_server_enhanced.bat" -ForegroundColor Cyan
Write-Host ""
Write-Host "  For remote students (internet):" -ForegroundColor White
Write-Host "    .\setup_ngrok_tunnel.ps1" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Interactive menu:" -ForegroundColor White
Write-Host "    .\start_server.ps1" -ForegroundColor Cyan
Write-Host ""

Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
