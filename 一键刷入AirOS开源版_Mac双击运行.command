#!/bin/sh
cd "$(dirname "$0")" || exit 1
clear
echo "===================================================================="
echo "  SoftBank Air6 — AirOS 满血全量开源版 一键刷机助手 (macOS / Linux)"
echo "  作者 ID: macyoe   |   官方交流 QQ 群: 1137666723"
echo "  无任何机型拦截 · 自动开启 SSH · 支持 AirOS Pro / QWRT / OP / 原厂通刷"
echo "===================================================================="
echo ""
echo "请选择刷机模式（直接按回车默认选 1）："
echo "  [1] 网线 / USB 一键全自动直刷（适用于 AirOS Pro / QWRT / OpenWrt 机器）"
echo "  [2] 原厂未改机 USB BROM 引导 + 全自动刷入（适用于日版软银原厂未改机）"
echo "  [3] 生成 SP Flash Tool V6 标准线刷包目录 (SP_Flash_Package/)"
echo ""
printf "请输入数字 [1/2/3] (默认 1): "
read -r MODE_SEL
[ -z "$MODE_SEL" ] && MODE_SEL="1"

if [ "$MODE_SEL" = "3" ]; then
    python3 ./unpack_sp_flash.py
elif [ "$MODE_SEL" = "2" ]; then
    python3 ./flash.py --brom -y
else
    python3 ./flash.py -y
fi

echo ""
printf "按回车键关闭窗口..."
read -r _
