# Delta Key

[![Release](https://img.shields.io/github/v/release/Caesar1486/delta-key?style=flat-square)](https://github.com/Caesar1486/delta-key/releases)
[![Downloads](https://img.shields.io/github/downloads/Caesar1486/delta-key/total?style=flat-square)](https://github.com/Caesar1486/delta-key/releases)
[![License](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%E2%80%933.14-3776ab.svg?style=flat-square)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows%20%7C%20Android%20Termux-4c566a.svg?style=flat-square)](#平台与运行时矩阵)

Delta Key 是面向 LootLabs → Platoboost（Delta）流程的终端密钥解析工具。输入 LootLabs 分享链接及可选的 LootLabs Cookie 后，程序依次完成 Cloudflare Turnstile 验证、WebSocket 地址解析与 Platoboost 会话状态查询，输出 `FREE_` 开头的 32 位十六进制密钥。

## 功能概览

- **双运行模式**：交互式终端面板与无交互命令行接口；命令行支持 `--json`，标准输出仅包含密钥或 JSON，日志写入标准错误。
- **解析链路**：覆盖结果缓存、ticket 缓存、分享页参数提取、Turnstile 验证、WebSocket `r:` 消息解密、Platoboost 状态查询与页面状态机回退。
- **弱网恢复**：HTTP 请求退避重试、解析流程多轮重试、WebSocket 断线自动重连；确定性错误快速失败，避免无效等待。
- **持久化与安全**：链接、Cookie、链接缓存、ticket 缓存、结果缓存与历史记录统一写入本地 AES-256-GCM 加密保险库。
- **有效期展示**：解析结果在终端面板、命令行日志与 JSON 输出中给出剩余有效时间、获取时间与绝对过期时间。
- **本地环境信息**：主菜单后台识别公网出口 IP 的城市级位置与区县参考，按 IANA 时区显示当地时间（秒级刷新），同时显示 UTC 时间、主要城市时间和多源校时状态；展示当前天气与 3 日预报（每 10 分钟自动刷新）。
- **核心保护**：核心模块以 PyArmor 9.3.2 保护字节码与平台原生运行时发布，启动器执行清单与完整性校验。
- **多平台支持**：Linux、macOS、Windows 桌面环境；Android 通过原生 Termux 运行（系统 Chromium + Playwright，无需 proot）。
- **可观测性**：记录分享页、任务申请、验证码、校验、回传、状态查询、页面流程各阶段耗时，并在结果页、历史详情与 JSON 输出中统一展示。

## 运行环境

| 项目 | 要求 |
| --- | --- |
| 操作系统与架构 | 64 位 Linux（x86_64 / arm64）、macOS（Intel / Apple Silicon）、Windows 10/11（x64）；Android 通过原生 Termux（arm64）运行 |
| Python | 64 位 Python 3.10–3.14；安装脚本自动探测，缺失时按系统包管理器或 `winget` / `choco` 安装 |
| 终端 | 支持 ANSI 转义序列与方向键的交互终端；Windows 建议使用 Windows Terminal 或 PowerShell |
| 网络 | 安装阶段需访问 GitHub、jsDelivr、PyPI（或镜像源）与浏览器资源；运行阶段需访问 `links.lootlabs.gg`、Cloudflare 与 Platoboost；主菜单本地信息需访问 IP 地理定位接口（`ipwho.is`、`ipinfo.io`、`api.ip.sb`、`get.geojs.io`、`ipapi.co`）、BigDataCloud 反向地理编码、校时接口（Cloudflare Trace、NTP、`timeapi.io`、Google 204）与天气接口（Open-Meteo、MET Norway、`wttr.in`、7Timer!）；Termux 方案另需访问 Termux 软件源（`x11-repo`）与 PyPI |
| 磁盘空间 | 桌面环境建议预留 2 GB 以上（Camoufox 浏览器缓存约 1.3 GB）；Termux 原生方案建议预留 1 GB 以上 |
| 权限 | 普通用户权限；Linux / macOS 在系统缺少 Python 且需通过包管理器安装时可能要求 `sudo` 权限 |
| 输入 | 完整的 LootLabs 分享链接（`https://links.lootlabs.gg/s?...`）；LootLabs Cookie 可选 |
| 第三方依赖 | 桌面：`requests>=2.31.0`、`websocket-client>=1.6.0`、`cryptography>=42.0.0`、`camoufox==0.5.9`、`tzdata>=2024.1`；Termux：`requests`、`websocket-client`、`pyee`、`cryptography`、`greenlet`、`tzdata`、Playwright 及系统 Chromium，由 `--setup` 自动安装 |

Python 3.10–3.14 的每个次版本对应独立的核心运行时包，安装脚本按当前解释器版本选择匹配包。依赖安装至程序目录下的 `.deps/pyXY/`，按 Python 次版本隔离，不修改系统 Python 环境。

## 安装与部署

### 自动安装

**Linux / macOS**

```bash
curl -fsSL https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.sh | sh
```

**Windows 10/11 x64（PowerShell）**

```powershell
irm https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.ps1 | iex
```

安装脚本执行以下步骤：

1. 识别操作系统与 CPU 架构，检查 64 位 Python 3.10–3.14；缺失时尝试通过系统包管理器安装。
2. 下载 `delta_key.py` 与当前平台、当前 Python 次版本对应的核心包；下载源优先使用 jsDelivr，失败时回退至 GitHub Release。
3. 校验并解压核心包至 `core/<平台键>/py<版本>/`。
4. 执行 `python delta_key.py --setup`：桌面环境将依赖安装至 `.deps/pyXY/` 并准备 Camoufox 浏览器；Termux 环境安装 Chromium、Node.js、`python-greenlet`、`python-cryptography` 与 Playwright arm64 驱动。
5. 自检通过后启动终端面板。

默认安装目录为 `~/delta-key`（Windows 为 `%USERPROFILE%\delta-key`）。

安装脚本的补充行为：

- 依赖下载源按阿里云、腾讯云、清华、中科大、PyPI 官方源的顺序测速并选择可用镜像；第 5 阶段下载 Playwright 驱动前会并发测速。当前镜像连续 20 秒无进度或速率低于 80 KB/s 时终止并切换下一镜像。可通过 `PIP_INDEX_URL` 指定优先镜像。
- 下载过程显示单行进度条与阶段编号，宽屏显示已下载量 / 总量，窄屏自动缩短标签。
- 桌面首次安装需下载约 1.3 GB 的 Camoufox 浏览器；Termux 原生安装需下载 Chromium 与约 60 MB 的 Playwright 驱动。安装中断后重新执行同一命令即可继续，已下载缓存会保留。

### Android Termux 原生部署

Termux 方案直接运行于原生环境，不依赖 proot、Ubuntu、Root 或外接设备。浏览器层使用 Termux 软件源中的 Chromium（`x11-repo`），由 Playwright 通过 CDP 驱动；桌面环境继续使用 Camoufox。安装脚本下载 `android_arm64` 核心包，并在 `--setup` 阶段安装 Chromium、Node.js、`python-greenlet`、`python-cryptography` 与 Playwright arm64 驱动。

前置条件：Termux（F-Droid 或 GitHub 新版）、64 位 arm64 设备、Python 3.10–3.14、1 GB 以上可用存储，以及可访问 Termux 软件源、PyPI、jsDelivr / GitHub 的网络。建议连接电源执行。

1. 更新软件源并安装基础工具：

```bash
pkg update -y
pkg install -y python curl ca-certificates
```

2. 获取并执行安装脚本。移动网络下 `raw.githubusercontent.com` 可能出现连接重置，以下命令依次尝试 jsDelivr 镜像：

```bash
cd ~
rm -f dk-install.sh dk-install.sh.part
for u in \
  https://fastly.jsdelivr.net/gh/Caesar1486/delta-key@v4.6.0/install.sh \
  https://testingcf.jsdelivr.net/gh/Caesar1486/delta-key@v4.6.0/install.sh \
  https://gcore.jsdelivr.net/gh/Caesar1486/delta-key@v4.6.0/install.sh; do
  echo "尝试 $u"
  if curl -fsSL --connect-timeout 8 -m 45 -o dk-install.sh.part "$u"; then
    mv dk-install.sh.part dk-install.sh
    break
  fi
done
sh dk-install.sh
```

Android 核心包内的 PyArmor 运行时包含对应 Python 版本的 `libpython3.X.so` 依赖与 Termux 库路径；启动器在加载核心前预加载 `libpython` 至全局符号表，以避免 `dlopen failed: cannot locate symbol`。

3. 后续启动：

```bash
cd ~/delta-key
python3 delta_key.py
```

升级时重新执行上述安装脚本，脚本会覆盖 `delta_key.py` 与对应核心包，并保留 `.deps/`、`.vault/` 与 `config.json`。仅执行 `python3 delta_key.py --setup` 不会更新启动器。

Termux 使用注意：

- Android 可能在息屏或后台状态下回收 Termux 进程；运行前执行 `termux-wake-lock`，结束后执行 `termux-wake-unlock`。
- 移动端使用 Chromium 替代 Camoufox，验证码页按桌面视口（1280×800）适配；首次启动浏览器耗时高于桌面环境。
- 软件源下载失败时，先执行 `termux-change-repo` 切换镜像，再重新运行安装脚本或 `--setup`。
- 当前 Termux 路径已完成安装与面板启动验证，尚未在真机完成完整密钥解析验证；排查时使用 `python3 delta_key.py --debug` 保留截图与终端输出。

### 首次运行

首次启动且保险库中没有链接与 Cookie 时，面板进入引导流程：

1. 输入完整 LootLabs 分享链接并回车。
2. 输入 LootLabs Cookie 并回车；输入内容不回显。已有保存值可直接回车沿用，无 Cookie 时可留空跳过。
3. 程序开始解析并显示阶段进度与百分比；全新链接的完整解析通常耗时约 31–32 秒，验证码重试场景可能延长至约 62 秒。
4. 成功后显示 `FREE_` 开头的密钥；按 `c` 复制，按 `Enter` 继续，按 `q` 返回主菜单。

链接与 Cookie 写入本地加密保险库，后续启动自动读取。

### 日常运行

```bash
cd ~/delta-key
python3 delta_key.py
```

Windows：

```powershell
cd $HOME\delta-key
py -3 delta_key.py
```

也可双击安装目录下的 `start.bat`。主菜单操作：

- `01 解析密钥`：使用已保存链接与 Cookie 解析；结果缓存命中时直接返回密钥。
- `02 设置链接`：更换并保存 LootLabs 分享链接。
- `03 设置 Cookie`：更换或清除 LootLabs Cookie。
- `04 密钥中心`：查看记录、缓存、浏览器状态与本地数据信息。
- `05 浏览器预热`：后台提前启动浏览器。
- `06 复制密钥`：复制最近一次获取的密钥。
- `07 偏好设置`：配置缓存、自动复制、浏览器预热与历史条数。
- `08 清除数据`：按类别删除 Cookie、链接、缓存或记录。
- `09 退出`：关闭浏览器与面板。

主菜单顶部自动展示本地环境信息：

- **地点**：按公网出口 IP 解析到国家、地区与城市，直辖市自动去重；同时通过 BigDataCloud 反向地理编码补充区县或同级最小行政区划，并标注为参考精度。IP 定位无法给出真实街道或门牌，展示到城市/区县级别。
- **时间**：按定位结果的 IANA 时区计算当地时间（中国出口 IP 显示北京时间，`UTC+08:00`），每秒刷新；优先使用 Cloudflare Trace 校时，失败后依次尝试 Cloudflare / 阿里云 / 腾讯云 / NTP Pool / Google / Apple NTP、`timeapi.io` 与 Google 204 `Date` 头；`zoneinfo` 缺少时区数据时回退到接口返回的 UTC 偏移，全部校时源不可用时使用系统时钟。
- **UTC 与世界时间**：同时展示 UTC 时间与校时来源（如 `Cloudflare`），以及伦敦、纽约、东京、悉尼当前时间；宽屏显示 4 个城市，窄屏按宽度显示 2–3 个。
- **天气与预报**：当前天气状况、温度、体感温度、湿度、风向风速、降水概率，以及今天、明天、后天的最低~最高温度；主源 Open-Meteo，依次回退 MET Norway（挪威气象研究所官方 API）、`wttr.in` 与 7Timer!；每 10 分钟自动刷新，位置每 30 分钟刷新，校时每 30 分钟刷新，任一失败后 2 分钟重试。
- **手动刷新**：按 `r` 可立即重新读取状态并强制刷新位置、时间与天气。

### 更新与卸载

- **更新**：重新执行自动安装命令，或下载最新 Release 手动替换 `delta_key.py` 与 `core/`。`.vault/`、`config.json`、`.deps/` 保持不变。
- **自定义安装目录**（Linux / macOS / Termux）：

```bash
curl -fsSL https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.sh | sh -s -- --dir ~/apps/delta-key
```

- **仅安装不启动**：在安装命令末尾追加 `--no-run`；Windows 可设置 `$env:DELTA_KEY_NO_RUN = "1"` 后执行安装脚本。
- **卸载**：删除安装目录即可移除程序、核心包、依赖与本地保险库。桌面环境的浏览器缓存位于用户缓存目录，如需彻底清理可一并删除 Camoufox 缓存目录。

### 手动部署

无法使用安装脚本时，可按以下步骤手动部署：

1. 从 [Releases](https://github.com/Caesar1486/delta-key/releases) 下载 `delta_key.py` 与对应平台、对应 Python 版本的 `delta_core_<平台键>_py<版本>.zip`。
2. 创建目录 `core/<平台键>/py<版本>/`，例如 Linux x86_64 + Python 3.12 对应 `core/linux_x64/py312/`，将压缩包内容解压至该目录。目录内应直接包含 `manifest.json`、`dk_*.py`、`dv_*.py`、`ui_*.py` 与 `pyarmor_runtime_000000/`。
3. 在程序目录执行：

```bash
python3 delta_key.py --setup
python3 delta_key.py
```

平台键与 Python 次版本必须与当前解释器匹配；不匹配时启动器将提示运行时缺失或版本不符。

## Cookie 配置

### 用途与安全约束

Cookie 是浏览器访问 `links.lootlabs.gg` 时保存的会话数据，通常包含 `uid`、`__stripe_mid`、`__stripe_sid` 等字段，用于标识 LootLabs 登录会话。Cookie 属于临时登录凭据，具有有效期，不等同于账号密码。

Delta Key 将 Cookie 作为请求头发送，且仅发送至 LootLabs 域名白名单内的目标（如 `links.lootlabs.gg`、`loot-link.com` 等）。发送前校验链接域名，非 LootLabs 链接直接拒绝，不发起页面请求，也不发送 Cookie；跨域重定向时移除自定义 Cookie 头。部分链接无需 Cookie 即可解析；页面要求登录会话、返回 403 或会话失效时，需要提供有效的 LootLabs Cookie。

Cookie 可留空，并可随时通过 `03 设置 Cookie` 修改。保存后的 Cookie 写入 AES-256-GCM 加密保险库。

### 获取方式

建议在桌面浏览器（Chrome、Edge 或 Firefox）中操作，并先登录 LootLabs：

1. 打开 `https://links.lootlabs.gg/` 并等待页面加载完成。
2. 按 `F12` 打开开发者工具，切换至 **Network（网络）** 面板。
3. 刷新页面，筛选发往 `links.lootlabs.gg` 的请求（通常为第一个文档请求或 `s?...` 请求）。
4. 选中该请求，在 **Headers（标头）→ Request Headers（请求标头）** 中找到 `Cookie` 字段。
5. 复制完整值，格式如下：

```text
uid=...; __stripe_mid=...; __stripe_sid=...
```

6. 将整段文本粘贴到面板的 Cookie 输入框，或通过命令行参数 `-c` 传入。面板会自动移除开头的 `Cookie:` 前缀。

若 Request Headers 中未显示 Cookie，可在 **Application（应用）→ Storage → Cookies → `https://links.lootlabs.gg`** 中按 `name=value; name2=value2` 格式拼接；Firefox 对应 **Storage → Cookies**。

安全要求：

- 仅使用本人浏览器会话中的 Cookie，不要使用他人提供的 Cookie。
- Cookie 具有登录态效力，请勿提交至 Issue、群聊、截图或公开日志。
- Cookie 过期或被服务端注销后，重新获取并通过 `03 设置 Cookie` 更新。
- 程序仅向 LootLabs 域名白名单内的链接发送 Cookie；误填其他域名时会在设置链接或解析前被拒绝。
- 手机浏览器通常不提供完整开发者工具；可先在桌面浏览器登录同一 LootLabs 账号并获取 Cookie，再粘贴到面板。若提示会话无效，请在运行程序的设备上使用支持开发者工具的浏览器重新获取。

## 架构与工作流

### 安装阶段

```text
install.sh / install.ps1
  ├─ 识别操作系统与 CPU 架构
  ├─ 检查 64 位 Python 3.10–3.14，必要时安装
  ├─ 下载 delta_key.py 与 core/<平台键>/py<版本>.zip
  ├─ 校验压缩包并解压至 core/<平台键>/py<版本>/
  ├─ python delta_key.py --setup
  │    ├─ 桌面：安装 requests / websocket-client / cryptography / camoufox 至 .deps/pyXY/，获取 Camoufox 浏览器
  │    └─ Termux：安装 Chromium / Node.js / python-greenlet / python-cryptography，并安装 Playwright arm64 驱动
  └─ 启动终端面板
```

### 启动阶段

```text
python delta_key.py
  ├─ 查找受支持的 64 位 Python 3.10–3.14
  ├─ 读取 core/<平台键>/py<版本>/manifest.json
  ├─ 校验平台、Python 次版本、模块文件与原生运行时
  ├─ 通过 pyarmor_runtime 加载 23 个受保护模块块
  └─ 运行核心 main()：进入终端面板或命令行模式
```

### 解析流程

```text
输入链接与 Cookie（首次或更换时）
  │
  ├─ 结果缓存：密钥未过期 → 直接返回密钥
  │
  ├─ ticket 缓存：已有目标地址 → 查询 Platoboost 会话状态
  │    └─ 已获取密钥且在有效期内 → 返回密钥
  │
  └─ 完整流程
       ├─ 请求 LootLabs 分享页，提取 TID、KEY、CDN_DOMAIN 等会话参数
       ├─ 浏览器打开验证页面，完成 Cloudflare Turnstile（桌面 Camoufox / Termux Chromium）
       ├─ 提交验证，后台发送完成通知，解析 WebSocket `r:` 消息，取得 Platoboost 目标地址
       ├─ 查询 Platoboost 状态；未出钥时打开页面并按状态推进（可重试错误自动重试一次）
       └─ 提取 `FREE_` 密钥，写入结果缓存、历史记录与分段耗时
```

### 本地环境监测

主菜单的本地信息由独立守护线程维护，不阻塞界面交互与解析流程：

- **位置探测**：按顺序请求 `https://ipwho.is/?lang=zh-CN`、`https://ipinfo.io/json`、`https://api.ip.sb/geoip`、`https://get.geojs.io/v1/ip/geo.json`、`https://ipapi.co/json/`，解析国家、地区、城市、经纬度、IANA 时区与 UTC 偏移；随后以 IP 坐标为输入请求 BigDataCloud `reverse-geocode-client`（`localityLanguage=zh-Hans`）补充区县/同级行政区划与本地化地名。仅使用公网出口 IP 与公开地理定位接口，不采集硬件序列号、MAC、IMEI 等设备标识，也不读取本地文件。
- **时区与当地时间**：使用 Python `zoneinfo` 按 IANA 时区计算，覆盖全球时区并自动处理夏令时，常见时区映射中文标签（如 `Asia/Shanghai` → 北京时间）；`zoneinfo` 缺少时区数据时使用接口返回的 UTC 偏移。主菜单同时计算伦敦、纽约、东京、悉尼时间与 UTC 时间，全部基于同一次校时结果。
- **多源网络校时**：后台从多个公开授时源校正本机时钟偏差，按以下顺序尝试：
  1. Cloudflare Trace 的 `ts` 时间戳（官方全球 Anycast 接口）；
  2. NTP / SNTP 授时：`time.cloudflare.com`、`ntp.aliyun.com`、`ntp.tencent.com`、`pool.ntp.org`、`time.google.com`、`time.apple.com`；
  3. `timeapi.io` UTC JSON；
  4. Google 连通性检查 `generate_204` 的 HTTP `Date` 头。
  校时偏差只作用于界面时间计算，不修改系统时钟，也不影响密钥解析。全部校时源失败时保留上一次成功偏差；从未成功时回退系统时钟。
- **天气查询**：按经纬度依次请求以下全球天气接口，解析当前温度、体感温度、湿度、风向风速、降水概率与 3 日预报：
  1. `https://api.open-meteo.com/v1/forecast`（主源，WMO 代码）；
  2. `https://api.met.no/weatherapi/locationforecast/2.0/compact`（MET Norway 官方接口，符号代码转中文）；
  3. `https://wttr.in/{lat},{lon}?format=j1&lang=zh`（WWO 代码）；
  4. `https://www.7timer.info/bin/api.pl?product=civillight&output=json`（7Timer!，仅温度与天气概况）。
- **刷新策略**：位置每 1800 秒刷新，天气每 600 秒刷新，校时每 1800 秒刷新；任一失败后 120 秒重试；刷新仅更新快照，界面按 1 秒节拍增量重绘当地时间，不重复发起网络请求。刷新顺序为位置 → 天气 → 校时，避免授时超时阻塞本地信息显示。
- **降级显示**：定位失败时显示“定位失败 · 按 r 重试”并回退系统时间；天气不可用时显示“暂不可用 · 按 r 重试”，不影响密钥解析功能；天气某一源失败时自动切换下一源，并在标题栏下方保留最后一次成功的数据直到新数据返回。

### 缓存策略

- **结果缓存**：命中且密钥未过期时直接返回，不启动浏览器，核心耗时 0.0 秒。
- **ticket 缓存**：ticket 有效时仅请求一次 Platoboost 状态接口，耗时约 1 秒；ticket 过期时需重新执行完整解析。
- **缓存键归一化**：忽略域名大小写、末尾斜杠、fragment 以及常见追踪参数（`utm_*`、`fbclid`、`gclid` 等）；LootLabs 自身查询参数保持不变。v4.2.0 及更早版本生成的原始缓存键仍可读取，命中后自动迁移。
- **绕过缓存**：`--no-cache` 跳过结果缓存与 ticket 缓存，强制执行完整流程。

### 弱网与重试策略

当前版本（4.6.0）的恢复策略：

- **LootLabs 分享页 / CDN GET 请求**：通过 urllib3 `Retry` 对连接失败、读取失败、429 及 500/502/503/504 自动重试，最多 3 次，退避从 0.5 秒起；仅对 GET 启用。
- **`/tc` 任务申请**：网络异常或 429/5xx 时重试，最多 3 次，间隔 0.6 秒、1.2 秒。
- **`/api/session/status` 状态查询**：网络异常或 429/5xx 时重试，最多 3 次，间隔 0.5 秒、1.0 秒。
- **整轮 LootLabs 解析**：最多 4 轮，轮间退避 1 秒、2 秒、3 秒。页面结构变化、缺少 KEY、Cookie 失效（401/403）等确定性错误不重试，直接返回错误。
- **WebSocket**：对端关闭或网络异常后自动重连，直至取得结果或达到监听时限；关闭连接超时 0.2 秒，重连等待 0.15 秒 / 0.3 秒，避免对端关闭后 `close()` 阻塞 3–5 秒。
- **Turnstile 验证**：每轮最多 3 个浏览器上下文，每个上下文最多点击 7 次（间隔 3 秒）；组件报错时切换新上下文重试。

## 平台与运行时矩阵

| 平台 | 架构 | 平台键 | 安装方式 | 验证状态 |
| --- | --- | --- | --- | --- |
| Linux | x86_64 | `linux_x64` | `install.sh` | 已实机验证：安装脚本、Python 3.10–3.14 核心加载、`--setup` / `--doctor`、4.6.0 生产保护版完整解析与主菜单本地信息 |
| Linux | arm64 | `linux_arm64` | `install.sh` | 运行时已构建，未实机验证 |
| Android Termux（原生） | arm64 | `android_arm64` | Termux 内运行 `install.sh` | 运行时已构建，安装与面板启动已实机验证，未在真机完成完整解析验证 |
| macOS | Intel | `macos_x64` | `install.sh` | 运行时已构建，未实机验证 |
| macOS | Apple Silicon | `macos_arm64` | `install.sh` | 运行时已构建，未实机验证 |
| Windows 10/11 | x64 | `windows_x64` | `install.ps1`、`start.bat` | 运行时已构建，未实机验证 |

仓库按 6 个平台键 × 5 个 Python 次版本构建 30 个核心包，每个组合绑定特定平台与 Python 次版本，不可混用。`android_arm64` 对应原生 Android Termux 的 Python 环境，浏览器层使用系统 Chromium 与 Playwright。

不在支持范围的环境：32 位 x86、Windows ARM64、Linux armv7、Linux riscv64、x86 架构 Android，以及 Python 3.10 以下或 3.15 以上版本。

运行时说明：

- 启动器仅依赖标准库，语法兼容 Python 3.8，用于在版本不匹配时给出提示并切换至受支持的 Python。
- 自动查找顺序：`python3.13` → `3.12` → `3.11` → `3.14` → `3.10` → `python3` → `python`；Windows 依次尝试 `py -3.13`、`-3.12` 等。
- 依赖安装于程序目录的 `.deps/pyXY/`，按 Python 次版本隔离。
- 桌面浏览器优先执行 `python -m camoufox fetch`；遇到 GitHub API 403 或下载失败时，从 Camoufox 官方 GitHub Release 下载对应平台压缩包，校验路径后解压至 Camoufox 缓存目录。
- Android Termux 使用 `pkg` 安装的 Chromium 与 pip 安装的 Playwright arm64 驱动；驱动仅保留 arm64 平台包与补丁后的启动脚本，不下载 Camoufox。

## 命令行接口

不带参数且处于交互终端时进入面板；传入链接、`--no-input` 或 `--json` 时使用命令行模式。

```bash
python3 delta_key.py [url] [选项]
```

直接传入链接与 Cookie：

```bash
python3 delta_key.py -c "uid=...; __stripe_mid=...; __stripe_sid=..." "https://links.lootlabs.gg/s?..."
```

通过环境变量传入 Cookie：

```bash
export LOOTLABS_COOKIE="uid=...; __stripe_mid=...; __stripe_sid=..."
python3 delta_key.py "https://links.lootlabs.gg/s?..."
```

标准输出仅写密钥，进度日志写入标准错误：

```bash
python3 delta_key.py -c "$COOKIE" "$LINK" 2>/dev/null
```

使用已保存的链接与 Cookie：

```bash
python3 delta_key.py --no-input
python3 delta_key.py --no-input --json
```

环境检查与修复：

```bash
python3 delta_key.py --setup
python3 delta_key.py --doctor
```

`--setup` 检查 Python、依赖、浏览器与核心运行时并安装缺失项；`--doctor` 输出依赖版本、浏览器路径、配置、保险库与缓存状态。

### 参数

```text
url                    LootLabs 链接；省略时使用已保存链接
-c, --cookie COOKIE    LootLabs Cookie；也可通过环境变量 LOOTLABS_COOKIE 提供
--setup                检查并自动安装依赖与浏览器（桌面 Camoufox / Termux Chromium）
--doctor               检查 Python、依赖、浏览器、配置与保险库
--no-cache             忽略结果缓存与 ticket 缓存，强制完整重跑 LootLabs
--no-input             跳过交互询问，使用参数与已保存配置
--json                 以 JSON 输出结果，日志写入 stderr
--timeout SECONDS      等待 WebSocket 下发结果的秒数，默认读取配置（90）；生效值下限 15 秒
--debug                失败时保存截图与 HTML 至 debug/
--tui                  强制启动终端面板
--cli                  强制使用命令行模式
-h, --help             显示帮助
-V, --version          显示版本
```

### JSON 输出

字段定义：

- `ok`：解析是否成功。
- `key`：密钥（`FREE_` + 32 位十六进制）；失败时为空或省略。
- `minutesLeft`：服务端返回的剩余有效分钟数，可能为 `null`。
- `source`：结果来源，例如 `full`、`result_cache`。
- `elapsed`：核心解析耗时（秒）。
- `saved_at` / `expires_at`：保存时间与过期时间的 Unix 时间戳。
- `timings`：各阶段耗时（秒），字段包括 `page`、`task`、`captcha`、`verify`、`ws`、`status`；部分场景包含 `page_flow`。
- `targetHost`：部分场景附带目标主机名。

输出不包含完整分享链接与 Platoboost ticket。

### 退出码

| 退出码 | 含义 |
| --- | --- |
| `0` | 成功 |
| `1` | 运行失败 |
| `2` | 参数或配置错误 |

### 超时设置

`--timeout` 控制等待 WebSocket 下发结果的时间，默认 90 秒，生效值下限 15 秒。由于完整解析还包含 Turnstile 验证，生产环境建议保持 **≥ 60 秒**（默认 90 秒）；实测中 Turnstile 首次失败并切换上下文时总耗时约 62 秒，15 秒下限仅适用于缓存命中场景。

## 交互面板

主菜单：

| 序号 | 功能 | 说明 |
| --- | --- | --- |
| 01 | 解析密钥 | 使用已保存链接与 Cookie；结果缓存命中时直接使用缓存 |
| 02 | 设置链接 | 更换并保存 LootLabs 分享链接，可立即解析 |
| 03 | 设置 Cookie | 更换或清除 LootLabs Cookie |
| 04 | 密钥中心 | 总览、记录、缓存、浏览器、保险库 |
| 05 | 浏览器预热 | 后台提前启动浏览器（桌面 Camoufox / Termux Chromium） |
| 06 | 复制密钥 | 复制最近一次获取的密钥 |
| 07 | 偏好设置 | 缓存、自动复制、浏览器预热、历史条数 |
| 08 | 清除数据 | 按项删除 Cookie、链接、缓存、记录 |
| 09 | 退出 | 关闭浏览器并退出面板 |

界面渲染约定：

- 标题使用双线斜体 `DELTA KEY`：58 列终端显示单行 Slant，40 列窄屏显示双行 Slant，终端高度不足时退化为单行 Bubble 或纯文本。
- 盒框、选中条与进度条使用 24 位色渐变；选中项为青蓝→紫→粉渐变底。
- 面板在 raw 模式下统一输出 CRLF，避免输入页、进度页与结果页逐行右移。
- 结果页的 37 位密钥（`FREE_` + 32 位十六进制）在宽屏下单行显示，窄屏按可用宽度均分多行，不截断。
- 结果页显示状态、剩余有效期（距过期约 X 小时 Y 分钟）、获取时间、绝对过期时间、分段耗时与结果来源；历史详情与密钥中心总览同步显示分段耗时与有效期。
- 窄屏自动隐藏菜单副说明，仅保留主标签与数字键。

按键约定：

- 主菜单：`↑↓` 或 `1-9` 选择，`Enter` 确认，`r` 刷新，`q` 退出。
- 密钥中心：`←→` / `Tab` / `Home` / `End` 切换页面，`↑↓` 滚动列表，数字选中条目后按 `Enter` 查看详情、复制或立即解析，`c` 复制密钥，`r` 刷新，`q` 返回。
- 结果卡：`c` 复制密钥，`Enter` 继续，`q` 返回主菜单。
- 输入页：`q` 取消；Cookie 输入不回显；回车留空表示沿用已保存值。
- 进度页：显示阶段百分比与 `█/░` 进度条；步骤文本按终端宽度截断。

## 性能基线

以下数据来自 Linux x86_64 环境、真实 LootLabs 链接与 Cookie 的实测；实际耗时受网络状况、Turnstile 调度与服务端响应影响。

| 场景 | 耗时 | 说明 |
| --- | --- | --- |
| 结果缓存命中 | 核心 0.0 秒；进程总计约 2 秒 | 不启动浏览器；剩余有效时间按当前时间递减 |
| ticket 缓存命中 | 约 1 秒 | 仅查询一次 Platoboost `session/status` |
| 完整解析（生产保护版，正常路径） | 31.75 秒、31.99 秒 | Turnstile 首次通过，3 次生产验证中 2 次属于该区间 |
| 完整解析（开发构建最低值） | 30.83 秒 | 当前记录的最短完整解析耗时 |
| 完整解析（Turnstile 首次失败后重试） | 61.86 秒 | 第 1 个上下文 7 次点击未通过，切换第 2 个上下文后通过；期间 WebSocket 重连 22 次仍正常返回结果 |
| 完整解析（4.5.0 生产保护版） | 33.7 秒、36.4 秒 | 2/2 成功；Turnstile 首次通过，主菜单本地定位/当地时间/天气同步可用 |
| 完整解析（4.6.0 生产保护版） | 32.77 秒、30.89 秒 | 2/2 成功；返回密钥与 1313 / 1307 分钟有效期；主菜单显示城市/区县、多源校时、UTC、世界城市与天气 |
| 结果缓存命中（4.6.0 生产保护版） | 0.0 秒 | 返回 `result_cache`，剩余分钟数按过期时间实时递减，CLI 与面板倒计时一致 |

各阶段耗时均通过 `timings` 输出；生产验证中典型分段为分享页约 8 秒、任务申请约 1.6 秒、验证码约 19 秒、校验约 0.4 秒、回传约 0.8–1.8 秒、状态查询约 1 秒。

## 核心保护与本地保险库

### 核心模块

核心模块 `delta_vault`、`delta_key`、`delta_ui` 在构建时移除注释与 docstring，`DeltaPanel` 拆分为 6 个 mixin，并按顶层语句边界拆分为 23 个模块块（`delta_vault` 2 个、`delta_key` 12 个、`delta_ui` 9 个），由 PyArmor 9.3.2 混淆并绑定至平台原生运行时（`pyarmor_runtime.so` / `.pyd`）。

仓库保存启动器 `delta_key.py`、安装脚本与 `core/<平台键>/py<版本>.zip`。每个压缩包包含 `manifest.json`、23 个受保护模块块与 `pyarmor_runtime_000000/`。启动器读取清单并校验版本、平台、Python 次版本、模块文件与运行时存在性；加载顺序为 `delta_vault` → `delta_key` → `delta_ui`，同一模块的多个块合并至独立命名空间后交由核心 `main` 执行。

保护边界：PyArmor 字节码与原生运行时用于提高静态阅读、字符串提取与修改成本；启动器与安装脚本拒绝缺失或被篡改的核心文件。由于离线程序仍需在内存中加载并执行字节码，动态分析与内存提取不在防护范围内。当前核心包由 PyArmor 9.3.2 trial 版生成，适用于非商业分发；商业用途需获取商业授权或采用原生实现。

### 本地保险库

- **存储位置**：`.vault/secrets.dat`
- **存储内容**：LootLabs 链接、Cookie、链接缓存、ticket 缓存、密钥结果与历史记录
- **加密算法**：AES-256-GCM（AEAD）；每个文件使用独立 12 字节随机 nonce，AAD 固定为 `delta-key:vault:v1`
- **密钥派生**：32 字节随机主密钥经 HKDF-SHA256 派生加密密钥
- **主密钥**：默认保存于 `.vault/master.key`（权限 600）；也可通过环境变量 `DELTA_KEY_MASTER_KEY` 提供 Base64 编码的 32 字节密钥
- **写入方式**：临时文件 + `os.replace` 原子替换，权限 600
- **配置边界**：`config.json` 仅保存偏好设置，不保存链接与 Cookie
- **迁移**：旧版明文配置与 `.cache/links.json` 首次运行时迁移至保险库，并删除明文缓存

主密钥丢失或被替换后，已有保险库无法解密，只能删除 `.vault/` 后重新录入。`.vault/`、`config.json`、`debug/`、`.deps/` 属于本地运行数据，已写入 `.gitignore`。迁移或备份时需携带 `.vault/` 目录并妥善保管主密钥。

详见 [SECURITY.md](SECURITY.md)。

### 环境变量

| 变量 | 用途 |
| --- | --- |
| `LOOTLABS_COOKIE` | 通过环境变量提供 LootLabs Cookie |
| `DELTA_KEY_MASTER_KEY` | 提供 Base64 编码的 32 字节保险库主密钥 |
| `DELTA_KEY_HOME` | 自定义运行数据目录（配置、保险库与缓存根目录），默认使用程序目录 |
| `PIP_INDEX_URL` | 指定优先使用的 PyPI 镜像地址 |
| `DELTA_KEY_NO_RUN` | Windows 安装脚本设置为 `1` 时仅安装不启动 |

## 目录结构

```text
delta-key/
├── delta_key.py         启动器：环境检查、依赖安装、运行时加载、帮助与版本
├── core/                各平台 × Python 版本的原生保护核心包
│   ├── linux_x64/
│   │   ├── py310.zip … py314.zip
│   ├── linux_arm64/
│   ├── windows_x64/
│   ├── macos_x64/
│   ├── macos_arm64/
│   └── android_arm64/
├── config.example.json  偏好配置模板
├── requirements.txt     Python 依赖清单
├── install.sh           Linux / macOS / Android Termux 安装脚本
├── install.ps1          Windows PowerShell 安装脚本
├── start.bat            Windows 启动脚本
├── SECURITY.md          核心保护、保险库与下载来源说明
├── README.md
└── LICENSE
```

运行后在程序目录（或 `DELTA_KEY_HOME` 指定目录）生成：

- `.vault/master.key`、`.vault/secrets.dat`：主密钥与加密保险库
- `config.json`：偏好配置
- `.deps/pyXY/`：按 Python 次版本隔离的第三方依赖
- `debug/`：`--debug` 或失败时写入的截图与 HTML
- `core/`：安装脚本或手动解压得到的运行时目录，仅需保留当前平台与当前 Python 版本

## 故障排查

**提示缺少核心运行时或版本不匹配**

重新执行 `install.sh` 或 `install.ps1`，由脚本按当前平台与 Python 次版本下载核心包。同一目录下不要混放不同平台或不同 Python 次版本的核心运行时。

**Camoufox 官方 fetch 下载失败**

启动器会自动回退为从 GitHub Release 下载 Camoufox。若仍失败，检查网络是否可访问 `github.com` 与 `release-assets.githubusercontent.com`，然后重试：

```bash
python3 delta_key.py --setup
```

**依赖安装中断**

删除程序目录下的 `.deps/pyXY/` 后重新执行 `--setup`。国内网络可通过 `PIP_INDEX_URL` 指定可用镜像。

**Termux 安装或浏览器启动失败**

先执行 `python3 delta_key.py --doctor`，确认 `chromium` 与 `node` 路径存在；缺少依赖时执行 `python3 delta_key.py --setup`。软件源下载失败时先执行 `termux-change-repo` 切换镜像。若日志提示 `Unsupported platform: android`，删除 `.deps/pyXY/` 后重新执行 `--setup`，由启动器重装并修补 Playwright 驱动。

**Python 版本不受支持**

运行环境要求 64 位 Python 3.10–3.14。启动器会尝试切换至本机已安装的受支持版本；若本机仅有 3.8、3.9 或 3.15 及以上版本，请通过安装脚本或手动安装 3.10–3.14 后重试。

**保险库无法解密**

主密钥被删除、替换，或 `DELTA_KEY_MASTER_KEY` 与创建保险库时使用的密钥不一致。保险库无法恢复，需删除 `.vault/` 后重新录入链接与 Cookie。

**退出后终端按键异常**

正常退出会恢复终端模式。若进程被强制终止，在终端执行 `reset` 恢复。

**链接解析失败或提示会话无效**

确认链接完整且未过期，并检查 Cookie 是否失效；失效时重新获取 Cookie 并通过 `03 设置 Cookie` 或 `-c` 传入。网络抖动场景下程序会自动重试；仍失败时执行 `python3 delta_key.py --debug`，检查 `debug/` 中的截图与 HTML。若持续超时，可适当提高 `--timeout`（建议 ≥ 60 秒，默认 90 秒）。

**主菜单定位或天气显示不可用**

程序在无网络、接口限流或出口 IP 无法定位时保留系统时间并显示“定位失败”或“天气暂不可用”。检查网络后按 `r` 重新探测。位置精度取决于 IP 地理定位数据库，通常到城市级；区县来自 IP 坐标反向地理编码，仅作参考，不代表真实街道地址。校时来源可在 UTC 行查看（`Cloudflare`、`NTP Pool`、`阿里云 NTP` 等）；全部校时源不可用时回退系统时钟。该功能仅查询公开 IP 定位、授时与天气接口，不采集硬件标识。

**更换 Python 版本**

安装脚本按当前找到的 Python 次版本下载对应核心包。更改系统默认 Python 后重新执行安装脚本即可下载新版本核心包；旧版本目录可删除。

## 使用范围与限制

- 支持 LootLabs → Platoboost 流程中完成 Cloudflare 验证后直接返回密钥的任务。Google / Discord 登录解锁、hCaptcha、Linkvertise、Work.ink 等类型会返回错误。
- 全新链接必须完成 Cloudflare Turnstile 验证；耗时受网络与验证页面调度影响，仅结果缓存命中时能够立即返回。
- 目标 ticket 过期后需要重新执行完整解析。
- 验证环境为 Linux x86_64：安装脚本、Python 3.10–3.14 核心加载、`--doctor`、4.6.0 生产保护版完整解析与主菜单本地信息已通过；macOS、Windows、Linux arm64 运行时已构建但未实机验证。Android Termux 的 Chromium 路径按 Termux 官方包与 Playwright 移动端补丁实现，已完成安装与面板启动验证，尚未在真机完成完整密钥解析验证，实际使用时需关注浏览器启动与 Turnstile 通过情况。
- 服务端接口或页面结构变化可能影响解析流程，需通过 Release 更新。
- 主菜单位置信息来自公开 IP 地理定位数据库，精度通常到城市级，区县为坐标反查参考值，不等同于 GPS 定位或街道地址；天气数据来自 Open-Meteo / MET Norway / wttr.in / 7Timer!，不同模型之间存在正常偏差，可能存在延迟。
- 本项目用于个人学习与自动化测试；使用前请确认符合 LootLabs、Platoboost 及相关服务的条款。

## License

[MIT](LICENSE)
