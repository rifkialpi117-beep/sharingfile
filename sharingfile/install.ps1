# File-Sharing-Man - instalasi Windows (PowerShell)
# Jalankan: .\install.ps1

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

function Find-Python311 {
    $candidates = @(
        (Get-Command py -ErrorAction SilentlyContinue),
        (Get-Command python -ErrorAction SilentlyContinue),
        (Get-Command python3 -ErrorAction SilentlyContinue)
    ) | Where-Object { $_ }

    foreach ($cmd in $candidates) {
        try {
            $ver = & $cmd.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>$null
            if ($ver -eq "3.11") { return $cmd.Source }
        } catch {}
    }

    try {
        $py311 = & py -3.11 -c "import sys; print(sys.executable)" 2>$null
        if ($py311) { return $py311.Trim() }
    } catch {}

    return $null
}

Write-Host "=== File-Sharing-Man | Instalasi Windows ===" -ForegroundColor Cyan

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: Git belum terpasang. Install dari https://git-scm.com lalu jalankan ulang." -ForegroundColor Red
    exit 1
}

$PythonExe = Find-Python311
if (-not $PythonExe) {
    Write-Host "ERROR: Python 3.11 tidak ditemukan." -ForegroundColor Red
    Write-Host "Install Python 3.11 dari https://www.python.org/downloads/ (centang 'Add to PATH')."
    exit 1
}
Write-Host "Python: $PythonExe"

$VenvPath = Join-Path $ProjectRoot ".venv"
if (-not (Test-Path $VenvPath)) {
    Write-Host "Membuat virtual environment..." -ForegroundColor Yellow
    & $PythonExe -m venv $VenvPath
}

$VenvPython = Join-Path $VenvPath "Scripts\python.exe"
$VenvPip = Join-Path $VenvPath "Scripts\pip.exe"

Write-Host "Mengupgrade pip..." -ForegroundColor Yellow
& $VenvPython -m pip install --upgrade pip wheel setuptools

Write-Host "Menginstall dependensi (bisa beberapa menit)..." -ForegroundColor Yellow
& $VenvPip install -r requirements.txt

$ConfigPath = Join-Path $ProjectRoot "config.env"
$SamplePath = Join-Path $ProjectRoot "sample_config.env"
if (-not (Test-Path $ConfigPath)) {
    Copy-Item $SamplePath $ConfigPath
    Write-Host "config.env dibuat dari sample_config.env" -ForegroundColor Green
} else {
    Write-Host "config.env sudah ada, dilewati." -ForegroundColor Green
}

Write-Host ""
Write-Host "=== Instalasi selesai ===" -ForegroundColor Green
Write-Host "1. Edit config.env (APP_ID, API_HASH, TG_BOT_TOKEN, CHANNEL_ID, DATABASE_URL, dll.)"
Write-Host "2. Jalankan bot: .\run.ps1"
Write-Host ""
