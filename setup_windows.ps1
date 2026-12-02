<#
.SYNOPSIS
    LimeOBS Windows başlatıcısı.
.DESCRIPTION
    Önce taşınabilir paketi açar. Kaynak kod kullanılıyorsa Python 3.10+ ile
    projeye özel bir sanal ortam kurar ve PySide6 uygulamasını başlatır.
#>

$ErrorActionPreference = "Stop"
$OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host " LimeOBS Windows Başlatıcısı" -ForegroundColor Green
Write-Host "======================================================================" -ForegroundColor Cyan

$exePaths = @(
    (Join-Path $PSScriptRoot "dist\LimeOBS\LimeOBS.exe"),
    (Join-Path $PSScriptRoot "LimeOBS\LimeOBS.exe"),
    (Join-Path $PSScriptRoot "LimeOBS.exe")
)
foreach ($exe in $exePaths) {
    if (Test-Path $exe) {
        Write-Host "[OK] Taşınabilir LimeOBS bulundu, başlatılıyor." -ForegroundColor Green
        Start-Process -FilePath $exe -WorkingDirectory (Split-Path -Parent $exe)
        exit 0
    }
}

if (-not (Test-Path (Join-Path $PSScriptRoot "limeobs_qt\main.py"))) {
    throw "limeobs_qt\main.py bulunamadı. Arşivi eksiksiz çıkardığınızdan emin olun."
}

if (Get-Command py -ErrorAction SilentlyContinue) {
    $python = "py"
    $pythonArgs = @("-3")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $python = "python"
    $pythonArgs = @()
} else {
    throw "Python bulunamadı. Python 3.10 veya üstünü https://python.org adresinden kurun."
}

& $python @pythonArgs -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"
if ($LASTEXITCODE -ne 0) {
    throw "LimeOBS için Python 3.10 veya üstü gerekli."
}

$venv = Join-Path $PSScriptRoot ".venv-windows"
$venvPython = Join-Path $venv "Scripts\python.exe"
$venvPythonw = Join-Path $venv "Scripts\pythonw.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "[1/3] Sanal ortam oluşturuluyor..."
    & $python @pythonArgs -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "Sanal ortam oluşturulamadı." }
}

$requirements = Join-Path $PSScriptRoot "requirements.txt"
$stamp = Join-Path $venv ".requirements.sha256"
$requirementsHash = (Get-FileHash $requirements -Algorithm SHA256).Hash
$installedHash = if (Test-Path $stamp) { (Get-Content $stamp -Raw).Trim() } else { "" }
if ($installedHash -ne $requirementsHash) {
    Write-Host "[2/3] Bağımlılıklar kuruluyor..."
    & $venvPython -m pip install --disable-pip-version-check -r $requirements
    if ($LASTEXITCODE -ne 0) { throw "Python bağımlılıkları kurulamadı." }
    Set-Content -Path $stamp -Value $requirementsHash -Encoding ASCII
} else {
    Write-Host "[2/3] Bağımlılıklar güncel."
}

Write-Host "[3/3] LimeOBS başlatılıyor..." -ForegroundColor Green
$main = Join-Path $PSScriptRoot "limeobs_qt\main.py"
Start-Process -FilePath $venvPythonw `
    -ArgumentList @("`"$main`"") `
    -WorkingDirectory $PSScriptRoot
