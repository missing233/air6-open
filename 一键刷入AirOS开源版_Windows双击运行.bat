@echo off
chcp 65001 >nul 2>&1
title SoftBank Air6 -> AirOS 满血开源版 一键全自动刷机程序 (macyoe)
cd /d "%~dp0"

echo ====================================================================
echo   SoftBank Air6 — AirOS 满血全量开源版 一键刷机助手 (Windows)
echo   作者 ID: macyoe   ^|   官方交流 QQ 群: 1137666723
echo   无任何机型拦截 · 自动开启 SSH · 支持 AirOS Pro / QWRT / OP 通刷
echo ====================================================================
echo.

set "PY_CMD="
where python >nul 2>&1
if %errorlevel%==0 (
    python -c "import sys; sys.exit(0 if sys.version_info >= (3,7) else 1)" >nul 2>&1
    if not errorlevel 1 set "PY_CMD=python"
)
if "%PY_CMD%"=="" (
    where py >nul 2>&1
    if not errorlevel 1 (
        py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,7) else 1)" >nul 2>&1
        if not errorlevel 1 set "PY_CMD=py -3"
    )
)

if "%PY_CMD%"=="" (
    echo [提示] 未检测到 Python 3 运行环境，正在尝试调用 Windows 官方 winget 自动安装 Python 3.12 ...
    where winget >nul 2>&1
    if not errorlevel 1 (
        winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
        set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts;%ProgramFiles%\Python312;%PATH%"
        where python >nul 2>&1 && set "PY_CMD=python"
    )
)

if "%PY_CMD%"=="" (
    echo [错误] 电脑尚未安装 Python 3！
    echo 请先访问 https://www.python.org/downloads/ 下载安装 Python 3 ^(勾选 Add Python to PATH^)，然后再双击本脚本。
    echo.
    pause
    exit /b 1
)

echo 请选择刷机模式（直接按回车默认选 1）：
echo   [1] 网线 / USB 一键全自动直刷（推荐：已刷 AirOS Pro / QWRT / OpenWrt 的机器，自动破封开 SSH 通刷）
echo   [2] 生成联发科 SP Flash Tool V6 标准线刷包（适用于日版软银原厂未改机 / 变砖救砖）
echo.
set /p "MODE_SEL=请输入数字 [1/2] (默认 1): "
if "%MODE_SEL%"=="" set "MODE_SEL=1"

if "%MODE_SEL%"=="2" (
    echo.
    %PY_CMD% unpack_sp_flash.py
    echo.
    pause
    exit /b %errorlevel%
)

echo.
echo [提示] 建议先断开电脑 Wi-Fi（避免与家里光猫 192.168.1.100 冲突），仅用网线连接 Air6 的 LAN 口（或连接背面 USB-A 口）。
echo.
%PY_CMD% flash.py -y
echo.
if errorlevel 1 (
    echo [提示] 刷机未完成，请对照上方提示检查连接后重新双击运行。
) else (
    echo [完成] 全流程执行完毕！浏览器可打开 http://192.168.1.100/ ^(SSH 端口 22 免密 root 已默认开启^)。
)
echo.
pause
