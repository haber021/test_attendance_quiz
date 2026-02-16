# Django Server Helper with Auto-Refresh
# This script runs the Django development server with smooth terminal output

param(
    [string]$Host = "0.0.0.0",
    [string]$Port = "8000",
    [switch]$ClearLog = $false
)

# Color functions
function Write-ColorOutput {
    param(
        [string]$Message,
        [string]$Color = "White"
    )
    Write-Host $Message -ForegroundColor $Color
}

function Show-Banner {
    Clear-Host
    Write-ColorOutput "╔════════════════════════════════════════════════════════════╗" "Cyan"
    Write-ColorOutput "║         Django Development Server Helper                  ║" "Cyan"
    Write-ColorOutput "║         Auto-Refresh & Smooth Data Processing             ║" "Cyan"
    Write-ColorOutput "╚════════════════════════════════════════════════════════════╝" "Cyan"
    Write-Host ""
    Write-ColorOutput "Server Address: http://$Host`:$Port" "Green"
    Write-ColorOutput "Time Started: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" "Yellow"
    Write-Host ""
    Write-ColorOutput "Press Ctrl+C to stop the server" "Gray"
    Write-Host ""
    Write-ColorOutput "════════════════════════════════════════════════════════════" "DarkGray"
    Write-Host ""
}

# Check if virtual environment is activated
if (-not $env:VIRTUAL_ENV) {
    Write-ColorOutput "⚠ Virtual environment not activated. Activating..." "Yellow"
    & "D:\System-Flow_advance_test\.venv\Scripts\Activate.ps1"
    if ($LASTEXITCODE -ne 0) {
        Write-ColorOutput "✗ Failed to activate virtual environment!" "Red"
        exit 1
    }
    Write-ColorOutput "✓ Virtual environment activated" "Green"
    Start-Sleep -Seconds 1
}

# Display banner
Show-Banner

# Optional: Clear old log files
if ($ClearLog) {
    Write-ColorOutput "Clearing old logs..." "Yellow"
    if (Test-Path "logs\*.log") {
        Remove-Item "logs\*.log" -Force
        Write-ColorOutput "✓ Logs cleared" "Green"
    }
}

# Check for migrations
Write-ColorOutput "Checking for pending migrations..." "Cyan"
$migrationCheck = python manage.py showmigrations --plan | Select-String "\[ \]"
if ($migrationCheck) {
    Write-ColorOutput "⚠ Pending migrations detected. Run 'python manage.py migrate' first." "Yellow"
    $response = Read-Host "Do you want to apply migrations now? (Y/N)"
    if ($response -eq "Y" -or $response -eq "y") {
        Write-ColorOutput "Applying migrations..." "Cyan"
        python manage.py migrate
        Write-ColorOutput "✓ Migrations applied" "Green"
        Start-Sleep -Seconds 1
    }
}

Write-Host ""
Write-ColorOutput "Starting Django development server..." "Green"
Write-ColorOutput "════════════════════════════════════════════════════════════" "DarkGray"
Write-Host ""

# Run the server with enhanced output
try {
    # Use --noreload flag and handle reload manually for cleaner output
    $env:PYTHONUNBUFFERED = "1"
    python manage.py runserver "$Host`:$Port" --nothreading
}
catch {
    Write-ColorOutput "`n✗ Server stopped with error: $_" "Red"
}
finally {
    Write-Host ""
    Write-ColorOutput "════════════════════════════════════════════════════════════" "DarkGray"
    Write-ColorOutput "Server stopped at $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" "Yellow"
}
