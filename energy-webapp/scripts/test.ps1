# test.ps1: run the full test suite
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

Write-Host "Running full test suite via Django test runner..."
.\venv\Scripts\python.exe manage.py test predictor.tests --verbosity 2
if ($LASTEXITCODE -ne 0) {
    Write-Error "Django test suite failed!"
}

Write-Host "Running pytest..."
.\venv\Scripts\pytest.exe predictor\tests
if ($LASTEXITCODE -ne 0) {
    Write-Error "pytest failed!"
}

Write-Host "All tests passed successfully!"
