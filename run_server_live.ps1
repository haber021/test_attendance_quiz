# Live Django Server with Real-time Monitoring
# Monitors server activity and refreshes display

param(
    [string]$Port = "8000",
    [int]$RefreshInterval = 5
)

$Host.UI.RawUI.WindowTitle = "Django Live Server Monitor"

function Show-ServerStatus {
    param($StartTime, $RequestCount)
    
    Clear-Host
    $uptime = (Get-Date) - $StartTime
    
    Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
    Write-Host "║            Django Server - Live Monitor                   ║" -ForegroundColor Cyan
    Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "  Server URL: " -NoNewline
    Write-Host "http://localhost:$Port" -ForegroundColor Green
    Write-Host "  Status: " -NoNewline
    Write-Host "RUNNING" -ForegroundColor Green
    Write-Host "  Uptime: " -NoNewline
    Write-Host "$($uptime.Hours)h $($uptime.Minutes)m $($uptime.Seconds)s" -ForegroundColor Yellow
    Write-Host "  Current Time: " -NoNewline
    Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor White
    Write-Host ""
    Write-Host "════════════════════════════════════════════════════════════" -ForegroundColor DarkGray
    Write-Host ""
    Write-Host "Recent Activity:" -ForegroundColor Cyan
    Write-Host ""
}

# Activate virtual environment if needed
if (-not $env:VIRTUAL_ENV) {
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    & ".venv\Scripts\Activate.ps1"
}

# Start the server in background job
Write-Host "Starting Django server..." -ForegroundColor Green
$serverJob = Start-Job -ScriptBlock {
    param($port)
    $env:PYTHONUNBUFFERED = "1"
    Set-Location "D:\System-Flow_advance_test"
    & ".venv\Scripts\python.exe" manage.py runserver "0.0.0.0:$port"
} -ArgumentList $Port

$startTime = Get-Date
$requestCount = 0

Write-Host "Server starting... Please wait" -ForegroundColor Yellow
Start-Sleep -Seconds 3

try {
    while ($true) {
        # Get recent job output
        $output = Receive-Job -Job $serverJob -Keep
        
        # Display status
        Show-ServerStatus -StartTime $startTime -RequestCount $requestCount
        
        # Show last 10 lines of output
        if ($output) {
            $output | Select-Object -Last 10 | ForEach-Object {
                $line = $_
                if ($line -match "GET|POST|PUT|DELETE") {
                    Write-Host "  $line" -ForegroundColor Green
                    $requestCount++
                } elseif ($line -match "ERROR|Error|error") {
                    Write-Host "  $line" -ForegroundColor Red
                } elseif ($line -match "WARNING|Warning") {
                    Write-Host "  $line" -ForegroundColor Yellow
                } else {
                    Write-Host "  $line" -ForegroundColor Gray
                }
            }
        }
        
        Write-Host ""
        Write-Host "Press Ctrl+C to stop | Auto-refresh: $RefreshInterval seconds" -ForegroundColor DarkGray
        
        Start-Sleep -Seconds $RefreshInterval
    }
}
finally {
    Write-Host "`n`nStopping server..." -ForegroundColor Yellow
    Stop-Job -Job $serverJob
    Remove-Job -Job $serverJob -Force
    Write-Host "Server stopped." -ForegroundColor Red
}
