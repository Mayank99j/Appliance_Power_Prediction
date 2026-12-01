# stop.ps1: stop using PID file, fallback: free the port
$ErrorActionPreference = "SilentlyContinue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

$PidFile = Join-Path $ProjectDir "server.pid"
$Port = 8000

if (Test-Path $PidFile) {
    $pidToKill = Get-Content $PidFile -ErrorAction SilentlyContinue
    if ($pidToKill) {
        Write-Host "Stopping server PID $pidToKill from PID file..."
        Stop-Process -Id ([int]$pidToKill) -Force -ErrorAction SilentlyContinue
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
}

# Fallback: check if port 8000 is still occupied and kill the owning process
$connections = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
foreach ($conn in $connections) {
    if ($conn.OwningProcess -and $conn.OwningProcess -gt 0) {
        Write-Host "Freeing port $Port by stopping process $($conn.OwningProcess)..."
        Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "Server stopped and port $Port is free."
