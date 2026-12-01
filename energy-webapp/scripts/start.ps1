# start.ps1: start server in background, write PID file, wait for /api/health/
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

$PidFile = Join-Path $ProjectDir "server.pid"
$Port = 8000
$HealthUrl = "http://127.0.0.1:$Port/api/health/"

# Check if port is already in use
$existing = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "Port $Port is already in use. Attempting to stop previous instance..."
    & "$ScriptDir\stop.ps1"
    Start-Sleep -Seconds 2
}

Write-Host "Starting server via waitress-serve on port $Port..."
$proc = Start-Process -FilePath ".\venv\Scripts\waitress-serve.exe" `
    -ArgumentList "--listen=127.0.0.1:$Port", "webapp.wsgi:application" `
    -PassThru -NoNewWindow

$proc.Id | Out-File -FilePath $PidFile -Encoding ascii
Write-Host "Server started with PID $($proc.Id). Waiting for health check..."

$healthy = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        $resp = Invoke-RestMethod -Uri $HealthUrl -TimeoutSec 2 -ErrorAction Stop
        if ($resp.ok -eq $true) {
            $healthy = $true
            break
        }
    } catch {
        # continue waiting
    }
}

if ($healthy) {
    Write-Host "Server is UP and healthy at $HealthUrl"
} else {
    Write-Error "Server failed to respond healthy at $HealthUrl within 30 seconds."
}
