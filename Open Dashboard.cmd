@echo off
rem Opens the 2D Agent Team dashboard. Keep this file ASCII-only:
rem cmd.exe reads it in the console code page, so Chinese text here breaks lines into commands.
rem All Chinese messages come from Python, or from Dashboard\messages\*.txt (UTF-8) via PowerShell.
setlocal
cd /d "%~dp0"
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>nul
if errorlevel 1 goto nopython
python "Dashboard\app.py"
if errorlevel 1 pause
exit /b

:nopython
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-Content -LiteralPath 'Dashboard\messages\python-missing.txt' -Encoding UTF8 | ForEach-Object { Write-Host $_ }" 2>nul
if errorlevel 1 echo Python was not found. Install Installers\python-3.11.9-amd64.exe and tick "Add python.exe to PATH", then run this file again.
echo.
pause
exit /b 1
