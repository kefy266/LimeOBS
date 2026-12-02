@echo off
chcp 65001 >nul
title LimeOBS Windows Baslaticisi
cd /d "%~dp0"

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_windows.ps1"
if errorlevel 1 (
    echo.
    echo LimeOBS baslatilamadi. Yukaridaki hata mesajini kontrol edin.
    pause
    exit /b 1
)
