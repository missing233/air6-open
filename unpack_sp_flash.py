#!/usr/bin/env python3
"""
SoftBank Air6 — 原版 OpenWrt 23.05.5 (20261109) 满血解锁版 (作者 ID: macyoe | 官方 QQ 群: 1137666723)
一键从本仓库解压生成【联发科官方 SP Flash Tool V6 标准线刷包】目录 (SP_Flash_Package/)

用法 (Windows / macOS / Linux 零第三方依赖，仅需 Python 3 标准库):
    python air6-open/unpack_sp_flash.py
生成后打开 SP Flash Tool V6 (flash_tool.exe) -> Download-XML 选择:
    air6-open/SP_Flash_Package/download_agent/flash.xml
模式保持默认【Download Only】-> 点击【Download】-> 用 USB-A 双公头数据线连接背面 USB-A 口，
顶住底部 RESET 小孔插 12V 电源 3 秒松开即可一步刷完（无任何加密锁，SSH 与全端口默认开放）！
"""

import shutil
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO_DIR))
import flash  # noqa: E402


def main() -> None:
    flash.print_banner()
    flash.verify_local_repo_checksums()

    out_dir = REPO_DIR / "SP_Flash_Package"
    da_dir = out_dir / "download_agent"
    shutil.rmtree(out_dir, ignore_errors=True)
    da_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n[生成 SP 线刷包] 正在解压 原版 OpenWrt 23.05.5 满血版双槽位线刷镜像至: {out_dir} ...")
    img_map = [
        ("misc.bin",          "images/misc.img.gz"),
        ("mcf1.img",          "images/mcf1.img.gz"),
        ("mcf2.img",          "images/mcf2.img.gz"),
        ("connsys_gnss.img",  "images/connsys_gnss.img.gz"),
        ("md1img_a.img",      "images/md1img.img.gz"),
        ("md1dsp_a.img",      "images/md1dsp.img.gz"),
        ("md1img_b.img",      "images/md1img_b.img.gz"),
        ("md1dsp_b.img",      "images/md1dsp_b.img.gz"),
        ("spmfw.img",         "images/spmfw.img.gz"),
        ("pi_img.img",        "images/pi_img.img.gz"),
        ("dpm.img",           "images/dpm.img.gz"),
        ("medmcu.img",        "images/medmcu.img.gz"),
        ("sspm.img",          "images/sspm.img.gz"),
        ("mcupm.img",         "images/mcupm.img.gz"),
        ("lk.img",            "images/lk.img.gz"),
        ("tee.img",           "images/tee.img.gz"),
        ("boot.img",          "images/boot.img.gz"),
        ("rootfs.img",        "images/rootfs.img.gz"),
        ("qraw.img",          "images/qraw.img.gz"),
        ("userdata_init.img", "tools/spft/userdata_init.img.gz"),
    ]
    for dst_name, rel_gz in img_map:
        dst_p = out_dir / dst_name
        flash.extract_gzip_or_parts(rel_gz, dst_p)
        print(f"  [OK] {dst_name:18s} ({dst_p.stat().st_size / 1048576:6.2f} MiB)")

    shutil.copy2(REPO_DIR / "tools" / "brom" / "DA_BR_patched.bin", da_dir / "DA_BR.bin")
    shutil.copy2(REPO_DIR / "tools" / "brom" / "preloader.bin", out_dir / "preloader.bin")
    shutil.copy2(REPO_DIR / "tools" / "spft" / "flash.xml", da_dir / "flash.xml")
    shutil.copy2(REPO_DIR / "tools" / "spft" / "flash.xsd", da_dir / "flash.xsd")
    shutil.copy2(REPO_DIR / "tools" / "spft" / "MT6990_AirOS_scatter.xml", out_dir / "MT6990_AirOS_scatter.xml")
    if (REPO_DIR / "FLASH_GUIDE.md").exists():
        shutil.copy2(REPO_DIR / "FLASH_GUIDE.md", out_dir / "SP刷机教程_README.md")

    print("\n====================================================================")
    print(" [完成] SP Flash Tool V6 标准线刷包已生成！(作者 ID: macyoe | QQ群: 1137666723)")
    print(f"  - 引导配置文件: {da_dir / 'flash.xml'}")
    print("  - 操作步骤:")
    print("    1. 打开联发科 SP Flash Tool V6 (flash_tool.exe)")
    print("    2. 点击 Download-XML 右侧 Choose 选择上方 download_agent/flash.xml")
    print("    3. 保持默认【Download Only】(切勿选 Format All!)，点击顶部【Download】")
    print("    4. 拔掉电源线与 USB-A 线等 5 秒 -> 插好背面 USB-A 双公头线 -> 顶住底部 RESET 插电 3 秒松开")
    print("    5. 进度条走完弹出绿色对勾后拔掉 USB-A 线重启，直进 http://192.168.1.100 (SSH :22 等全端口开放)！")
    print("====================================================================")


if __name__ == "__main__":
    main()
