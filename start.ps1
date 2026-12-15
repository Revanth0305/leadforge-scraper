$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting LeadForge Backend on http://localhost:8000 ..." -ForegroundColor Cyan
$backendJob = Start-Process -FilePath "$root\backend\.venv\Scripts\python.exe" `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--reload", "--port", "8000" `
    -WorkingDirectory "$root\backend" -PassThru

Write-Host "Starting LeadForge Frontend on http://localhost:5173 ..." -ForegroundColor Green
$frontendJob = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory "$root\frontend" -PassThru

Write-Host "Press Ctrl+C or close windows to stop servers." -ForegroundColor Yellow
Wait-Process -Id $backendJob.Id, $frontendJob.Id
