#!/usr/bin/env python3
from __future__ import annotations

"""
SoftBank Air6 — AirOS 满血开源版本 v1.0.1 (2CC~4CC CA) 跨平台电脑端一键全自动刷机程序
作者 ID: macyoe | 官方交流 QQ 群: 1137666723

特性:
  - 全部机型无差别放行（移除旧版保护机拦截逻辑，支持 AirOS Pro / QWRT / OpenWrt / 过渡系统一键通刷）
  - 自动发现任意自定义网段网关 IP + 支持 USB ADB 免网线直刷（彻底规避光猫 192.168.1.100 冲突）
  - 自动配置会话 SSH 密钥（彻底解决 Windows 自带 OpenSSH 无密钥时 BatchMode 无法连接的问题）
  - 若检测到未开启 SSH 的旧版 AirOS Pro，支持通过本地 HTTP 升级接口自动更新开启 SSH 后无缝直刷
  - 刷前自动备份本机唯一 IMEI / 5G 射频校准 / MAC 至电脑 device_backups/ 目录
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import getpass
import gzip
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent
DEFAULT_CANDIDATE_IPS = [
    "192.168.11.1",
    "192.168.1.100",
    "192.168.3.1",
    "192.168.1.1",
    "192.168.2.1",
    "192.168.6.1",
    "192.168.8.1",
    "192.168.10.1",
    "192.168.31.1",
    "192.168.50.1",
]
CANDIDATE_PORTS = [22, 2222]

STAGE1_IMAGES = [
    ("lk.bin", "images/lk.img.gz", 1048576, "ae3fd4b9dd1b9eaa2860ca9d685d0b3b7138e60fda70a9776ea34622b5de3210"),
    ("tee.bin", "images/tee.img.gz", 1048576, "c32c04c509bb5f601f1ec35006fb848dcbc42d821d994938baaf722dbb4eb0b2"),
    ("md1img.bin", "images/md1img.img.gz", 83886080, "434b0a1ebb729f7a0db84a92a1986c71a3a00587f2c1a8b75fa2d73e3a826caf"),
    ("md1dsp.bin", "images/md1dsp.img.gz", 10485760, "dcfd88be7b0c2a75cdaf8168f30ff50b4a8d13d63efe09d194f48136f2f5d1f7"),
    ("boot.bin", "images/boot.img.gz", 33554432, "e30ed1b58fa0dd990f52f528861cb5fe878b167ea2542c381825f88a5daf8a02"),
    ("rootfs.bin", "images/rootfs.img.gz", 112914432, "17165c60ff1da84309d3cf0ebe97a06030001c1286758c63e465f11a3345e58c"),
    ("qraw.bin", "images/qraw.img.gz", 3145728, "bcb0495b56d1cb623a08cb7cff26b6ccf5010869567fbbd16000be1b1a2be239"),
]


def init_host_console() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)  # type: ignore[attr-defined]
    except Exception:
        pass
    if os.name == "nt":
        try:
            import ctypes
            k32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            k32.SetConsoleOutputCP(65001)
            k32.SetConsoleCP(65001)
            # Disable Windows Console QuickEdit (0x0040) so clicking the window never freezes stdout
            h_in = k32.GetStdHandle(-10)
            mode = ctypes.c_uint32()
            if k32.GetConsoleMode(h_in, ctypes.byref(mode)):
                new_mode = (mode.value & ~0x0040) | 0x0080
                k32.SetConsoleMode(h_in, new_mode)
        except Exception:
            pass


def print_banner() -> None:
    print("====================================================================", flush=True)
    print(" SoftBank Air6 — AirOS 真正全量开源版 v1.0.1 (2CC~4CC 载波聚合)", flush=True)
    print(" 作者 ID: macyoe  |  官方交流 QQ 群: 1137666723", flush=True)
    print(" 全机型放行无拦截 · SSH(:22)/Web终端(:7681)/LuCI/ADB 全端口默认开放", flush=True)
    print(" [声明] 本固件永久免费开源共享，严禁任何形式倒卖改名收费！", flush=True)
    print("====================================================================", flush=True)


def sha256_file(path: Path, max_bytes: int | None = None) -> str:
    h = hashlib.sha256()
    rem = max_bytes
    with path.open("rb") as f:
        while rem is None or rem > 0:
            ask = 1048576 if rem is None else min(1048576, rem)
            chunk = f.read(ask)
            if not chunk:
                break
            h.update(chunk)
            if rem is not None:
                rem -= len(chunk)
    return h.hexdigest().lower()


def verify_local_repo_checksums() -> None:
    cs_file = REPO_DIR / "checksums.sha256"
    if not cs_file.exists():
        raise FileNotFoundError(f"缺少校验清单文件: {cs_file}")
    print("\n[预检] 正在校验本地仓库镜像完整性 (SHA-256) ...")
    lines = [ln.strip() for ln in cs_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    for ln in lines:
        parts = ln.split(None, 1)
        if len(parts) != 2:
            continue
        exp_sha, rel = parts[0].lower(), parts[1].lstrip("*./")
        fp = REPO_DIR / rel
        if not fp.exists():
            raise FileNotFoundError(f"仓库文件缺失: {fp}")
        got_sha = sha256_file(fp)
        if got_sha != exp_sha and rel.endswith((".sh", ".py", ".xml", ".xsd")):
            raw_lf = fp.read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha256(raw_lf).hexdigest().lower() == exp_sha:
                fp.write_bytes(raw_lf)
                got_sha = exp_sha
        if got_sha != exp_sha:
            raise RuntimeError(f"镜像文件完整性校验未通过: {rel}（可能下载中断损坏，请重新拉取完整仓库）")
    print(f"[OK] 本地全部 {len(lines)} 个镜像与组件 SHA-256 校验通过！")


def tcp_open(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


_SSH_BIN_CACHE: dict[str, str] = {}
_SSH_EXTRA_OPTS: list[str] | None = None


def find_ssh_tool(tool_name: str) -> str:
    if tool_name in _SSH_BIN_CACHE:
        return _SSH_BIN_CACHE[tool_name]
    exe = f"{tool_name}.exe" if os.name == "nt" else tool_name
    hit = shutil.which(tool_name) or shutil.which(exe)
    if hit:
        _SSH_BIN_CACHE[tool_name] = hit
        return hit
    if os.name == "nt":
        windir = Path(os.environ.get("SystemRoot", "C:\\Windows"))
        pf = Path(os.environ.get("ProgramFiles", "C:\\Program Files"))
        pfx86 = Path(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)"))
        for cand in [
            windir / "Sysnative" / "OpenSSH" / exe,
            windir / "System32" / "OpenSSH" / exe,
            pf / "Git" / "usr" / "bin" / exe,
            pfx86 / "Git" / "usr" / "bin" / exe,
        ]:
            if cand.exists():
                _SSH_BIN_CACHE[tool_name] = str(cand)
                return str(cand)
        raise RuntimeError(
            f"未找到 Windows OpenSSH 组件 ({exe})！\n"
            "  请以管理员身份打开 PowerShell 运行以下命令启用系统自带 OpenSSH（或安装 Git for Windows）：\n"
            "    Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0"
        )
    return tool_name


def get_ssh_compat_opts() -> list[str]:
    global _SSH_EXTRA_OPTS
    if _SSH_EXTRA_OPTS is not None:
        return _SSH_EXTRA_OPTS
    opts: list[str] = []
    ssh_bin = find_ssh_tool("ssh")
    for opt in ["HostKeyAlgorithms=+ssh-rsa", "PubkeyAcceptedKeyTypes=+ssh-rsa"]:
        probe = subprocess.run(
            [ssh_bin, "-G", "-o", opt, "root@127.0.0.1"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if probe.returncode == 0:
            opts.extend(["-o", opt])
    _SSH_EXTRA_OPTS = opts
    return opts


def clear_known_host(ip: str, port: int) -> None:
    try:
        keygen_bin = find_ssh_tool("ssh-keygen")
    except Exception:
        return
    targets = [ip] if port == 22 else [ip, f"[{ip}]:{port}"]
    for t in targets:
        subprocess.run([keygen_bin, "-R", t], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def lock_windows_key_acl(priv: Path) -> None:
    if os.name != "nt" or not priv.exists():
        return
    user = os.environ.get("USERNAME", "").strip()
    cmd = ["icacls", str(priv), "/inheritance:r", "/grant:r", "*S-1-5-18:(F)", "*S-1-5-32-544:(F)"]
    if user:
        cmd.append(f"{user}:(F)")
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def get_session_ssh_key() -> tuple[Path, str]:
    keygen_bin = find_ssh_tool("ssh-keygen")
    key_dir = Path.home() / ".air6-tools"
    try:
        key_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        key_dir = Path(tempfile.gettempdir()) / "air6-tools"
        key_dir.mkdir(parents=True, exist_ok=True)
    priv = key_dir / "air6_flash_ed25519"
    pub = key_dir / "air6_flash_ed25519.pub"
    if not priv.exists() or not pub.exists():
        for f in (priv, pub):
            if f.exists():
                f.unlink()
        subprocess.run(
            [keygen_bin, "-t", "ed25519", "-N", "", "-f", str(priv)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    if os.name == "nt":
        lock_windows_key_acl(priv)
    elif priv.exists():
        priv.chmod(0o600)
    pub_line = pub.read_text(encoding="utf-8").strip() if pub.exists() else ""
    return priv, pub_line


def ssh_base_args(ip: str, port: int, key_path: Path | None = None, batch: bool = True) -> list[str]:
    ssh_bin = find_ssh_tool("ssh")
    null_known = "NUL" if os.name == "nt" else "/dev/null"
    cmd = [
        ssh_bin,
        "-T",
        "-p", str(port),
        "-o", "StrictHostKeyChecking=no",
        "-o", f"UserKnownHostsFile={null_known}",
        "-o", "LogLevel=ERROR",
        "-o", "ConnectTimeout=8",
        "-o", "ServerAliveInterval=10",
    ] + get_ssh_compat_opts()
    if key_path and key_path.exists():
        cmd += ["-i", str(key_path)]
    if batch:
        cmd += ["-o", "BatchMode=yes"]
    cmd.append(f"root@{ip}")
    return cmd


def collect_candidate_ips(explicit_ip: str | None) -> list[str]:
    if explicit_ip:
        return [explicit_ip]
    found: list[str] = []
    local_ips: list[str] = []

    def add_ip(ip_s: str) -> None:
        ip_s = ip_s.strip()
        if not re.match(r"^\d{1,3}(?:\.\d{1,3}){3}$", ip_s):
            return
        if ip_s.startswith(("127.", "0.", "224.", "239.", "255.", "169.254.")):
            return
        if ip_s not in found:
            found.append(ip_s)

    try:
        if os.name == "nt":
            out = subprocess.check_output(["route", "print", "-4"], text=True, errors="ignore", timeout=4)
            for m in re.finditer(r"0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)", out):
                add_ip(m.group(1))
            ipcfg = subprocess.check_output(["ipconfig"], text=True, errors="ignore", timeout=4)
            for m in re.finditer(r"(?:Gateway|网关)[ .:]+(\d+\.\d+\.\d+\.\d+)", ipcfg, re.IGNORECASE):
                add_ip(m.group(1))
            for m in re.finditer(r"IPv4[^:\n]*:\s*(\d+\.\d+\.\d+\.\d+)", ipcfg, re.IGNORECASE):
                local_ips.append(m.group(1))
        elif sys.platform == "darwin":
            out = subprocess.check_output(["netstat", "-rn", "-f", "inet"], text=True, errors="ignore", timeout=4)
            for ln in out.splitlines():
                parts = ln.split()
                if len(parts) >= 2 and parts[0] in ("default", "0.0.0.0"):
                    add_ip(parts[1])
            ifcfg = subprocess.check_output(["ifconfig"], text=True, errors="ignore", timeout=4)
            for m in re.finditer(r"\binet\s+(\d+\.\d+\.\d+\.\d+)\b", ifcfg):
                local_ips.append(m.group(1))
        else:
            out = subprocess.check_output(["ip", "-4", "route"], text=True, errors="ignore", timeout=4)
            for m in re.finditer(r"default via (\d+\.\d+\.\d+\.\d+)", out):
                add_ip(m.group(1))
            adrout = subprocess.check_output(["ip", "-4", "addr"], text=True, errors="ignore", timeout=4)
            for m in re.finditer(r"\binet\s+(\d+\.\d+\.\d+\.\d+)/", adrout):
                local_ips.append(m.group(1))
    except Exception:
        pass

    # Derive .1 (and .100 for 192.168.1.x) from all active local NIC subnets even when Wi-Fi owns default route
    for lip in local_ips:
        if lip.startswith(("192.168.", "10.", "172.")):
            prefix = ".".join(lip.split(".")[:3])
            gw1 = f"{prefix}.1"
            if gw1 != lip:
                add_ip(gw1)
            if prefix == "192.168.1" and lip != "192.168.1.100":
                add_ip("192.168.1.100")

    for ip in DEFAULT_CANDIDATE_IPS:
        add_ip(ip)
    return found


def find_adb_binary() -> str | None:
    hit = shutil.which("adb")
    if hit:
        return hit
    candidates = [
        Path.home() / "Library/Android/sdk/platform-tools/adb",
        Path("/opt/homebrew/bin/adb"),
        Path("/usr/local/bin/adb"),
    ]
    if os.name == "nt":
        local_app = Path(os.environ.get("LOCALAPPDATA", "C:\\"))
        candidates.extend([
            local_app / "Android/Sdk/platform-tools/adb.exe",
            REPO_DIR / "tools/adb/adb.exe",
        ])
    for c in candidates:
        if c.exists():
            return str(c)
    return None


def probe_air6_adb(key_path: Path, pub_line: str) -> tuple[str, int] | None:
    adb_bin = find_adb_binary()
    if not adb_bin:
        return None
    popen_kw: dict = {"stdin": subprocess.DEVNULL}
    if os.name == "nt":
        popen_kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    try:
        res = subprocess.run([adb_bin, "devices"], capture_output=True, text=True, timeout=3, check=False, **popen_kw)
    except Exception:
        return None
    serials = []
    for ln in res.stdout.splitlines()[1:]:
        parts = ln.split()
        if len(parts) >= 2 and parts[1] == "device":
            serials.append(parts[0])
    for ser in serials:
        prep_cmd = (
            "grep -qx 'PARTNAME=qraw' /sys/class/block/mmcblk0p42/uevent 2>/dev/null && "
            "{ /etc/init.d/switch_otg_daemon stop >/dev/null 2>&1 || true; killall switch_otg_daemon >/dev/null 2>&1 || true; } && "
            "{ passwd -u root >/dev/null 2>&1 || true; } && "
            "{ pidof dropbear >/dev/null 2>&1 || /etc/init.d/dropbear start >/dev/null 2>&1 || /usr/sbin/dropbear -p 22 >/dev/null 2>&1 || true; } && "
            "echo AIR6_ADB_OK"
        )
        chk = subprocess.run([adb_bin, "-s", ser, "shell", prep_cmd], capture_output=True, text=True, timeout=6, check=False)
        if chk.returncode != 0 or "AIR6_ADB_OK" not in chk.stdout:
            continue
        if pub_line:
            subprocess.run(
                [
                    adb_bin, "-s", ser, "shell",
                    f"mkdir -p /etc/dropbear && chmod 700 /etc/dropbear && "
                    f"grep -qxF '{pub_line}' /etc/dropbear/authorized_keys 2>/dev/null || printf '%s\\n' '{pub_line}' >> /etc/dropbear/authorized_keys && "
                    f"chmod 600 /etc/dropbear/authorized_keys",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
        subprocess.run([adb_bin, "-s", ser, "forward", "tcp:2223", "tcp:22"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        clear_known_host("127.0.0.1", 2223)
        if verify_air6_ssh_key("127.0.0.1", 2223, key_path):
            print(f"[USB ADB] 已通过 USB 数据线直连 Air6 ({ser}) 并建立高速刷写通道！")
            return "127.0.0.1", 2223
    return None


def verify_air6_ssh_key(ip: str, port: int, key_path: Path) -> bool:
    if not tcp_open(ip, port, timeout=1.0):
        return False
    res = subprocess.run(
        ssh_base_args(ip, port, key_path=key_path, batch=True)
        + ["grep -qx 'PARTNAME=qraw' /sys/class/block/mmcblk0p42/uevent 2>/dev/null && echo AIR6_OK"],
        capture_output=True,
        text=True,
        timeout=8,
        check=False,
    )
    return res.returncode == 0 and "AIR6_OK" in res.stdout


def register_key_interactive(ip: str, port: int, key_path: Path, pub_line: str) -> bool:
    """
    Runs a single non-BatchMode SSH session so OpenWrt dropbear's empty-password root login
    (or user-entered root password if configured) works natively on Windows/macOS/Linux,
    verifies PARTNAME=qraw, and installs the session public key for subsequent BatchMode streams.
    """
    if not tcp_open(ip, port, timeout=1.0):
        return False
    clear_known_host(ip, port)
    if verify_air6_ssh_key(ip, port, key_path):
        return True

    remote_setup = (
        "grep -qx 'PARTNAME=qraw' /sys/class/block/mmcblk0p42/uevent 2>/dev/null || exit 42; "
        "passwd -u root >/dev/null 2>&1 || true; "
        "mkdir -p /etc/dropbear && chmod 700 /etc/dropbear; "
        f"grep -qxF '{pub_line}' /etc/dropbear/authorized_keys 2>/dev/null || printf '%s\\n' '{pub_line}' >> /etc/dropbear/authorized_keys; "
        "chmod 600 /etc/dropbear/authorized_keys; "
        "echo AIR6_KEY_READY"
    )
    print(f"-> 正在连接 {ip}:{port} 校验 Air6 硬件（若您此前设置过路由器 SSH 密码，请按提示输入；默认免密会自动通过）...")
    res = subprocess.run(
        ssh_base_args(ip, port, key_path=key_path, batch=False) + [remote_setup],
        check=False,
    )
    if res.returncode == 42:
        print(f"  [跳过] {ip}:{port} 不是 SoftBank Air6 设备（可能是家里光猫或其它终端）。")
        return False
    return verify_air6_ssh_key(ip, port, key_path)


def is_airos_http_node(ip: str) -> dict | None:
    if not tcp_open(ip, 80, timeout=1.0):
        return None
    try:
        req = urllib.request.Request(f"http://{ip}/cgi-bin/air6-api?action=ota_status", method="GET")
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            data = json.loads(resp.read().decode("utf-8", "ignore"))
            if isinstance(data, dict) and ("current" in data or "ok" in data):
                return data
    except urllib.error.HTTPError as e:
        if e.code == 401:
            return {"ok": False, "authRequired": True}
    except Exception:
        pass
    return None


def try_upgrade_older_airos_http(ip: str) -> bool:
    pkg_p = REPO_DIR / "tools" / "airos_pro_ssh_update.air6"
    if not pkg_p.exists():
        return False
    info = is_airos_http_node(ip)
    if info is None:
        return False

    print(f"\n[自动开启 SSH] 检测到 {ip} 运行旧版未开放 SSH 的 AirOS Pro，正在通过本地固件升级接口自动开启 SSH (:22) ...")
    pkg_bytes = pkg_p.read_bytes()
    headers = {
        "Content-Type": "application/octet-stream",
        "Content-Length": str(len(pkg_bytes)),
        "X-Filename": pkg_p.name,
    }

    for attempt in range(3):
        req = urllib.request.Request(
            f"http://{ip}/cgi-bin/air6-ota-upload",
            data=pkg_bytes,
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                body = json.loads(resp.read().decode("utf-8", "ignore"))
                if body.get("ok"):
                    print("  [OK] 旧版固件已自动更新并打开免密 SSH (:22)，等待端口就绪 ...")
                    for _ in range(12):
                        if tcp_open(ip, 22, timeout=1.0):
                            return True
                        time.sleep(1)
                    return tcp_open(ip, 22, timeout=1.5)
        except urllib.error.HTTPError as e:
            if e.code == 401:
                pwd = getpass.getpass(f"  [需要验证] 该路由器设置了网页后台管理密码，请输入 {ip} 的后台密码: ").strip()
                if not pwd:
                    continue
                login_body = json.dumps({"password": pwd}).encode("utf-8")
                lreq = urllib.request.Request(
                    f"http://{ip}/cgi-bin/air6-api?action=auth_login",
                    data=login_body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(lreq, timeout=6) as lresp:
                        ldata = json.loads(lresp.read().decode("utf-8", "ignore"))
                        tok = ldata.get("sessionToken", "")
                        if tok:
                            headers["X-Air6-Session"] = tok
                            continue
                except Exception:
                    print("  [提示] 网页后台密码不正确，请重试。")
                    continue
            break
        except Exception:
            break
    return False


def discover_air6(
    explicit_ip: str | None,
    explicit_port: int | None,
    key_path: Path,
    pub_line: str,
    wait_sec: int = 75,
) -> tuple[str, int]:
    ports = [explicit_port] if explicit_port else CANDIDATE_PORTS
    start_ts = time.time()
    deadline = start_ts + max(0, wait_sec)
    round_idx = 0
    print("\n[连接检测] 正在自动扫描网线网关、常用管理地址与 USB 通道 ...", flush=True)

    while True:
        round_idx += 1
        if not explicit_ip:
            adb_hit = probe_air6_adb(key_path, pub_line)
            if adb_hit is not None:
                return adb_hit

        ips = collect_candidate_ips(explicit_ip)
        ssh_targets = [(ip, p) for ip in ips for p in ports]

        with ThreadPoolExecutor(max_workers=16) as pool:
            open_flags = list(pool.map(lambda t: tcp_open(t[0], t[1], 0.9), ssh_targets))

        for (ip, port), is_open in zip(ssh_targets, open_flags):
            if is_open and register_key_interactive(ip, port, key_path, pub_line):
                return ip, port

        # Check if any candidate IP is an older sealed AirOS Pro with HTTP :80 open but SSH :22 closed
        for ip in ips:
            if not tcp_open(ip, 22, timeout=0.5) and try_upgrade_older_airos_http(ip):
                if register_key_interactive(ip, 22, key_path, pub_line):
                    return ip, 22

        if time.time() >= deadline:
            break
        elapsed = int(time.time() - start_ts)
        print(f"  -> 暂未检测到设备响应，正在等待路由器开机或网口协商 ({elapsed}s/{wait_sec}s) ...", flush=True)
        time.sleep(3)

    checked = ", ".join(collect_candidate_ips(explicit_ip)[:6])
    raise RuntimeError(
        f"未检测到待刷的 SoftBank Air6 (已扫描网关及常用地址: {checked} 以及 USB ADB)。\n"
        "  排查建议:\n"
        "  1. 请先【断开电脑 Wi-Fi】（防止家里光猫 192.168.1.100 冲突），用网线连接路由器背面黄色 LAN 口；\n"
        "  2. 或用 USB-A 双公头数据线连接机身背面 USB-A 口；\n"
        "  3. 若该机器是【日版软银原厂未改机】，请使用 SP Flash Tool V6 线刷包一步刷入（运行 python unpack_sp_flash.py 生成）。"
    )


def extract_gzip_or_parts(rel_gz: str, dst_path: Path) -> None:
    single = REPO_DIR / rel_gz
    part0 = REPO_DIR / f"{rel_gz}.part.00"
    tmp_gz = None
    try:
        if single.exists():
            src_gz = single
        elif part0.exists():
            parts = sorted(part0.parent.glob(f"{Path(rel_gz).name}.part.*"))
            tmp_gz = dst_path.with_suffix(".concat.gz")
            with tmp_gz.open("wb") as out_f:
                for p in parts:
                    with p.open("rb") as in_f:
                        shutil.copyfileobj(in_f, out_f, length=1048576)
            src_gz = tmp_gz
        else:
            raise FileNotFoundError(f"缺少镜像: {single}")
        with gzip.open(src_gz, "rb") as gz_in, dst_path.open("wb") as raw_out:
            shutil.copyfileobj(gz_in, raw_out, length=1048576)
    finally:
        if tmp_gz and tmp_gz.exists():
            tmp_gz.unlink()


def run_brom_stage1(mtkclient_dir: Path | None) -> None:
    default_tmp = Path(tempfile.gettempdir())
    if os.name == "nt" and " " in str(default_tmp):
        default_tmp = Path(os.environ.get("SystemDrive", "C:") + "\\")
    stage_dir = default_tmp / "air6_open_brom_stage"
    stage_dir.mkdir(parents=True, exist_ok=True)
    default_home = Path.home()
    if os.name == "nt" and " " in str(default_home):
        default_home = Path(os.environ.get("SystemDrive", "C:") + "\\")
    mc_dir = mtkclient_dir or (default_home / ".air6-tools" / "mtkclient")
    if not (mc_dir / "mtk.py").exists():
        print(f"\n[Stage-1] 正在拉取 mtkclient 线刷组件至 {mc_dir} ...")
        mc_dir.parent.mkdir(parents=True, exist_ok=True)
        cloned = False
        for repo_url in [
            "https://gitee.com/mirrors/mtkclient.git",
            "https://github.com/bkerler/mtkclient.git",
        ]:
            r = subprocess.run(["git", "clone", "--depth=1", repo_url, str(mc_dir)], check=False)
            if r.returncode == 0 and (mc_dir / "mtk.py").exists():
                cloned = True
                break
            shutil.rmtree(mc_dir, ignore_errors=True)
        if not cloned:
            raise RuntimeError("拉取 mtkclient 失败，请检查网络或使用 --mtkclient-dir 指定本地 mtkclient 目录")

    try:
        import usb.core  # noqa: F401
        import serial  # noqa: F401
        import Cryptodome  # noqa: F401
    except ImportError:
        print("[Stage-1] 正在通过清华镜像自动安装 BROM 线刷所需 Python 依赖 (pyusb/pyserial/pycryptodomex) ...")
        subprocess.run(
            [
                sys.executable, "-m", "pip", "install", "-q",
                "-i", "https://pypi.tuna.tsinghua.edu.cn/simple",
                "pyusb", "pyserial", "pycryptodomex", "colorama", "mock",
            ],
            check=False,
        )

    print(f"\n[Stage-1] 正在解压并校验 BROM 底层引导镜像 -> {stage_dir} ...")
    for out_name, rel_gz, raw_size, exp_sha in STAGE1_IMAGES:
        dst = stage_dir / out_name
        if not (dst.exists() and dst.stat().st_size >= raw_size and sha256_file(dst, raw_size) == exp_sha):
            extract_gzip_or_parts(rel_gz, dst)
            if sha256_file(dst, raw_size) != exp_sha:
                raise RuntimeError(f"{out_name} 解压校验失败")
        print(f"  [OK] {out_name}")

    shutil.copy2(REPO_DIR / "nvdata_patch" / "golden_nv_backup" / "misc_slot_a.bin", stage_dir / "misc_slot_a.bin")
    if (REPO_DIR / "tools" / "spft" / "userdata_init.img.gz").exists():
        extract_gzip_or_parts("tools/spft/userdata_init.img.gz", stage_dir / "userdata_init.img")

    print("\n============================================================")
    print(" [Stage-1 USB BROM] 请按顺序连接待刷 Air6:")
    print("  1. 同时拔掉 12V 电源线与背面 USB-A 双公头数据线，静置 5 秒断残电")
    print("  2. 将 USB-A 双公头刷机数据线连接电脑与机身背面 USB-A 接口")
    print("  3. 按住底部 RESET 小孔并插上 12V 电源（3 秒后松开）")
    print("============================================================")

    env = os.environ.copy()
    env["MTKCLIENT_DIR"] = str(mc_dir)
    env["AIR6_UNBRICK_DIR"] = str(REPO_DIR / "tools" / "brom")
    env["AIR6_BROM_STAGE_DIR"] = str(stage_dir)
    res = subprocess.run([sys.executable, str(REPO_DIR / "scripts" / "brom_unlock_stage1.py")], env=env, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Stage-1 BROM 刷写失败 (code={res.returncode})")
    print("\n[Stage-1 完成] 请拔掉 USB-A 线并将网线插入路由器 LAN 口，正在等待 SSH 上线 ...")


def heal_post_reboot_state(ip: str, key_path: Path | None = None) -> None:
    """
    Ensures clean /data mount, removes any stale NR disabled markers from prior firmware,
    enables lan_compat (192.168.3.1/24) firewall + DNS forwarding, and kicks n41/CA provisioning.
    """
    heal_cmd = (
        "rm -f /data/air6-nr/disabled /etc/air6-nr.disabled 2>/dev/null || true; "
        "killall -9 mipc_wan_cli 2>/dev/null || true; "
        "if [ -f /usr/lib/air6-nr/start.sh ]; then "
        "sed -i '/air6-ota-core/d' /usr/lib/air6-nr/start.sh 2>/dev/null || true; "
        "sed -i 's/kill \"\\$p\" 2>\\/dev\\/null/kill -9 \"\\$p\" 2>\\/dev\\/null; killall -9 mipc_wan_cli 2>\\/dev\\/null || true/g' /usr/lib/air6-nr/start.sh 2>/dev/null || true; "
        "fi; "
        "if [ -f /usr/sbin/air6-netwatch ]; then "
        "sed -i 's/kill \"\\$p\" 2>\\/dev\\/null/kill -9 \"\\$p\" 2>\\/dev\\/null; killall -9 mipc_wan_cli 2>\\/dev\\/null || true/g' /usr/sbin/air6-netwatch 2>/dev/null || true; "
        "fi; "
        "if uci -q get network.lan_compat >/dev/null 2>&1; then "
        "if ! uci -q get firewall.@zone[0].network 2>/dev/null | tr ' ' '\\n' | grep -qx 'lan_compat'; then "
        "uci -q add_list firewall.@zone[0].network='lan_compat'; uci -q commit firewall; /etc/init.d/firewall reload >/dev/null 2>&1 || true; "
        "fi; "
        "if [ \"$(uci -q get dhcp.@dnsmasq[0].localservice 2>/dev/null)\" = '1' ]; then "
        "uci -q set dhcp.@dnsmasq[0].nonwildcard='0'; uci -q set dhcp.@dnsmasq[0].localservice='0'; uci -q commit dhcp; /etc/init.d/dnsmasq restart >/dev/null 2>&1 || true; "
        "fi; "
        "fi; "
        "if [ -x /usr/lib/air6-nr/start.sh ] && ! ls /data/air6-nr/*/completed >/dev/null 2>&1; then "
        "rmdir /tmp/air6-nr-attempted 2>/dev/null || true; "
        "(/bin/sh /usr/lib/air6-nr/start.sh >/dev/null 2>&1 &) || true; "
        "fi"
    )
    n41_gz = REPO_DIR / "tools" / "n41_native_runner.gz"
    if n41_gz.exists():
        try:
            subprocess.run(
                ssh_base_args(ip, 22, key_path=key_path, batch=True)
                + ["mkdir -p /usr/lib/air6-nr && gzip -dc > /usr/lib/air6-nr/n41_native_runner.new && chmod 755 /usr/lib/air6-nr/n41_native_runner.new && mv -f /usr/lib/air6-nr/n41_native_runner.new /usr/lib/air6-nr/n41_native_runner"],
                input=n41_gz.read_bytes(),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=12,
                check=False,
            )
        except Exception:
            pass
    try:
        subprocess.run(
            ssh_base_args(ip, 22, key_path=key_path, batch=True) + [heal_cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=12,
            check=False,
        )
    except Exception:
        pass


def warn_if_static_pc_ip() -> None:
    if os.name != "nt":
        return
    try:
        ipcfg = subprocess.check_output(["ipconfig", "/all"], text=True, errors="ignore", timeout=4)
        if re.search(r"192\.168\.3\.\d+", ipcfg) and not re.search(r"192\.168\.1\.1\d\d", ipcfg):
            print("  [网卡提示] 检测到电脑网卡当前可能固定在 192.168.3.x 静态地址，建议将网卡改回【自动获得 IP 地址 / 自动获得 DNS】以获得最佳双栈上网体验！", flush=True)
    except Exception:
        pass


def verify_post_reboot(key_path: Path | None = None, wait_sec: int = 120) -> None:
    print(f"\n[刷后验收] 正在等待路由器重启上线并自动巡检 SSH (:22)、n41 全频段与网络转发 (约 60~{wait_sec} 秒) ...", flush=True)
    time.sleep(25)
    deadline = time.time() + max(30, wait_sec - 25)
    for_ips = ["192.168.1.100", "192.168.3.1"]

    while time.time() < deadline:
        for ip in for_ips:
            if not tcp_open(ip, 80, timeout=1.5):
                continue
            try:
                with urllib.request.urlopen(f"http://{ip}/cgi-bin/air6-api?action=ota_status", timeout=5) as r1:
                    ota = json.loads(r1.read().decode("utf-8", "ignore"))
                with urllib.request.urlopen(f"http://{ip}/cgi-bin/air6-api?action=telemetry", timeout=6) as r2:
                    tele = json.loads(r2.read().decode("utf-8", "ignore"))
                if ota.get("ok") and tele.get("ok") and tcp_open(ip, 22, timeout=1.5):
                    heal_post_reboot_state(ip, key_path)
                    open_ports = [p for p in [22, 80, 3300, 7681] if tcp_open(ip, p, timeout=0.8)]
                    print("\n====================================================================", flush=True)
                    print(" [PASS] AirOS 满血全量开源版 (作者 ID: macyoe) 刷入、SSH 与射频自检全部成功！", flush=True)
                    print(f"  - AirOS 控制台: http://{ip}/", flush=True)
                    print(f"  - OpenWrt LuCI: http://{ip}/cgi-bin/luci/ (root 免密)", flush=True)
                    print(f"  - SSH 终端登录: ssh root@{ip} (端口 22 免密已确认开启)", flush=True)
                    print(f"  - Web 网页终端: http://{ip}:7681  |  局域网测速: http://{ip}:3300", flush=True)
                    print(f"  - 已开放端口  : {open_ports}", flush=True)
                    print("  - 默认 Wi-Fi 7: AP_MTK_MLO / AP_MTK_2.4G (初始密码: 12345678)", flush=True)
                    print("  - 官方 QQ 群  : 1137666723", flush=True)
                    warn_if_static_pc_ip()
                    print("====================================================================", flush=True)
                    return
            except Exception:
                pass
        time.sleep(4)

    print("\n[完成] 刷写指令已执行完毕！请拔插一次网线（确保网卡设为自动获取 IP/DNS）或连接 Wi-Fi (AP_MTK_MLO，密码 12345678) 访问 http://192.168.1.100", flush=True)


def main() -> None:
    init_host_console()

    ap = argparse.ArgumentParser(description="SoftBank Air6 — AirOS 满血开源版本一键刷机工具 (作者 ID: macyoe)")
    ap.add_argument("--ip", help="指定待刷 Air6 当前 IP (默认自动扫描电脑网关、常用网段与 USB ADB)")
    ap.add_argument("--port", type=int, help="指定过渡 SSH 端口 (默认自动扫描 22/2222)")
    ap.add_argument("--brom", action="store_true", help="原厂未改机模式：先跑 USB BROM 引导再自动接力全量刷入")
    ap.add_argument("--mtkclient-dir", type=Path, help="可选指定本地 mtkclient 目录")
    ap.add_argument("--yes", "-y", action="store_true", help="免交互确认直接执行")
    ap.add_argument("--no-reboot", action="store_true", help="刷完后不自动重启")
    ap.add_argument("--interactive", action="store_true", help="双击交互菜单模式 (Windows/macOS 启动器调用)")
    args = ap.parse_args()

    if args.interactive:
        print_banner()
        print("\n请选择刷机模式（直接按回车默认选 1）：")
        print("  [1] 网线 / USB 一键全自动直刷（推荐：已刷 AirOS Pro / QWRT / OpenWrt 机器，全机型免拦截）")
        print("  [2] 生成联发科 SP Flash Tool V6 标准线刷包（自动纯英文目录防报错，适用于日版原厂未改机 / 救砖）")
        print("  [3] 原厂未改机 / 救砖命令行 USB BROM 一键引导直刷（免 SP Flash Tool）")
        sel = input("\n请输入数字 [1/2/3] (默认 1): ").strip() or "1"
        if sel == "2":
            import unpack_sp_flash  # type: ignore
            unpack_sp_flash.main()
            return
        if sel == "3":
            args.brom = True
        else:
            print("\n[提示] 建议先断开电脑 Wi-Fi（避免与家里光猫 192.168.1.100 冲突），仅连接 Air6 网线或背面 USB-A 线。")
        args.yes = True
    else:
        print_banner()

    verify_local_repo_checksums()
    key_path, pub_line = get_session_ssh_key()

    if args.brom:
        run_brom_stage1(args.mtkclient_dir)
        target_ip, target_port = discover_air6(args.ip, args.port, key_path, pub_line, wait_sec=140)
    else:
        target_ip, target_port = discover_air6(args.ip, args.port, key_path, pub_line, wait_sec=75)

    cid_res = subprocess.run(
        ssh_base_args(target_ip, target_port, key_path=key_path, batch=True)
        + ["tr -d '\\r\\n \\t' < /sys/block/mmcblk0/device/cid 2>/dev/null || echo air6"],
        capture_output=True, text=True, check=False,
    )
    cid_short = (cid_res.stdout.strip() or "air6")[:8].lower()
    print(f"\n[发现设备] 待刷 Air6 已连接: root@{target_ip}:{target_port} (硬件标识: {cid_short})")

    if not args.yes:
        ans = input("\n确认免费刷入 AirOS 满血开源版本 (作者 ID: macyoe)？请输入 YES 继续: ").strip()
        if ans != "YES":
            print("已取消。")
            return

    ts = time.strftime("%Y%m%d_%H%M%S")
    bkp_dir = REPO_DIR / "device_backups" / f"air6_{cid_short}_{ts}"
    bkp_dir.mkdir(parents=True, exist_ok=True)
    remote_bkp = "/tmp/_air6_open_bkp"

    print(f"\n[1/3] 正在备份本机唯一 IMEI / 出厂射频校准 / MAC 至电脑 ({bkp_dir}) ...")
    bkp_sh = (REPO_DIR / "scripts" / "backup_device.sh").read_bytes()
    subprocess.run(
        ssh_base_args(target_ip, target_port, key_path=key_path, batch=True)
        + [f"rm -rf {remote_bkp} && cat > /tmp/_bkp.sh && sh /tmp/_bkp.sh {remote_bkp} --auto"],
        input=bkp_sh, check=True,
    )
    with subprocess.Popen(
        ssh_base_args(target_ip, target_port, key_path=key_path, batch=True) + [f"tar -cf - -C {remote_bkp} ."],
        stdout=subprocess.PIPE,
    ) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|*") as tf:
            if sys.version_info >= (3, 12):
                tf.extractall(path=bkp_dir, filter="fully_trusted")
            else:
                tf.extractall(path=bkp_dir)
        if proc.wait() != 0:
            raise RuntimeError("拉取本机 NVRAM 备份失败，已安全中止刷机！")
    subprocess.run(
        ssh_base_args(target_ip, target_port, key_path=key_path, batch=True) + [f"rm -rf {remote_bkp} /tmp/_bkp.sh"],
        check=True,
    )
    print(f"[OK] 本机唯一备份已安全保存: {bkp_dir}")

    print("\n[2/3] 正在释放目标机内存盘空间并流式传输双槽位满血固件 ...")
    remote_pkg = "/tmp/air6_open_pkg"
    prep_tmp_cmd = (
        "for svc in openclash mihomo nikki passwall passwall2 homeproxy adguardhome dockerd samba4; do "
        "[ -x /etc/init.d/$svc ] && /etc/init.d/$svc stop >/dev/null 2>&1 || true; done; "
        "rm -rf /tmp/air6_open_pkg /tmp/air6_factory_backup /tmp/_open_rootfs_* /tmp/_stage_* /tmp/_rom_tools_* /tmp/luci-modulecache /tmp/*.ipk 2>/dev/null || true; "
        "mount -o remount,size=85% /tmp >/dev/null 2>&1 || true"
    )
    subprocess.run(
        ssh_base_args(target_ip, target_port, key_path=key_path, batch=True) + [prep_tmp_cmd],
        check=False,
    )
    with subprocess.Popen(
        ssh_base_args(target_ip, target_port, key_path=key_path, batch=True)
        + [f"rm -rf {remote_pkg} && mkdir -p {remote_pkg} && tar -xf - -C {remote_pkg}"],
        stdin=subprocess.PIPE,
    ) as proc:
        assert proc.stdin is not None
        with tarfile.open(fileobj=proc.stdin, mode="w|", format=tarfile.USTAR_FORMAT) as tf:
            upload_rels = [
                rel for rel in [
                    "images",
                    "nvdata_patch",
                    "overlay",
                    "tools/n41_native_runner.gz",
                    "src/backend/start.sh",
                    "src/backend/air6-netwatch.sh",
                    "scripts/flash_open_target.sh",
                    "scripts/backup_device.sh",
                ]
                if (REPO_DIR / rel).exists()
            ]
            full_cs = (REPO_DIR / "checksums.sha256").read_text(encoding="utf-8").splitlines()
            sub_cs = [
                ln for ln in full_cs
                if any(p in ln for p in ("images/", "nvdata_patch/", "overlay/", "tools/n41_native_runner.gz", "scripts/flash_open_target.sh", "scripts/backup_device.sh"))
            ]
            cs_bytes = ("\n".join(sub_cs) + "\n").encode("utf-8")
            ti = tarfile.TarInfo(name="checksums.sha256")
            ti.size = len(cs_bytes)
            ti.mode = 0o644
            ti.mtime = int(time.time())
            import io
            tf.addfile(ti, io.BytesIO(cs_bytes))
            for rel in upload_rels:
                tf.add(str(REPO_DIR / rel), arcname=rel)
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("流式上传刷机包失败！")

    print("\n[3/3] 正在执行双槽位原子刷写（全量明文开源 · SSH 与全端口开放）...")
    flags = "--yes --skip-backup" + (" --no-reboot" if args.no_reboot else "")
    res = subprocess.run(
        ssh_base_args(target_ip, target_port, key_path=key_path, batch=True)
        + [f"chmod +x {remote_pkg}/scripts/*.sh && sh {remote_pkg}/scripts/flash_open_target.sh {flags}"],
        check=False,
    )
    if res.returncode not in (0, 255):
        raise RuntimeError(f"刷写脚本返回异常退出码: {res.returncode}")

    if not args.no_reboot:
        verify_post_reboot(key_path=key_path)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[已取消] 用户中断操作。")
        sys.exit(130)
    except Exception as exc:
        print(f"\n[未完成] {exc}", file=sys.stderr)
        sys.exit(1)
