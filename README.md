# SoftBank Air6 — AirOS 真正全量开源版 v1.0.0（SP 线刷 & 一键刷机 · 全端口开放）

- **作者 ID**：**`macyoe`**
- **官方交流 QQ 群**：**`1137666723`**（刷机交流、问题反馈、固件更新欢迎加群）
- **双版本分支导航**：
  - 🌟 **`master` 默认分支（当前页）**：**AirOS 现代化一体式控制台全量开源版**（保留原生 LuCI 共存）
  - 🔹 **[`op-original` 分支](https://gitee.com/macyuo/air6-open/tree/op-original)**：**100% 原版 OpenWrt `23.05.5` (`20261109`) 原生 `Aurora` 主题 + `:50051` 原版 Modem 后台满血解锁版**（拉取命令：`git clone -b op-original --depth=1 https://gitee.com/macyuo/air6-open.git air6-op`）

> **开源声明**：本仓库已彻底移除一切加密锁与字节码混淆，实现 **100% 真正开源**！
> - **完整源码直接公开**：前后端、射频脚本与底层双基带全频段 C 引擎源码完整存放于仓库 [`src/`](./src/) 目录（[`src/webui/`](./src/webui/) Next.js 控制台源码 + [`src/backend/`](./src/backend/) 明文 Lua 后端与 5G NR 射频脚本 + [`src/fullband_runner/`](./src/fullband_runner/) 原生双基带全频段 `CA-232` C 源码）。
> - **SSH 与全调试端口默认开放**：默认开启 **SSH (`:22`)、Web 网页终端 (`:7681`)、局域网测速 Homebox (`:3300`)、Telnet (`:23`)、USB `ADB` + `RNDIS`**，并同时保留 **AirOS 现代化控制台 (`http://192.168.1.100/`)** 与 **原生 OpenWrt LuCI 后台 (`http://192.168.1.100/cgi-bin/luci/`)**（`root` 默认免密）。
> - **硬件全频段与多载波满血零阉割**：完整解锁硬件可支持的 **5G NR 全 `8` 频段（`n1 / n3 / n8 / n28 / n41 [2496–2690 MHz + PA100] / n77 / n78 / n79`）** 与 **4G LTE 全 `6` 频段（`B1 / B3 / B8 / B28 / B41 / B42`）**，搭载 **`CA-232 + MML1`** 双基带（`V86.P56` + `V109.P23`）引擎支持 **5G SA `2CC~4CC` 双向多载波聚合**（含 `n41C`、`n78C`、`n28+n41`、`n1+n78`、`n3+n78`、`n28+n78`、`n8+n41`、`n8+n78`、`n41+n79` 等），以及国内四网及全球卡即插即用、Wi-Fi 7 MLO、VoNR/VoLTE 语音通话、长短信收发与 Mihomo 分流管理。
> - **永久免费共享**：严禁任何二道贩子盗用、改名或收费倒卖！若您在闲鱼/淘宝付费购买，请立即申请退款并举报卖家！

🤖 **【官方首选 · 零门槛 0 报错】WorkBuddy (`DS 4.1`) AI 全自动傻瓜刷机保姆级教程：[AI_FLASH_GUIDE.md](./AI_FLASH_GUIDE.md)**
📖 **手动 `USB-A` SP Flash Tool V6 顶 `RESET` 线刷图文教程：[FLASH_GUIDE.md](./FLASH_GUIDE.md)**

---

## 一、方式一（官方最推荐 · 小白零门槛）：下载 WorkBuddy 使用 `DS 4.1` 全自动 AI 代刷

无需懂命令行、无需手动配 Python/SSH 环境、不怕电脑中文路径或第三方精简固件报错！本仓库已内置专用 AI 刷机安全规范 [`AGENTS.md`](./AGENTS.md)，让 **`DS 4.1`** 自动帮你检测电脑环境、识别任意路由器网段、备份原机唯一 `IMEI/校准` 至电脑并刷入双槽位满血系统：

1. **下载安装 WorkBuddy 并新建纯英文工作目录**：
   - 访问官网 **[https://www.codebuddy.cn/work/](https://www.codebuddy.cn/work/)**（备用 `https://www.workbuddy.cn/`）下载安装 **WorkBuddy**（Windows / macOS 均免费支持），微信/QQ 扫码登录并允许本地命令执行权限。
   - 在电脑磁盘根目录新建一个**纯英文无空格文件夹**（如 **`C:\Air6_Work`** 或 **`D:\Air6_Work`**，**切勿建在「桌面」或中文目录**），在 WorkBuddy 中打开该文件夹作为工作空间。
2. **切换模型为 `DS 4.1` 并粘贴一键刷机口令**：
   - 在输入框模型菜单中选择 **`DS 4.1`**（DeepSeek 4.1，Agent 模式），保持电脑连着外网，直接复制粘贴以下口令发送（*原厂未改机/救砖口令与详细要求请看 **[AI_FLASH_GUIDE.md](./AI_FLASH_GUIDE.md)***）：
   ```text
   请帮我全自动给 SoftBank Air6 刷入 AirOS 满血开源版固件（作者 macyoe）：
   1. 现在我电脑连着外网，请先检查并配好 git、Python 3 和 OpenSSH 环境，然后在当前纯英文目录执行：git clone --depth=1 https://gitee.com/macyuo/air6-open.git
   2. 克隆完成后，请先完整阅读 air6-open/AGENTS.md，严格遵守保护本机 IMEI/nvdata/nvcfg/nvram 的安全红线并校验 41 个镜像 SHA-256。
   3. 准备好后提示我断开电脑 Wi-Fi、用网线连接 Air6 背面黄色 LAN 口（或用 USB-A 双公头线连背面白色 USB-A 口）；等我回复【已连好】后执行 python flash.py -y 完成本机备份、双槽位刷入及重启验收！
   ```

---

## 二、方式二（原厂未改机 / 救砖手动线刷）：SP Flash Tool V6 `USB-A` 一步线刷

不论是**纯日版软银原厂未改机**还是**变砖救砖**（`Sercomm A901` / `DASAN A775` 通刷），只需准备一根 **USB-A 双公头数据线（公对公刷机线）**，即可使用联发科官方 **SP Flash Tool V6** 一步刷入双槽位完整系统（硬件级保护原机唯一 `IMEI / 5G 射频校准 / MAC` 不被覆盖）：

1. **双击一键生成纯英文路径 SP 线刷目录（防中文路径报错）**：
   - **Windows 双击即生成（最省心）**：下载或克隆仓库后，直接双击 **`一键生成SP线刷包_Windows双击运行.bat`**！会自动将标准线刷包解压至纯英文磁盘根目录（如 **`C:\Air6_SP_Flash\`** 或 **`D:\Air6_SP_Flash\`**），自动完成全部 20 个分区镜像 SHA-256 校验并弹窗定位 `flash.xml`！
   - **Windows PowerShell**：
     ```powershell
     git clone --depth=1 https://gitee.com/macyuo/air6-open.git; if ($?) { python air6-open/unpack_sp_flash.py }
     ```
   - **Windows CMD**：
     ```bat
     git clone --depth=1 https://gitee.com/macyuo/air6-open.git && python air6-open/unpack_sp_flash.py
     ```
2. **加载并一步刷入**：
   - 打开 **SP Flash Tool V6.2420 及以上版本 (`flash_tool.exe`)**（若用旧版 V6 提示 `LIB DA not match`，在 `Option -> Option -> General` 取消勾选 `Check LIB DA match` 与 `Storage Life Cycle Check` 即可）-> 在第一行 `Download-XML` 选择生成的纯英文路径 `C:\Air6_SP_Flash\download_agent\flash.xml`；
   - 确认模式为默认的 **`Download Only`**（**严禁选 `Format All`！**）-> 点击左上角 **`Download`**；
   - **同时拔掉 Air6 的 12V 电源线与 USB-A 线静置 5 秒断残电 -> 将 USB-A 双公头数据线插在机身背面 `USB-A` 接口与电脑之间 -> 用卡针顶住底部 `RESET` 小孔不松手并插上 12V 电源，3 秒后松开**，进度条走完弹出绿色对勾 `√` 即一步完成！

---

## 三、方式三（已改机手动直刷）：AirOS Pro / QWRT / OpenWrt 双击脚本一键通刷

不论机器当前运行的是 **AirOS Pro（含旧版未开 SSH 机型）**、**QWRT** 还是 **OpenWrt**，**全机型零拦截无差别放行**！插背面 LAN 网线（或插背面 USB-A 数据线走 ADB 通道）即可一键自动备份原机唯一校准至电脑 `device_backups/` 并刷入双槽位满血开源系统（刷后 SSH `:22` 免密默认开启）：

- **Windows 傻瓜双击运行（最省心）**：
  克隆或下载解压仓库后，直接双击运行根目录下的 **`一键刷入AirOS开源版_Windows双击运行.bat`** 按回车即可！
- **Windows PowerShell 一行全自动命令（支持首次安装与重复更新重跑）**：
  ```powershell
  if (!(Test-Path air6-open\.git)) { git clone --depth=1 https://gitee.com/macyuo/air6-open.git }; git -C air6-open fetch --depth=1 origin master; git -C air6-open reset --hard FETCH_HEAD; python -u air6-open/flash.py -y
  ```
- **macOS / Linux（终端一行全自动命令）**：
  ```bash
  [ -d air6-open/.git ] || git clone --depth=1 https://gitee.com/macyuo/air6-open.git; git -C air6-open fetch --depth=1 origin master && git -C air6-open reset --hard FETCH_HEAD && python3 -u air6-open/flash.py -y
  ```

---

## 四、刷后默认后台与全开放端口一览

| 服务 / 入口 | 默认地址 / 端口 | 默认账号密码 |
| :--- | :--- | :--- |
| **AirOS 主管理控制台** | `http://192.168.1.100/`（兼容 `http://192.168.3.1/`） | 默认免密直进（可自行设密） |
| **OpenWrt 原生 LuCI 后台** | `http://192.168.1.100/cgi-bin/luci/` | 用户名 `root`，**密码留空** |
| **SSH 远程终端** | `ssh root@192.168.1.100`（端口 `22`） | 用户名 `root`，**免密直连** |
| **Web 网页终端 (`ttyd`)** | `http://192.168.1.100:7681` | 自动以 `root` 登录 |
| **局域网测速 (`Homebox`)** | `http://192.168.1.100:3300` | 免密直接使用 |
| **分流面板 (`Zashboard`)** | `http://192.168.1.100:9090/ui/zashboard` | 开启分流引擎后可用 |
| **USB 调试接口** | 背面 `USB-A` 口（`ADB` + `RNDIS`） | `adb shell` 免密 root |
| **默认 Wi-Fi 7** | `AP_MTK_MLO` / `AP_MTK_2.4G` | 初始密码：**`12345678`** |

---

## 五、仓库目录结构说明

- [`AI_FLASH_GUIDE.md`](./AI_FLASH_GUIDE.md) / [`AGENTS.md`](./AGENTS.md)：WorkBuddy (`DS 4.1`) 全自动 AI 刷机详细教程与 AI 硬件安全执行规范

- [`src/webui/`](./src/webui/)：AirOS 前端控制台完整源码（Next.js + React + TypeScript + Tailwind CSS）
- [`src/backend/`](./src/backend/)：路由器端明文 Lua CGI 后端（`air6-api.lua`）、VoNR 实时音频流守护进程与 5G NR 全频段启动/巡检脚本（`start.sh`、`air6-netwatch.sh`）
- [`src/fullband_runner/`](./src/fullband_runner/)：双基带（`V86.P56` + `V109.P23`）原生全频段（5G `8` 频段 + 4G `6` 频段）与 `CA-232 + MML1` 多载波聚合 C 引擎源码
- [`flash.py`](./flash.py) / [`scripts/`](./scripts/)：跨平台一键自动备份与双槽位原子刷机程序
- [`unpack_sp_flash.py`](./unpack_sp_flash.py) / [`tools/spft/`](./tools/spft/)：官方 SP Flash Tool V6 标准线刷包生成工具与 `MT6990_AirOS_scatter.xml` 分区表
- [`images/`](./images/) & [`overlay/`](./overlay/) & [`nvdata_patch/`](./nvdata_patch/)：原厂 RSA 签名双槽位基带（`V109.P23` + `V86.P56`）、无加密全开放系统镜像与射频校准继承表
