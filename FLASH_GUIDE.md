# SoftBank Air6 — AirOS 全量开源版 SP Flash Tool (`USB-A`) 顶 RESET 一键线刷教程

- **系统版本**：**AirOS 真正全量开源版 v1.0.0**（无任何加密锁 · 明文源码公开 · SSH / Web终端 / LuCI / ADB 全端口默认开放）
- **作者 ID**：**`macyoe`**
- **官方交流 QQ 群**：**`1137666723`**
- **适用硬件**：SoftBank Air Terminal 6 全系（**Sercomm A901** / **DASAN A775** 硬件通刷，内置 `DRDI Set 8` 自动修正）
- **开源仓库**：[https://gitee.com/macyuo/air6-open](https://gitee.com/macyuo/air6-open)

> [!IMPORTANT]
> **全量开源声明与本机唯一串号/校准零风险保护**
> 1. 本固件向全网玩家**永久免费开源共享**（完整前后端源码见仓库 [`src/`](./src/) 目录，SSH `:22`、LuCI、Web 终端 `:7681`、ADB 全部默认打开），保留作者 **`macyoe`** 署名，**严禁任何二道贩子改名或收费倒卖**！官方交流 QQ 群：**`1137666723`**。
> 2. 本 SP 线刷包在 `MT6990_AirOS_scatter.xml` 中已将 `preloader`、`nvcfg`（原厂 MAC）、`nvdata`（本机硬件加密 `IMEI` 与 `NL05_003` 出厂 5G 射频校准）、`protect1/2`、`nvram` 严格锁定为 **`PROTECTED`（不刷写）**。只要保持默认的 **`Download Only`** 模式，**100% 保留每台机器独有的原厂串号、MAC 与射频校准**，绝不丢串号！

---

## 一、刷机方式怎么选？（强烈首选 WorkBuddy + `DS 4.1` AI 代刷！）

> [!TIP]
> **零基础 / 怕报错强烈推荐先看 👉 [《WorkBuddy (`DS 4.1`) AI 全自动傻瓜刷机保姆级教程 (AI_FLASH_GUIDE.md)》](./AI_FLASH_GUIDE.md)**
> 下载免费的腾讯 **WorkBuddy**（`https://www.codebuddy.cn/work/`），新建 `C:\Air6_Work` 纯英文工作目录并切换为 **`DS 4.1`** 模型，复制粘贴教程里的现成口令，AI 即可自动帮你配好环境、规避所有路径/驱动/精简固件坑并全程代刷！

| 你的机器状态 / 电脑系统 | 推荐刷机方式 | 需要准备的工具 | 特点 |
| :--- | :--- | :--- | :--- |
| **所有用户 / 任意状态（最推荐！）** | **首选：[WorkBuddy (`DS 4.1`) AI 全自动代刷](./AI_FLASH_GUIDE.md)** | 电脑 + 网线（原厂未改机另备 USB-A 双公头线 + 卡针） | **0 命令行门槛、自动排障、自动备份原机校准** |
| **原厂未改机 / 变砖救砖手动线刷**（Windows / Linux） | **手动方式一：官方 `SP Flash Tool V6` 接背面 `USB-A` 顶 `RESET` 一步线刷** | 电脑 + **USB-A 双公头刷机数据线** + 取卡针 | 免拆胶垫一步到位直进系统 |
| **已改机手动直刷**（AirOS Pro / QWRT / OpenWrt） | **手动方式二：插网线双击运行脚本或 `flash.py -y`** | 电脑 + **1 根网线** | 免顶 `RESET`，2 分钟全自动备份校准并刷完双槽位 |
| **macOS 电脑刷原厂未改机** | **手动方式三：运行 `flash.py --brom -y` 引导刷入** | Mac + **USB-A 双公头数据线** + 网线 + 取卡针 | 纯命令行跨平台完成引导与全量刷入 |

```mermaid
flowchart TD
    Start["准备待刷 SoftBank Air6"] --> Mode{"选择刷机方式"}
    Mode -- "方式一（最推荐）：SP Flash Tool V6 一步线刷" --> Unpack["1. 解压 SP 线刷包（或运行 unpack_sp_flash.py）"]
    Unpack --> LoadXML["2. 打开 SP Flash Tool V6 加载 download_agent/flash.xml"]
    LoadXML --> ClickDL["3. 确认模式为 Download Only，点击顶部 Download"]
    ClickDL --> ColdOff["4. 同时拔掉 Air6 电源线与 USB-A 线静置 5 秒断残电"]
    ColdOff --> HoldRes["5. 插好机身背面 USB-A 双公头数据线 -> 卡针顶住底部 RESET 孔插 12V 电源 3 秒松开"]
    HoldRes --> GreenOK["6. 进度条走完弹出绿色对勾 √ -> 拔掉 USB-A 线重插电源开机"]
    Mode -- "方式二：已开 SSH 机器网线直刷" --> LanCmd["插背面 LAN 网线运行 python air6-open/flash.py -y"]
    GreenOK --> BootAirOS["开机直进 http://192.168.1.100（SSH :22 / LuCI / :7681 全开放）"]
    LanCmd --> BootAirOS
```

---

## 二、方式一（重点）：官方 SP Flash Tool V6（`USB-A` 口）顶 `RESET` 一步线刷教程

软银 Air6 **无需拆机、无需撕任何胶垫**！直接使用一根 **USB-A 双公头刷机线（公对公数据线）** 连接机身背面的 **USB-A 接口**，配合联发科官方 **SP Flash Tool V6** 一次即可将 `Slot A + Slot B` 双槽位完整开源系统刷入！

### 第 1 步：准备驱动、SP Flash Tool V6 与线刷包

1. **安装联发科官方串口驱动（Windows 仅首次需要）**：
   - 下载并安装 **MTK USB VCOM Driver**（支持识别 `MediaTek USB Port VID_0E8D&PID_0003`；使用官方 SP Flash Tool **不需要**安装 UsbDk）。
2. **准备联发科官方刷机工具 `SP Flash Tool V6`**：
   - 请务必使用 **`SP Flash Tool V6.2420` 及以上版本**（如 `SP_Flash_Tool_V6.2424` ~ `V6.2448` Win64 版，主程序为 `flash_tool.exe`；老旧 V5 版本不支持 `flash.xml`）。
   - **兼容旧版 V6 提示**：若你手头是较早的 `V6.22xx ~ V6.2404` 提示 `LIB DA not match`，只需点击顶部菜单 **`Option -> Option -> General`**，**取消勾选 `Check LIB DA match` 与 `Storage Life Cycle Check`** 即可正常刷入！
3. **一键生成纯英文路径 SP 线刷包目录（防中文路径报错）**：
   - **Windows 最简方式**：直接双击仓库内的 **`一键生成SP线刷包_Windows双击运行.bat`**！脚本会自动将线刷包解压至纯英文磁盘根目录（如 **`C:\Air6_SP_Flash\`** 或 **`D:\Air6_SP_Flash\`**，彻底规避把包放「桌面/中文目录」导致的官方工具报错），自动校验全部 20 个镜像完整性并弹窗定位到 `flash.xml`！
   - 或在命令行运行：
     ```powershell
     git clone --depth=1 https://gitee.com/macyuo/air6-open.git; if ($?) { python air6-open/unpack_sp_flash.py }
     ```
   - *注意：若使用群文件的独立 SP 压缩包，也请务必解压到 `C:\Air6_SP_Flash` 等**纯英文无空格路径**下，切勿放在中文目录！*

---

### 第 2 步：准备 `USB-A` 双公头数据线与取卡针

1. 准备一根 **USB-A 公对公刷机数据线**（两端均为标准 USB-A 大口，务必带数据通信线芯）。
2. 找到机身背面的白色 **USB-A 接口** 以及机身底部的 **`RESET` 复位小孔**。
3. 电脑端建议优先插在**机箱后置主板原生 USB 口**上，避免劣质扩展坞供电不稳。

---

### 第 3 步：在 SP Flash Tool V6 中加载 `flash.xml` 并点击 Download

1. 双击打开 `flash_tool.exe`（SP Flash Tool V6）。
2. 点击第一行 **`Download-XML`** 右侧的 **`Choose`** 按钮，进入线刷包内的 **`download_agent`** 文件夹，选中 **`flash.xml`** 打开：
   - 工具会自动加载解锁策略版 `DA_BR.bin` 与 `MT6990_AirOS_scatter.xml`；
   - 下方列表会自动勾选 `misc`、`mcf1/2`、`md1img_a/b`、`boot_a/b`、`rootfs_a/b`、`qraw`（Set 8）、`user_data` 共 33 个分区，而 `preloader`、`nvdata`、`nvcfg`、`nvram` 均保持未勾选保护状态。
3. 确认中间下拉框模式为默认的 **`Download Only`**！

> [!CAUTION]
> **严禁切换为 `Format All + Download` 或手动点 `Format`！** 整片格式化会擦除你机器独有的出厂 `IMEI` 与 5G 射频校准分区！务必全程保持默认的 **`Download Only`**！

4. 点击软件左上角绿色的 **`Download`** 按钮（此时软件进入等待设备上电握手状态）。

---

### 第 4 步：按标准三步手法“接 `USB-A` 顶住 `RESET` 插电”，一步刷完！

1. **动作 ①（彻底断残电 — 最关键避坑！）**：
   确认 Air6 的 **12V 电源插头** 和 **背面 USB-A 双公头线** **同时处于拔下状态**，静置 **5 秒钟** 让主板电容彻底放空！（*注意：若 USB-A 线还插在电脑上，电脑 5V 会倒灌维持芯片供电，此时只拔插电源按 `RESET` 无法进入 BROM 刷机模式！*）
2. **动作 ②（插好背面 USB-A 线）**：
   将 **USB-A 双公头数据线** 一端插电脑 USB 口，另一端插入 Air6 **机身背面 USB-A 接口**（此时先不插电源）。
3. **动作 ③（顶住底部 `RESET` 插 12V 电源）**：
   用取卡针伸入机身底部 `RESET` 小孔**按住微动开关不松手**，另一只手插上 **12V 电源插头**，默数 **3 秒后松开卡针**。
4. 此时 SP Flash Tool V6 底部进度条会立刻开始飞速走动（红条握手 -> 紫/黄条高速写入双槽位固件，全程约 **60 ~ 110 秒**，期间切勿碰线或断电）。
5. 当屏幕正中央弹出绿色对勾 **`Download Ok` (`√`)** 时，刷机即 100% 完成！
6. **先拔掉背面 USB-A 数据线**，再**拔掉 12V 电源线等 3 秒重新插上开机**！
   - 首次开机约需 **60 ~ 90 秒**（自动初始化 `256MB /data` + `2.6GB /overlay`、备份原机出厂校准至 `/data/factory_unit_backup/` 并注入 `NL06_001` 与 `NLCA_001` 满血多载波表）；
   - 启动完成后连网线或连 Wi-Fi（`AP_MTK_MLO`，密码 `12345678`）即可直接进入 **`http://192.168.1.100`**！

---

## 三、方式二：已刷 AirOS Pro / QWRT / OpenWrt 机器 —— 双击一键全自动通刷

若你的 Air6 当前运行 **AirOS Pro（含未开启 SSH 的旧版本，脚本会自动更新打开 SSH）**、**QWRT** 或 **OpenWrt**（全机型零拦截放行，自动识别任意修改过的网关 IP，并支持网线或背面 `USB-A` ADB 免网线直刷）：

- **Windows 双击即刷**：打开仓库目录，直接双击 **`一键刷入AirOS开源版_Windows双击运行.bat`** 按回车即可全自动完成备份、刷写与重启校验！
- **Windows PowerShell**：
  ```powershell
  git clone --depth=1 https://gitee.com/macyuo/air6-open.git; if ($?) { python air6-open/flash.py -y }
  ```
- **Windows CMD**：
  ```bat
  git clone --depth=1 https://gitee.com/macyuo/air6-open.git && python air6-open/flash.py -y
  ```
- **macOS / Linux（支持双击 `一键刷入AirOS开源版_Mac双击运行.command`）**：
  ```bash
  git clone --depth=1 https://gitee.com/macyuo/air6-open.git && python3 air6-open/flash.py -y
  ```

---

## 四、刷后默认信息与全开放端口指南

| 项目 / 服务 | 默认地址与参数说明 |
| :--- | :--- |
| **AirOS 主控制台** | `http://192.168.1.100/`（兼容备用地址 `http://192.168.3.1/`，默认免密直进） |
| **OpenWrt 原生 LuCI** | `http://192.168.1.100/cgi-bin/luci/`（用户名 `root`，密码留空直接登录） |
| **SSH 终端 (`:22`)** | `ssh root@192.168.1.100`（默认开启，免密直接登录 root） |
| **Web 网页终端 (`:7681`)** | `http://192.168.1.100:7681`（浏览器直接打开 Linux root 命令行） |
| **局域网测速 (`:3300`)** | `http://192.168.1.100:3300`（内置 Homebox 内网千兆/Wi-Fi 7 测速） |
| **USB 调试 (`ADB`)** | 接背面 `USB-A` 口即可直接 `adb shell` 免密进入 |
| **默认 Wi-Fi 7** | `AP_MTK_MLO`（5G/MLO）与 `AP_MTK_2.4G`，初始密码均为 **`12345678`** |
| **支持网络频段** | **5G NR（共 8 频段）**：`n1` (2100MHz) / `n3` (1800MHz) / `n8` (900MHz) / `n28` (700MHz) / `n41` (2496–2690 MHz 满血扩频 + PA100) / `n77` / `n78` / `n79`（`CA-232` 支持 `n1+n78`、`n28+n41`、`n3+n78`、`n8+n41`、`n8+n78` 等 `2CC~4CC` 双向载波聚合）<br>**4G LTE（共 6 频段）**：`B1` / `B3` / `B8` / `B28` / `B41` / `B42` |
| **官方交流 QQ 群** | **`1137666723`**（作者 ID：`macyoe`） |

---

## 五、常见问题排错（FAQ）

### 1. 点击 `Download` 后顶住 `RESET` 插电，SP Flash Tool 没反应？
- **检查是否彻底断残电**：必须把 **12V 电源线和背面 USB-A 线同时拔下等 5 秒**，再插 USB-A -> 按住底部 `RESET` -> 插电源！失败重试时若没拔 USB-A 线只拔电源，5V 倒灌会导致进不去 BROM 模式。
- **检查数据线与驱动**：打开 Windows「设备管理器 -> 端口 (COM 和 LPT)」，顶住 `RESET` 插电瞬间应出现 `MediaTek USB Port (COMx)`。若无反应，请确认使用的是带数据线的 **USB-A 双公头线** 并已安装 MTK VCOM 驱动。

### 2. SP Flash Tool 报错排查（`PMT changed` / `Load xml failed` / `LIB DA not match`）
- **提示 `Load xml failed` / `Open DA file failed` / `Scatter invalid`**：这是因为把线刷包放在了含**中文或空格**的路径（如 `桌面\新建文件夹`）或误用了旧版 **V5** 工具。请双击 `一键生成SP线刷包_Windows双击运行.bat` 自动生成到纯英文目录（如 `C:\Air6_SP_Flash\download_agent\flash.xml`），并使用 **SP Flash Tool V6** 打开。
- **提示 `LIB DA not match`**：请升级至 **`SP Flash Tool V6.2420+`**，或在顶部菜单 **`Option -> Option -> General`** 中取消勾选 **`Check LIB DA match`** 与 **`Storage Life Cycle Check`**。
- **提示 `PMT changed for the ROM`**：请执行 `git pull` 拉取最新仓库并重新运行 `unpack_sp_flash.py`（最新版已将 `user_data` 设为官方原生 `NEEDRESIZE` 模式，在 `Download Only` 模式下 100% 免格式化直刷通过）。

### 3. 刷完开机后一定要拔掉 USB-A 双公头线吗？
是的！刷完弹出绿色对勾后请**先拔掉背面 USB-A 线**再重插电源正常启动，避免电脑 USB 供电影响路由器冷启动复位。

### 4. 刷完后访问 `192.168.1.100` 提示密码不对或进不去？
1. **排查家里光猫 `.100` 撞 IP**：国内大多数光猫（`192.168.1.1`）默认从 `.100` 开始分配第一台设备 IP。如果电脑同时连着家里 Wi-Fi，浏览器打开 `192.168.1.100` 实际会进到家里别的设备！**请先断开电脑 Wi-Fi 仅插 Air6 网线**（或将电脑网卡设为 `192.168.3.x` 访问防冲突网关 `http://192.168.3.1/`）。
2. **排查旧闭源固件 `/overlay` 残留**：如果机器之前刷过带密码的闭源版，在 SP Flash Tool 线刷时**必须保持勾选列表最下方的 `user_data` 分区**（切勿手动取消勾选！若之前没勾导致旧密码锁残留，单独勾选 `user_data` 补刷一次 `userdata_init.img`，或重新拉取最新仓库线刷即可自动清除旧锁）。
