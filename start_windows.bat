@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

python -V >nul 2>&1
if not errorlevel 1 (
    python flash.py --interactive
    goto :finish
)

py -3 -V >nul 2>&1
if not errorlevel 1 (
    py -3 flash.py --interactive
    goto :finish
)

if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" flash.py --interactive
    goto :finish
)

where winget >nul 2>&1
if not errorlevel 1 (
    echo [INFO] Python 3 not found. Installing Python 3.12 via winget...
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
        "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" flash.py --interactive
        goto :finish
    )
)

echo [ERROR] Python 3 is not installed on this PC.
echo Please download and install Python 3 from https://www.python.org/downloads/
echo Remember to check [Add python.exe to PATH] during installation.

:finish
echo.
pause
