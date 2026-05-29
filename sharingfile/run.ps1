# File-Sharing-Man - jalankan bot di Windows
# Jalankan: .\run.ps1

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$ConfigPath = Join-Path $ProjectRoot "config.env"

if (-not (Test-Path $VenvPython)) {
    Write-Host "Virtual environment belum ada. Jalankan dulu: .\install.ps1" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $ConfigPath)) {
    Write-Host "config.env belum ada. Jalankan: .\install.ps1" -ForegroundColor Red
    exit 1
}

# Hentikan instance bot lama (supaya kode baru ter-load)
Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match 'main\.py' -and $_.CommandLine -match [regex]::Escape($ProjectRoot) } |
    ForEach-Object {
        Write-Host "Menghentikan bot lama (PID $($_.ProcessId))..." -ForegroundColor Yellow
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    }

Start-Sleep -Seconds 1
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()
Write-Host "Menjalankan bot (kode terbaru)..." -ForegroundColor Cyan
& $VenvPython main.py
