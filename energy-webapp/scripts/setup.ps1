# setup.ps1: create venv, install, export assets, collectstatic
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

Write-Host "Setting up Python virtual environment in $ProjectDir\venv..."
if (-not (Test-Path "venv")) {
    python -m venv venv
}

Write-Host "Installing requirements..."
.\venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt

Write-Host "Exporting assets from energy-prediction-ml..."
.\venv\Scripts\python.exe tools\export_assets.py

Write-Host "Collecting static files..."
.\venv\Scripts\python.exe manage.py collectstatic --noinput

Write-Host "Setup completed successfully."
