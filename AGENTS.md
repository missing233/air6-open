# AGENTS.md — SoftBank Air6 (MT6990 / RG620T) AI 自动刷机执行规范

> 本文件供 **WorkBuddy (DS 4.1)** 及各类 AI 智能体在协助用户刷入本仓库固件时自动读取并严格遵守。
> 作者 ID：`macyoe` | 官方交流 QQ 群：`1137666723`

---

## 一、绝对硬件安全红线（任何情况下严禁违反）

1. **100% 保护本机唯一校准与身份分区**：
   - 严禁格式化、擦除或跨机覆盖以下分区：
     * `nvcfg` (`/dev/mmcblk0p3`：本机原厂 Wi-Fi `e2p` MAC 与校准)
     * `nvdata` (`/dev/mmcblk0p4`：本机硬件 HUK 加密 `IMEI` `NV0S_000` 及出厂 5G 射频校准 `NL05_003`)
     * `protect1` (`/dev/mmcblk0p5`)、`protect2` (`/dev/mmcblk0p6`)
     * `nvram` (`/dev/mmcblk0p13`：出厂底层 NVRAM 镜像备份区)
     * `preloader` (`mmcblk0boot0` / `mmcblk0boot1`)
   - 若引导用户使用联发科 `SP Flash Tool V6`，**必须反复叮嘱用户保持默认的 `Download Only` 模式，绝对严禁选择 `Format All + Download` 或手动 Format**！
2. **刷前必做本机备份**：
   - 在通过网线或 USB ADB 直刷任何已改机设备时，`flash.py` 会自动调用 `scripts/backup_device.sh` 将上述唯一分区拉回电脑 `device_backups/air6_<cid>_<timestamp>/` 目录；请勿跳过备份步骤，并在完成后告知用户备份保存路径。
3. **严禁篡改签名镜像**：
   - 严禁修改 `images/*.img.gz` 中任何签名二进制（如 `md1img`、`lk`、`tee`、`boot`），刷入前后必须通过 `checksums.sha256` 完整性校验。

---

## 二、AI 自动化环境预检与诊断流程（接单第一步）

当用户让你帮忙刷机时，请按以下顺序自动帮用户检查电脑与设备连接环境：

1. **检查电脑基础工具**：
   - 检查 `python --version` 或 `python3 --version`（本仓库兼容 Python 3.7 ~ 3.14+，零第三方依赖即可运行网线/ADB 直刷与 SP 线刷包生成）。
   - 若 Windows 电脑未安装真 Python（注意甄别 `WindowsApps\python.exe` 微软商店空壳），可自动执行：
     `winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements`
   - Windows 下确认 `ssh.exe` 与 `ssh-keygen.exe` 可用（检查 `C:\Windows\System32\OpenSSH` 或 `Git\usr\bin`；若缺失提示启用 `OpenSSH.Client`）。
2. **拉取/强制同步最新刷机包（趁用户电脑尚有外网时先完成，严禁用 `git pull`！）**：
   - 使用幂等拉取命令（首次自动克隆，重复运行自动增量同步最新修复且保留 `device_backups`）：
     * 刷 **AirOS 现代化控制台开源版（默认推荐）**：
       - PowerShell：`if (!(Test-Path air6-open\.git)) { git clone --depth=1 https://gitee.com/macyuo/air6-open.git }; git -C air6-open fetch --depth=1 origin master; git -C air6-open reset --hard FETCH_HEAD`
       - macOS/Linux：`[ -d air6-open/.git ] || git clone --depth=1 https://gitee.com/macyuo/air6-open.git; git -C air6-open fetch --depth=1 origin master && git -C air6-open reset --hard FETCH_HEAD`
     * 刷 **原版 OpenWrt 23.05.5 (`20261109`) + `:50051` Modem 后台满血版**：
       - PowerShell：`if (!(Test-Path air6-op\.git)) { git clone -b op-original --depth=1 https://gitee.com/macyuo/air6-open.git air6-op }; git -C air6-op fetch --depth=1 origin op-original; git -C air6-op reset --hard FETCH_HEAD`
   - 运行 `python -u air6-open/flash.py --help` 确认环境正常。
