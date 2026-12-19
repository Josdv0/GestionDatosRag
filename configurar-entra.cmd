@echo off
setlocal
cd /d "%~dp0"

where powershell.exe >nul 2>nul
if errorlevel 1 (
    echo No se encontro PowerShell.
    pause
    exit /b 1
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0configurar-entra.ps1" %*
set "exitCode=%errorlevel%"

if not "%exitCode%"=="0" (
    pause
)
exit /b %exitCode%
