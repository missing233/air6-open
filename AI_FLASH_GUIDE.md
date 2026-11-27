# SoftBank Air6 — WorkBuddy (`DS 4.1`) AI 全自动傻瓜刷机保姆级教程（官方最推荐）

- **适用固件**：**AirOS 真正全量开源版（`master`）** & **原版 OpenWrt 23.05.5 满血版（`op-original`）**
- **推荐工具**：**腾讯 WorkBuddy 桌面智能体 + `DS 4.1` 模型**
- **作者 ID**：**`macyoe`**  |  **官方交流 QQ 群**：**`1137666723`**
- **适用机型**：SoftBank Air Terminal 6 全系（**Sercomm A901** / **DASAN A775** 100% 通刷，内置 `DRDI Set 8` 自动修正）

> [!TIP]
> **为什么强烈推荐用 WorkBuddy (`DS 4.1`) AI 刷机？**
> 以前手工刷机时，很多朋友会卡在「电脑没装 Python / Git」、「Windows 批处理编码报错」、「SSH 密钥权限不对」、「路由器改过 `192.168.8.1` / `192.168.11.1` 找不到后台」、「精简固件缺 `mkfs.ext4`」或「SP 线刷包放中文桌面报错」。
>
> 现在我们已在仓库内置了完整的 **AI 自动刷机规范（[`AGENTS.md`](./AGENTS.md)）**！你只需下载安装免费的 **WorkBuddy**，切换为 **`DS 4.1`** 模型，复制粘贴下面的一段话，**AI 就会像一位坐在你电脑前的专业工程师一样：自动帮你配好环境、自动识别路由器网段、自动备份你机器独有的串号/校准到电脑、全自动刷入双槽位满血固件并完成验收！** 全程一行代码都不用自己敲！

---

## 一、刷机前准备要求（硬件与环境清单）

开始前请花 1 分钟对照确认以下 4 项准备就绪：

| 准备项 | 具体要求说明 |
| :--- | :--- |
| **1. 电脑系统** | **Windows 10 / Windows 11（64位）** 或 **macOS** 电脑，刷机前保持电脑可正常上网（先让 AI 下载刷机包与环境）。 |
| **2. 连接线材（二选一）** | • **已改机状态**（当前是 AirOS Pro / QWRT / OpenWrt / 任意过渡包）：准备 **1 根普通网线**（一端插电脑，另一端稍后插 Air6 背面**黄色 LAN 口**），或 **1 根 USB-A 双公头数据线**。<br>• **日版软银原厂未改机 / 救砖状态**：必须准备 **1 根带数据传输功能的 USB-A 双公头刷机线（两端都是标准大扁口 USB-A，不能用纯充电线）** + **1 根取卡针**（顶底部 `RESET` 孔用）+ **1 根网线**。 |
| **3. 电源与防断电** | 请使用路由器原装 **12V 电源适配器** 插紧供电，在 AI 提示“刷写完成”前**严禁拔电或拔线**。 |
| **4. 防光猫撞 IP 注意事项** | **步骤顺序要记牢**：第 1 步先保持电脑连着家里 Wi-Fi/宽带，让 WorkBuddy 把刷机包下载完；等 AI 提示你连接路由器开刷时，**再断开电脑 Wi-Fi、只插 Air6 网线**（避免家里光猫的 `192.168.1.100` 与路由器撞 IP）。 |

---

## 二、第 1 步：下载安装 WorkBuddy 并开启 `DS 4.1` 模型

```mermaid
flowchart LR
    A["1. 下载安装 WorkBuddy"] --> B["2. 微信/QQ 扫码登录"]
    B --> C["3. 新建 C:\\Air6_Work 纯英文工作目录并打开"]
    C --> D["4. 模型切换为 DS 4.1"]
    D --> E["5. 粘贴下方一键刷机口令，AI 全程代刷！"]
```

