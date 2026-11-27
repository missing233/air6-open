# SoftBank Air6 — 原版 OpenWrt 23.05.5 (`20261109` 更新版) 满血解锁固件（`op-original` 分支）

- **作者 ID**：**`macyoe`**
- **官方交流 QQ 群**：**`1137666723`**（刷机交流、问题反馈、固件更新欢迎加群）
- **分支说明**：
  - 当前为 **`op-original` 分支（100% 原汁原味 OpenWrt `23.05.5` 原生 `Aurora` 主题 + `:50051` 原版蓝色 `Modem 管理系统`）**；
  - 若需 **AirOS 现代化一体式控制台版本**，请切换至本仓库默认 [`master`](https://gitee.com/macyuo/air6-open/tree/master) 分支。

> **版本亮点（原版界面 · 底层满血 · 无任何加密锁）**：
> - **100% 未魔改原版 OP 界面**：完整保留 `FWUPDATE_VERSION=202611091234` 原生 **Aurora** 主题（`http://192.168.1.100/cgi-bin/luci/`）与原生 `24.9 MB` 新版 **Modem 管理系统**（`http://192.168.1.100:50051/`，已预置国内 `223.5.5.5` 联网检测修复）。
> - **底层全频段与多载波满血解锁**：内置原厂 RSA 签名双槽位基带（`Slot B: V86.P56` + `Slot A: V109.P23`）、`DRDI Set 8`、**5G NR 全 `8` 频段（`n1 / n3 / n8 / n28 / n41 [2496–2690 MHz + PA100] / n77 / n78 / n79`）**、**4G LTE 全 `6` 频段（`B1 / B3 / B8 / B28 / B41 / B42`）**、`CA-232 + MML1` **5G SA `2CC~4CC` 双向载波聚合**（新增 `n1+n78`、`n8+n78`、`n8+n41` 等跨频聚合）、国内四网及全球卡免配自动拨号与软银网络锁自动官解。
> - **SSH 与全端口免密全开**：默认开启 **SSH (`:22`)、Modem 后台 (`:50051`)、Web 终端 `ttyd` (`:7681`)、局域网测速 `Homebox` (`:3300`)、Telnet (`:23`)、OpenClash 面板与背面 `USB-A` 口 `ADB`**（`root` 默认空密码免密登录）。
> - **永久免费共享**：严禁任何二道贩子改名或收费倒卖！

🤖 **【官方首选 · 零门槛 0 报错】WorkBuddy (`DS 4.1`) AI 全自动傻瓜刷机保姆级教程：[AI_FLASH_GUIDE.md](./AI_FLASH_GUIDE.md)**
📖 **手动 `USB-A` SP Flash Tool V6 顶 `RESET` 线刷图文教程：[FLASH_GUIDE.md](./FLASH_GUIDE.md)**

---

## 一、方式一（官方最推荐 · 小白零门槛）：下载 WorkBuddy 使用 `DS 4.1` 全自动 AI 代刷

无需懂命令行、无需手动配 Python/SSH 环境、不怕电脑中文路径或第三方精简固件报错！本仓库已内置专用 AI 刷机安全规范 [`AGENTS.md`](./AGENTS.md)，让 **`DS 4.1`** 自动帮你检测电脑环境、识别任意路由器网段、备份原机唯一 `IMEI/校准` 至电脑并刷入原版 OP 满血系统：

1. **下载安装 WorkBuddy 并新建纯英文工作目录**：
   - 访问官网 **[https://www.codebuddy.cn/work/](https://www.codebuddy.cn/work/)**（备用 `https://www.workbuddy.cn/`）下载安装 **WorkBuddy**（Windows / macOS 均免费支持），微信/QQ 扫码登录并允许本地命令执行权限。
   - 在电脑磁盘根目录新建一个**纯英文无空格文件夹**（如 **`C:\Air6_Work`** 或 **`D:\Air6_Work`**，**切勿建在「桌面」或中文目录**），在 WorkBuddy 中打开该文件夹作为工作空间。
2. **切换模型为 `DS 4.1` 并粘贴一键刷机口令**：
   - 在输入框模型菜单中选择 **`DS 4.1`**（DeepSeek 4.1，Agent 模式），保持电脑连着外网，直接复制粘贴以下口令发送（*原厂未改机/救砖口令与详细要求请看 **[AI_FLASH_GUIDE.md](./AI_FLASH_GUIDE.md)***）：
   ```text
   请帮我全自动给 SoftBank Air6 刷入 op-original 分支的原版 OpenWrt 23.05.5 满血解锁版固件（作者 macyoe）：
   1. 现在我电脑连着外网，请先检查并配好 git、Python 3 和 OpenSSH 环境，然后在当前纯英文目录执行：git clone -b op-original --depth=1 https://gitee.com/macyuo/air6-open.git air6-op
   2. 克隆完成后，请先完整阅读 air6-op/AGENTS.md，严格遵守保护本机 IMEI/nvdata/nvcfg/nvram 的安全红线并校验 41 个镜像 SHA-256。
   3. 准备好后提示我断开电脑 Wi-Fi、用网线连接 Air6 背面黄色 LAN 口；等我回复【已连好】后进入 air6-op 执行 python flash.py -y 完成本机备份、双槽位刷入及重启验收！
   ```

---

## 二、方式二（原厂未改机 / 救砖手动线刷）：SP Flash Tool V6 `USB-A` 一步线刷

不论是**日版软银原厂未改机**还是**救砖**（`Sercomm A901` / `DASAN A775` 通刷），只需一根 **USB-A 双公头数据线（公对公刷机线）** 即可一步刷入原版 OP 满血系统（硬件级跳过保护本机唯一 `IMEI / 5G 校准 / MAC`）：

1. **双击一键生成纯英文路径 SP 线刷目录（防中文路径报错）**：
   - **Windows 双击即生成（最省心）**：拉取 `op-original` 分支后，直接双击 **`一键生成SP线刷包_Windows双击运行.bat`**！会自动将标准线刷包解压至纯英文磁盘根目录（如 **`C:\Air6_OP_SP_Flash\`** 或 **`D:\Air6_OP_SP_Flash\`**），自动完成全部 20 个分区镜像 SHA-256 校验并弹窗定位 `flash.xml`！
   - **Windows PowerShell**：
     ```powershell
     git clone -b op-original --depth=1 https://gitee.com/macyuo/air6-open.git air6-op; if ($?) { python air6-op/unpack_sp_flash.py }
     ```
   - **Windows CMD**：
     ```bat
     git clone -b op-original --depth=1 https://gitee.com/macyuo/air6-open.git air6-op && python air6-op/unpack_sp_flash.py
     ```
2. **加载并一步刷入**：
   - 打开 **SP Flash Tool V6.2420 及以上版本 (`flash_tool.exe`)**（若用旧版 V6 提示 `LIB DA not match`，在 `Option -> Option -> General` 取消勾选 `Check LIB DA match` 与 `Storage Life Cycle Check` 即可）-> `Download-XML` 选择生成的纯英文路径 `C:\Air6_OP_SP_Flash\download_agent\flash.xml`；
   - 保持默认 **`Download Only`**（**严禁选 `Format All`！**）-> 点击 **`Download`**；
   - **同时拔掉 12V 电源线与 USB-A 线静置 5 秒 -> 将 USB-A 双公头数据线连接机身背面 `USB-A` 口与电脑 -> 卡针顶住底部 `RESET` 小孔插上 12V 电源 3 秒松开**，进度条走完弹出绿色对勾 `√` 即一步完成！

---

## 三、方式三（已改机手动直刷）：AirOS Pro / QWRT / OpenWrt 双击脚本一键通刷原版 OP

不论机器当前运行的是 **AirOS Pro（含旧版未开 SSH 机型）**、**QWRT** 还是 **OpenWrt**，全机型零拦截无差别放行！插背面 LAN 网线（或插背面 USB-A 数据线走 ADB 通道）即可一键自动备份原机校准至电脑 `device_backups/` 并无损刷入原版 OP：

- **Windows 傻瓜双击运行**：直接双击运行根目录下的 **`一键刷入AirOS开源版_Windows双击运行.bat`** 按回车即可！
- **Windows PowerShell**：
  ```powershell
  git clone -b op-original --depth=1 https://gitee.com/macyuo/air6-open.git air6-op; if ($?) { python air6-op/flash.py -y }
  ```
- **macOS / Linux（支持双击 `一键刷入AirOS开源版_Mac双击运行.command`）**：
  ```bash
  git clone -b op-original --depth=1 https://gitee.com/macyuo/air6-open.git air6-op && python3 air6-op/flash.py -y
  ```

---

## 四、刷后默认登录与全开放端口一览

| 服务 / 入口 | 默认地址 / 端口 | 默认账号密码 |
| :--- | :--- | :--- |
| **原版 OpenWrt LuCI 后台（Aurora 主题）** | `http://192.168.1.100/`（自动跳转 `/cgi-bin/luci/`，兼容 `192.168.3.1`） | 用户名 `root`，**密码留空** |
| **原版 Modem 管理系统 (`wind-server`)** | `http://192.168.1.100:50051/`（LuCI 点击 `Modem` 菜单直达） | 免密直进 |
| **SSH 远程终端** | `ssh root@192.168.1.100`（端口 `22`） | `root` / **免密直连** |
| **Web 网页终端 (`ttyd`)** | `http://192.168.1.100:7681` | 自动 `root` 登录 |
| **局域网测速 (`Homebox`)** | `http://192.168.1.100:3300` | 免密直接使用 |
| **USB 调试接口** | 背面 `USB-A` 口（`ADB` + `RNDIS`） | `adb shell` 免密 root |
| **默认 Wi-Fi 7** | `AP_MTK_MLO` / `AP_MTK_2.4G` | 初始密码：**`12345678`** |
