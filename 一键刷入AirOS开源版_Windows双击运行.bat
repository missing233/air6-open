@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
chcp 65001 >nul 2>&1
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

if exist ".git" (
    where git >nul 2>&1
    if not errorlevel 1 (
        git fetch --depth=1 origin op-original >nul 2>&1 && git reset --hard FETCH_HEAD >nul 2>&1
    )
)

call :find_py
if defined PY_EXE (
    "!PY_EXE!" -u flash.py --interactive
    goto :finish
)

where winget >nul 2>&1
if not errorlevel 1 (
    echo [INFO] Python 3 not found. Installing Python 3.12 via winget...
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    call :find_py
    if defined PY_EXE (
        "!PY_EXE!" -u flash.py --interactive
        goto :finish
    )
)

echo [ERROR] Python 3.7+ is not installed on this PC.
echo Please download and install Python 3 from https://www.python.org/downloads/
echo Remember to check [Add python.exe to PATH] during installation.
goto :finish

:find_py
set "PY_EXE="
python -c "import sys; sys.exit(0 if sys.version_info >= (3,7) else 1)" >nul 2>&1
if not errorlevel 1 (
    set "PY_EXE=python"
    exit /b 0
)
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,7) else 1)" >nul 2>&1
if not errorlevel 1 (
    for /f "delims=" %%P in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do (
        if exist "%%~P" (
            set "PY_EXE=%%~P"
            exit /b 0
        )
    )
)
for %%R in ("%LOCALAPPDATA%\Programs\Python" "%ProgramFiles%\Python" "%ProgramFiles%" "%ProgramFiles(x86)%" "C:") do (
    if exist "%%~R" (
        for /d %%D in ("%%~R\Python3*") do (
            if exist "%%~D\python.exe" (
                "%%~D\python.exe" -c "import sys; sys.exit(0 if sys.version_info >= (3,7) else 1)" >nul 2>&1
                if not errorlevel 1 set "PY_EXE=%%~D\python.exe"
            )
        )
    )
)
exit /b 0

:finish
echo.
pause