3. **判断待刷 Air6 当前状态并自动选择最优通道**：
   - **通道 A（最常见：机器已刷过 AirOS Pro / QWRT / ImmortalWrt / OpenWrt / 过渡系统）**：
     1. 检查电脑网卡路由与网段（Windows `ipconfig` / macOS `ifconfig`）。
     2. **关键防冲突检查**：如果电脑同时连着家里 `192.168.1.x` 的 Wi-Fi（家里光猫/设备常占用 `192.168.1.1` 或 `192.168.1.100`），请先提醒用户**暂时断开电脑 Wi-Fi，仅保留连接 Air6 背面黄色 LAN 口的网线（或背面白色 USB-A 口数据线）**。
     3. 直接运行无缓冲一键全自动刷机命令（务必加 `-u` 实时输出进度）：
        ```bash
        python -u flash.py -y
        ```
     4. `flash.py` 内置全环境自适应能力：
        - 自动扫描所有本地网卡网关及常用地址（`192.168.11.1`、`192.168.1.100`、`192.168.3.1`、`192.168.1.1`、`192.168.8.1` 等）以及 `USB ADB` 通道；
        - 若目标机是早期关闭了 SSH 的 AirOS Pro，会自动通过本地 HTTP 接口更新开启免密 SSH（若机器设过网页管理密码，提示用户输入一次即可）；
        - 自动生成并锁定临时 SSH 密钥权限，兼容老版 `dropbear` (`+ssh-rsa`)；
        - 路由器端 `scripts/flash_open_target.sh` 自带独立 `rootfs` 工具链（`libc.so` + `mke2fs` + `busybox`），即使旧固件是无 `mkfs.ext4` 的精简 F2FS 固件也能 100% 正常完成格式化与双槽原子刷入！
   - **通道 B（纯日版软银原厂未改机 / 变砖无法进系统的机器）**：
     原厂软银固件未开放 LAN SSH，需通过机身背面白色 **USB-A 接口**（使用 **USB-A 双公头数据线**）配合底部 **`RESET` 小孔** 进入联发科 BROM 下载模式（`VID_0E8D&PID_0003`）：
     * **Windows 电脑推荐方案（官方 SP Flash Tool V6 一步线刷）**：
       1. 运行 `python unpack_sp_flash.py`，脚本会自动将线刷包解压至纯英文根目录 `C:\Air6_SP_Flash\`（`op-original` 分支为 `C:\Air6_OP_SP_Flash\`），规避官方工具中文路径报错并自动校验全部 20 个镜像 SHA-256。
       2. 指导用户打开 **SP Flash Tool V6.2420 及以上版本 (`flash_tool.exe`)**（若用户手头是旧版 V6 报 `LIB DA not match`，指导其进入顶部菜单 `Option -> Option -> General` 取消勾选 `Check LIB DA match` 和 `Storage Life Cycle Check`）。
       3. 在 `Download-XML` 选择 `C:\Air6_SP_Flash\download_agent\flash.xml`，确认模式为 **`Download Only`**，点击 **`Download`**。
       4. 指导用户执行标准断残电三步操作：
          - ① **同时拔掉 Air6 的 12V 电源插头和背面 USB-A 线，静置 5 秒彻底断残电**（防止电脑 USB 5V 倒灌导致进不去 BROM）；
          - ② 将 **USB-A 双公头数据线** 连接电脑主板原生 USB 口与 Air6 **机身背面 USB-A 口**；
          - ③ 用取卡针**按住机身底部 `RESET` 小孔不松手**，插上 **12V 电源**，默数 **3 秒后松开**。
       5. 弹出绿色对勾 `Download Ok` 后，**先拔掉背面 USB-A 线**，再拔插 12V 电源正常开机。
     * **macOS / Linux（或免装 SP Flash Tool 命令行方案）**：
       趁电脑联网运行 `python3 flash.py --brom -y`（脚本会自动从镜像拉取 `mtkclient` 并安装 `pyusb/pyserial/pycryptodomex`，刷完 Stage-1 引导后提示插网线自动接力刷完双槽位）。

---

## 三、刷后验收标准（交付前必查）

刷机完成路由器重启（约需 60 ~ 90 秒）后，请帮用户验证：
1. **确认电脑网卡恢复自动获取 IP（DHCP）与自动获取 DNS**：
   - 检查 `ipconfig /all`：确保有线网卡处于 **DHCP 自动获取**（获取到 `192.168.1.1xx`，网关与 DNS 为 `192.168.1.100`），**切勿遗留手动静态 IP（如 `192.168.3.50` / `192.168.8.x` 未填网关/DNS 导致电脑无法上网）**；若仍停留在旧网段，帮用户执行 `ipconfig /release; ipconfig /renew`。
2. **确认 5G 全频段 (`n41` / `n78`) 与上网转发正常**：
   - 若机器此前刷过早期闭源版残留了 `/data/air6-nr/disabled` 导致只有 `n28` 没有 `n41`，最新版 `flash.py` 与开机自愈脚本会自动清除该标记并拉起 `/usr/lib/air6-nr/start.sh`（也可通过 `ssh root@192.168.1.100 "rm -f /data/air6-nr/disabled /etc/air6-nr.disabled; rmdir /tmp/air6-nr-attempted 2>/dev/null; /bin/sh /usr/lib/air6-nr/start.sh &"` 秒级修复）。
3. **访问后台与 SSH 连通性**：
   - `master` 分支：主控制台 `http://192.168.1.100/`（免密）、原生 LuCI `http://192.168.1.100/cgi-bin/luci/`（`root` 空密码）、SSH `ssh root@192.168.1.100`（`:22` 免密）、网页终端 `:7681`、测速 `:3300`。
   - `op-original` 分支：原版 LuCI `http://192.168.1.100/cgi-bin/luci/`（`root` 空密码）、原版 Modem 控制台 `http://192.168.1.100:50051/`、SSH `:22` 免密、网页终端 `:7681`。
   - 默认 Wi-Fi 7 名称：`AP_MTK_MLO` / `AP_MTK_2.4G`，初始密码：`12345678`。
