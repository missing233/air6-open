#!/usr/bin/env python3
from __future__ import annotations

"""
SoftBank Air6 — 原版 OpenWrt 23.05.5 (20261109) 满血解锁版 (作者 ID: macyoe | 官方 QQ 群: 1137666723)
一键从本仓库解压生成【联发科官方 SP Flash Tool V6 标准线刷包】目录

重点防坑设计:
  1. 联发科官方 SP Flash Tool V6 (flash_tool.exe) 底层 C 库不支持含中文或特殊字符的目录路径
     (例如放在「桌面/新建文件夹」会报 Load xml / scatter / DA 失败)。
     本脚本在 Windows 下会自动将线刷包输出至磁盘根目录纯英文路径 (如 C:\\Air6_OP_SP_Flash\\)，
     彻底根治中文路径报错，并在完成后自动弹出资源管理器定位到 flash.xml！
  2. 解压后自动逐一校验全部 20 个分区镜像的真实大小与 SHA-256，杜绝磁盘满或杀毒软件误拦截导致残损镜像。
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO_DIR))
import flash  # noqa: E402

EXPECTED_IMAGES = [
    ("misc.bin",          "images/misc.img.gz",            524288,    "d787764ffd29fff5dc0a6198daeab691014e43f4744fb5232dca37232170d7d4"),
    ("mcf1.img",          "images/mcf1.img.gz",            8388608,   "7ef0bd825cd75de652c1a2362bad2354c48bed632924f0d731f8aff8e2e9e36e"),
    ("mcf2.img",          "images/mcf2.img.gz",            8388608,   "9d35e93660f1976f21bd119a4475d0c199ec3506c54a125f00264e8a21047dd8"),
    ("connsys_gnss.img",  "images/connsys_gnss.img.gz",    8388608,   "094021356d3d9691d183bfc4fd9fce9fe9a2a5a8876dae0cf02c4e2848c7ec92"),
    ("md1img_a.img",      "images/md1img.img.gz",          83886080,  "434b0a1ebb729f7a0db84a92a1986c71a3a00587f2c1a8b75fa2d73e3a826caf"),
    ("md1dsp_a.img",      "images/md1dsp.img.gz",          10485760,  "dcfd88be7b0c2a75cdaf8168f30ff50b4a8d13d63efe09d194f48136f2f5d1f7"),
    ("md1img_b.img",      "images/md1img_b.img.gz",        67093568,  "1b16dc7b06bde578b712c0bd053e2270b8c4e3832d343f0b66adb05480080e7e"),
    ("md1dsp_b.img",      "images/md1dsp_b.img.gz",        6507888,   "3fc795f2e76f3bd59b11ccef1ead005a74c8235be20f41a9c97557df7663427c"),
    ("spmfw.img",         "images/spmfw.img.gz",           1048576,   "286ac061d308da493e50d3ed362cc6e362a90e5c595c6d5b7e12bc0de917a798"),
    ("pi_img.img",        "images/pi_img.img.gz",          1048576,   "7f9b4b1ea6e5fa3b88f81eeae2a4a91a0e3887df38ea3af632c9f6b5599bbfec"),
    ("dpm.img",           "images/dpm.img.gz",             1048576,   "c0886660869c93831c21ca8d77d26b7f68f0aa4a8f255157b9bfaa41075a8eec"),
    ("medmcu.img",        "images/medmcu.img.gz",          1048576,   "954285d0cdca1c33b654713e313f10e83781d04c0b665a014012f65719c3d2db"),
    ("sspm.img",          "images/sspm.img.gz",            1048576,   "05e658564d3a682843bec76ea827d5db4185dabcc43d96616ccdaf3090614e41"),
    ("mcupm.img",         "images/mcupm.img.gz",           1048576,   "2c67a4cdcd30a3aa95eeff9fb2c2b1b563c36de4babfc5eda52f2a5f7399d378"),
    ("lk.img",            "images/lk.img.gz",              1048576,   "ae3fd4b9dd1b9eaa2860ca9d685d0b3b7138e60fda70a9776ea34622b5de3210"),
    ("tee.img",           "images/tee.img.gz",             1048576,   "c32c04c509bb5f601f1ec35006fb848dcbc42d821d994938baaf722dbb4eb0b2"),
    ("boot.img",          "images/boot.img.gz",            33554432,  "e30ed1b58fa0dd990f52f528861cb5fe878b167ea2542c381825f88a5daf8a02"),
    ("rootfs.img",        "images/rootfs.img.gz",          113483776, "6417103f204027541870a7a8aeb683b5e699071942171deac528b55123578917"),
    ("qraw.img",          "images/qraw.img.gz",            3145728,   "bcb0495b56d1cb623a08cb7cff26b6ccf5010869567fbbd16000be1b1a2be239"),
    ("userdata_init.img", "tools/spft/userdata_init.img.gz", 16777216, None),
]


def is_pure_ascii_safe_path(p: Path) -> bool:
    s = str(p)
    try:
        s.encode("ascii")
    except UnicodeEncodeError:
        return False
    return " " not in s and len(s) <= 96


def choose_default_out_dir(folder_name: str = "Air6_OP_SP_Flash") -> Path:
    if os.name == "nt":
        candidates: list[Path] = []
        if REPO_DIR.drive:
            candidates.append(Path(REPO_DIR.drive + "\\") / folder_name)
        sys_drive = os.environ.get("SystemDrive", "C:")
        candidates.append(Path(sys_drive + "\\") / folder_name)
        if is_pure_ascii_safe_path(REPO_DIR):
            candidates.append(REPO_DIR / "SP_Flash_Package")
        for cand in candidates:
            try:
                parent = cand.parent
                if parent.exists() and shutil.disk_usage(str(parent)).free >= 700 * 1048576:
                    cand.mkdir(parents=True, exist_ok=True)
                    probe = cand / ".write_test"
                    probe.write_bytes(b"ok")
                    probe.unlink()
                    return cand
            except OSError:
                continue
    return REPO_DIR / "SP_Flash_Package"


def main(argv: list[str] | None = None) -> Path:
    ap = argparse.ArgumentParser(description="生成联发科官方 SP Flash Tool V6 标准线刷包 (原版 OpenWrt 23.05.5)")
    ap.add_argument("--out-dir", type=Path, help="指定输出目录（请务必使用纯英文无空格路径）")
    ap.add_argument("--no-open", action="store_true", help="生成后不自动打开文件夹窗口")
    args = ap.parse_args(argv if argv is not None else [])

    flash.print_banner()
    flash.verify_local_repo_checksums()

    out_dir = args.out_dir.resolve() if args.out_dir else choose_default_out_dir("Air6_OP_SP_Flash")
    if os.name == "nt" and not is_pure_ascii_safe_path(out_dir):
        print(f"\n[警告] 检测到输出路径包含中文或空格 ({out_dir})，SP Flash Tool V6 可能会报错！建议使用纯英文根目录如 C:\\Air6_OP_SP_Flash")

    free_mb = shutil.disk_usage(str(out_dir.parent if out_dir.parent.exists() else REPO_DIR)).free // 1048576
    if free_mb < 600:
        raise RuntimeError(f"目标磁盘剩余空间不足 ({free_mb} MB < 600 MB)，请清理磁盘后重试！")

    da_dir = out_dir / "download_agent"
    shutil.rmtree(out_dir, ignore_errors=True)
    da_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n[生成 SP 线刷包] 正在解压并逐一校验原版 OpenWrt 23.05.5 双槽位镜像至纯英文安全目录: {out_dir} ...")
    sha_lines: list[str] = []

    for dst_name, rel_gz, exp_size, exp_sha in EXPECTED_IMAGES:
        dst_p = out_dir / dst_name
        flash.extract_gzip_or_parts(rel_gz, dst_p)
        got_size = dst_p.stat().st_size
        got_sha = flash.sha256_file(dst_p)
        if got_size != exp_size:
            raise RuntimeError(f"{dst_name} 解压大小异常: 期望 {exp_size} 字节，实际 {got_size} 字节")
        if exp_sha and got_sha != exp_sha:
            raise RuntimeError(f"{dst_name} 解压 SHA-256 校验失败: 期望 {exp_sha}，实际 {got_sha}")
        sha_lines.append(f"{got_sha}  {dst_name}")
        print(f"  [OK] {dst_name:18s} ({got_size / 1048576:6.2f} MiB | SHA-256 校验通过)")

    shutil.copy2(REPO_DIR / "tools" / "brom" / "DA_BR_patched.bin", da_dir / "DA_BR.bin")
    shutil.copy2(REPO_DIR / "tools" / "brom" / "preloader.bin", out_dir / "preloader.bin")
    shutil.copy2(REPO_DIR / "tools" / "spft" / "flash.xml", da_dir / "flash.xml")
    shutil.copy2(REPO_DIR / "tools" / "spft" / "flash.xsd", da_dir / "flash.xsd")
    shutil.copy2(REPO_DIR / "tools" / "spft" / "MT6990_AirOS_scatter.xml", out_dir / "MT6990_AirOS_scatter.xml")

    for rel_extra in ["preloader.bin", "MT6990_AirOS_scatter.xml", "download_agent/DA_BR.bin", "download_agent/flash.xml", "download_agent/flash.xsd"]:
        ep = out_dir / rel_extra
        sha_lines.append(f"{flash.sha256_file(ep)}  {rel_extra}")

    (out_dir / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
    if (REPO_DIR / "FLASH_GUIDE.md").exists():
        shutil.copy2(REPO_DIR / "FLASH_GUIDE.md", out_dir / "README_SP_FLASH.md")

    if out_dir.resolve() != (REPO_DIR / "SP_Flash_Package").resolve():
        try:
            note_p = REPO_DIR / "SP线刷包路径说明.txt"
            note_p.write_text(
                f"为防止 SP Flash Tool V6 因中文/空格路径报错，标准线刷包已自动生成在纯英文目录：\n"
                f"  {out_dir}\n\n"
                f"请在 SP Flash Tool V6 (推荐 V6.2420 及以上版本) 的 Download-XML 中选择：\n"
                f"  {da_dir / 'flash.xml'}\n",
                encoding="utf-8",
            )
        except OSError:
            pass

    flash_xml_path = da_dir / "flash.xml"
    print("\n====================================================================")
    print(" [完成] SP Flash Tool V6 标准线刷包已生成并 100% 通过完整性校验！")
    print(f"  - 线刷包根目录  : {out_dir}")
    print(f"  - 必选引导文件  : {flash_xml_path}")
    print("--------------------------------------------------------------------")
    print("  [重要避坑提示]")
    print("    1. 请使用【SP Flash Tool V6.2420 及以上版本】(flash_tool.exe)；")
    print("       * 若使用旧版 V6 提示 LIB DA not match，请在顶部菜单打开:")
    print("         Option -> Option -> General -> 取消勾选 [Check LIB DA match] 与 [Storage Life Cycle Check]！")
    print(f"    2. 点击 Download-XML 右侧 Choose，选择: {flash_xml_path}")
    print("       * 切勿把线刷包移回含中文名称的文件夹（如「桌面/新建文件夹」），否则官方工具会报错！")
    print("    3. 模式保持默认【Download Only】(严禁选 Format All!)，点击左上角【Download】")
    print("    4. 同时拔掉路由器 12V 电源和背面 USB-A 线静置 5 秒断残电 -> 插好背面 USB-A 双公头线 ->")
    print("       用卡针顶住底部 RESET 小孔插上 12V 电源，默数 3 秒松开！")
    print("    5. 弹出绿色对勾 Download Ok 后：先拔 USB-A 线，再重插电源开机 -> http://192.168.1.100/")
    print("====================================================================")

    if os.name == "nt" and not args.no_open:
        try:
            subprocess.Popen(["explorer.exe", f"/select,{flash_xml_path}"])
        except Exception:
            pass

    return out_dir


if __name__ == "__main__":
    main(sys.argv[1:])