1. **下载安装 WorkBuddy 客户端**：
   - 打开浏览器访问官方下载页：**[https://www.codebuddy.cn/work/](https://www.codebuddy.cn/work/)**（或备用地址 `https://www.workbuddy.cn/`）。
   - **Windows 用户**下载 `WorkBuddySetup.exe` 双击安装；**macOS 用户**下载 `WorkBuddy.dmg` 拖入「应用程序」。
2. **扫码登录与权限授权**：
   - 打开 WorkBuddy，使用 **微信 / QQ** 扫码即可免费登录。
   - 首次进入若弹出「文件夹访问权限」或「终端命令执行权限」提示，请全部点击 **允许（Allow）**。
3. **创建纯英文工作空间（避坑关键！）**：
   - 在电脑磁盘根目录新建一个**纯英文、无空格**的空文件夹：
     * Windows 示例：**`C:\Air6_Work`** 或 **`D:\Air6_Work`**（**切勿建在「桌面」或中文路径下！**）
     * macOS 示例：**`~/Air6_Work`**
   - 在 WorkBuddy 界面点击 **「打开文件夹 / 选择工作空间 (Workspace)」**，选中这个 `Air6_Work` 文件夹。
4. **切换大模型为 `DS 4.1`**：
   - 在 WorkBuddy 对话输入框旁边的**模型选择菜单**中，点击切换为 **`DS 4.1`**（DeepSeek 4.1），并确保处于可执行本地命令的 **Agent（智能体）模式**。

---

## 三、第 2 步：复制粘贴「AI 一键刷机口令」（三选一，直接发给 DS 4.1）

请根据你的**路由器当前状态**和**想刷的版本**，直接完整复制对应方框里的话，粘贴到 WorkBuddy (`DS 4.1`) 对话框回车发送即可！

### 方案 A（最常用）：机器已刷过任意固件（AirOS Pro / QWRT / OpenWrt） -> 一键通刷【AirOS 现代化控制台满血开源版】

> 适用：机器能进任意后台（不论当前是 `192.168.11.1`、`192.168.1.100`、`192.168.8.1`、`192.168.1.1` 还是未开 SSH 的旧版 AirOS Pro）。先让电脑保持联网，发送以下口令：

```text
请帮我全自动给 SoftBank Air6 刷入 AirOS 满血开源版固件（作者 macyoe）：
1. 现在我电脑连着外网，请先检查我电脑有没有安装 git、Python 3 和 OpenSSH（缺什么请直接帮我自动装好），然后在当前纯英文目录拉取/同步最新仓库（若已存在则 fetch + reset --hard FETCH_HEAD，切勿用 git pull）：if (!(Test-Path air6-open\.git)) { git clone --depth=1 https://gitee.com/macyuo/air6-open.git }; git -C air6-open fetch --depth=1 origin master; git -C air6-open reset --hard FETCH_HEAD
2. 同步完成后，请先完整阅读仓库根目录下的 AGENTS.md 和 FLASH_GUIDE.md，严格遵守里面保护本机 IMEI/nvdata/nvcfg/nvram 的安全红线，并确认 41 个镜像文件 SHA-256 完整。
3. 准备好之后提示我：“现在请断开电脑 Wi-Fi，用网线连接 Air6 背面黄色 LAN 口（或用 USB-A 双公头线连背面白色 USB-A 口），连好后回复我【已连好】”。
4. 等我回复已连好后，请你在仓库目录执行 python -u flash.py -y，自动识别路由器地址、将本机唯一 IMEI/射频校准备份到电脑 device_backups/ 目录、完成双槽位原子刷写，并在重启后确保我电脑网卡恢复 DHCP 自动获取 IP/DNS，确认 http://192.168.1.100/、SSH 22 端口与 5G n41 全频段连通后告诉我备份位置与登录信息！
```

---

### 方案 B：机器已刷过任意固件 -> 一键通刷【100% 原版 OpenWrt 23.05.5 (`Aurora` 主题 + `:50051` 原生 Modem 后台) 满血版】

> 适用：喜欢原汁原味 OpenWrt 23.05.5 界面 + 移远原生 `:50051` Modem 管理后台的玩家。发送以下口令：

```text
请帮我全自动给 SoftBank Air6 刷入 op-original 分支的原版 OpenWrt 23.05.5 满血解锁版固件（作者 macyoe）：
1. 现在我电脑连着外网，请先检查并配好 git、Python 3 和 OpenSSH 环境，然后在当前纯英文目录克隆原版 OP 分支：git clone -b op-original --depth=1 https://gitee.com/macyuo/air6-open.git air6-op
2. 克隆完成后，请先完整阅读 air6-op/AGENTS.md，严格遵守保护本机 IMEI/nvdata/nvcfg/nvram 的安全红线并校验全部镜像 SHA-256。
3. 准备好之后提示我：“现在请断开电脑 Wi-Fi，用网线连接 Air6 背面黄色 LAN 口，连好后回复我【已连好】”。
4. 等我回复已连好后，请进入 air6-op 目录执行 python flash.py -y，自动完成本机校准备份、双槽位原子刷写，并在重启后帮我验证 http://192.168.1.100/cgi-bin/luci/、http://192.168.1.100:50051/ 与 SSH 22 端口全部正常！
```

---

### 方案 C：【纯日版软银原厂未改机 / 变砖救砖】 -> AI 全程引导 `USB-A` 顶 `RESET` 一步线刷

> 适用：刚拆封的日版软银原厂机器，或变砖无法进后台的机器（需准备 **USB-A 双公头数据线** + **取卡针**）。发送以下口令：

```text
我手里是一台【日版软银原厂未改机 / 救砖状态】的 SoftBank Air6，请帮我准备并全程引导完成 USB-A 顶 RESET 线刷（作者 macyoe）：
1. 请先检查我电脑环境并克隆仓库：git clone --depth=1 https://gitee.com/macyuo/air6-open.git （如果我想刷原版 OP 则加 -b op-original），随后仔细阅读仓库里的 AGENTS.md 与 FLASH_GUIDE.md。
2. 如果我是 Windows 电脑：请帮我运行 python air6-open/unpack_sp_flash.py，自动在纯英文磁盘根目录（如 C:\Air6_SP_Flash）生成并校验好全套 SP Flash Tool V6 标准线刷包，帮我检查电脑是否已安装 MTK USB VCOM 串口驱动，然后一步步教我打开 SP Flash Tool V6.2420+（若旧版提示 LIB DA not match 教我取消勾选 Check LIB DA match）、加载 C:\Air6_SP_Flash\download_agent\flash.xml、保持【Download Only】模式（严禁选 Format All！），并指导我完成「拔掉 12V 电源和 USB-A 线断残电 5 秒 -> 插背面 USB-A 双公头线 -> 卡针顶住底部 RESET 插电源 3 秒松开」一步刷入！
3. 如果我是 macOS / Linux 电脑：请直接帮我运行 python3 air6-open/flash.py --brom -y，自动配置好 mtkclient 引导环境并指导我顶 RESET 上电完成全自动刷入！
```

---

## 四、刷机过程中的操作配合与常见问题处理

### 1. WorkBuddy 弹出命令确认框怎么办？
当 DS 4.1 准备帮你执行检查网卡、拉取固件或运行 `python flash.py -y` 时，如果界面弹出「请求运行终端命令」确认提示，直接点击 **「允许 / 始终允许 (Allow)」** 即可。

### 2. 怎么确认我机器的原厂串号（IMEI）和校准已经安全备份？
在方案 A / B 执行 `[1/3]` 阶段时，DS 4.1 会在电脑本地生成形如：
`C:\Air6_Work\air6-open\device_backups\air6_xxxxxxxx_2026xxxx\`
的独立备份文件夹（内含 `nvdata_orig.img.gz`、`nvcfg_orig.img.gz`、`nvram_orig.img.gz`、`qraw_orig.img.gz`）。建议将该文件夹复制到你的 U 盘或网盘永久珍藏（**注意：每台机器校准与串号硬件唯一绑定，仅限本机恢复，切勿刷给别的机器**）。

### 3. 如果中途遇到任何异常提示怎么办？
**完全不用慌，也不要自己乱点格式化！**
直接把屏幕上的报错提示或 SP Flash Tool 弹窗截图发在同一个 WorkBuddy (`DS 4.1`) 对话窗口里，对它说：
> **“出现这个提示了，请结合仓库里的 AGENTS.md 帮我排查原因并解决，继续完成刷机。”**

常见情况 DS 4.1 都能秒级自动处理：
- **之前设过后台密码或 SSH 密码**：告诉 AI 密码，或按终端提示输入一次即可自动放行；
- **刷完重启后浏览器打不开 `192.168.1.100`**：原固件如果是 `192.168.8.1` 或 `192.168.11.1`，电脑网卡可能还停留在旧网段，让 AI 帮你执行一条 `ipconfig /release && ipconfig /renew`（或拔插一下网线）立刻就能进后台！

---

## 五、刷完开机后的默认后台与全开放端口一览

刷写完成并重启（首次启动自动初始化约需 **60 ~ 90 秒**）后，直接插网线或连 Wi-Fi 即可畅享满血系统：

| 项目 / 服务 | AirOS 开源版（`master` 默认分支） | 原版 OP 满血版（`op-original` 分支） |
| :--- | :--- | :--- |
| **默认 Wi-Fi 7** | `AP_MTK_MLO` / `AP_MTK_2.4G`（密码 `12345678`） | `AP_MTK_MLO` / `AP_MTK_2.4G`（密码 `12345678`） |
| **主管理后台** | `http://192.168.1.100/`（免密直进 AirOS 控制台） | `http://192.168.1.100/cgi-bin/luci/`（`root` 空密码） |
| **5G Modem 控制台** | 已集成于 `http://192.168.1.100/` 主面板 | `http://192.168.1.100:50051/`（免密直进原生后台） |
| **OpenWrt LuCI** | `http://192.168.1.100/cgi-bin/luci/`（`root` 空密码） | `http://192.168.1.100/cgi-bin/luci/`（`root` 空密码） |
| **SSH 终端 (`:22`)** | `ssh root@192.168.1.100`（默认开启，免密直连） | `ssh root@192.168.1.100`（默认开启，免密直连） |
| **网页终端 (`:7681`)** | `http://192.168.1.100:7681`（浏览器直开命令行） | `http://192.168.1.100:7681`（浏览器直开命令行） |
| **内网测速 (`:3300`)** | `http://192.168.1.100:3300`（Homebox 测速） | `http://192.168.1.100:3300`（Homebox 测速） |
| **全频段与多载波** | **5G NR 8 频段**（`n1/n3/n8/n28/n41满血/n77/n78/n79`）+ **4G 6 频段** + **`2CC~4CC` 双向载波聚合** | 同左满血底层全开 |
| **官方交流 QQ 群** | **`1137666723`**（作者 ID：`macyoe`） | **`1137666723`**（作者 ID：`macyoe`） |
