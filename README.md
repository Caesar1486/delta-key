# Delta Key

[![Release](https://img.shields.io/github/v/release/Caesar1486/delta-key?style=flat-square)](https://github.com/Caesar1486/delta-key/releases)
[![Downloads](https://img.shields.io/github/downloads/Caesar1486/delta-key/total?style=flat-square)](https://github.com/Caesar1486/delta-key/releases)
[![License](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%E2%80%933.14-3776ab.svg?style=flat-square)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows%20%7C%20Android%20Termux-4c566a.svg?style=flat-square)](#支持平台)

LootLabs → Platoboost（Delta）密钥工具。输入 LootLabs 分享链接与可选的 LootLabs Cookie，程序自动完成 Cloudflare Turnstile 验证、WebSocket 地址解析与 Platoboost 状态查询，在终端面板或命令行输出 `FREE_` 开头的 32 位十六进制密钥。

- 终端面板：彩色菜单、分页密钥中心、缓存命中、分段耗时、进度条与剪贴板复制
- 命令行调用：支持 JSON 输出与无交互模式，适合脚本集成
- 本地保险库：链接、Cookie、缓存与记录经 AES-256-GCM 加密保存
- 核心保护：核心模块以 PyArmor 保护字节码与原生运行时发布
- 多平台：Linux、macOS、Windows 桌面系统；Android Termux 原生运行（Chromium + Playwright，无需 proot）

## 目录

- [你需要准备什么](#你需要准备什么)
- [手把手安装与使用](#手把手安装与使用)
- [Cookie：作用与获取方法](#cookie作用与获取方法)
- [运行流程](#运行流程)
- [支持平台](#支持平台)
- [命令行用法](#命令行用法)
- [面板说明](#面板说明)
- [核心保护与本地保险库](#核心保护与本地保险库)
- [文件结构](#文件结构)
- [常见问题](#常见问题)
- [使用边界](#使用边界)
- [License](#license)

## 你需要准备什么

| 项目 | 要求 |
| --- | --- |
| 操作系统与架构 | 64 位 Linux（x86_64 / arm64）、macOS（Intel / Apple Silicon）或 Windows 10/11（x64）；Android 通过原生 Termux（arm64）运行，见下文 |
| Python | 64 位 Python 3.10–3.14；安装脚本会自动查找，缺失时按系统包管理器或 `winget`/`choco` 安装 |
| 终端 | 支持 ANSI 与方向键的交互终端；Windows 建议使用 Windows Terminal 或 PowerShell |
| 网络 | 首次安装需要访问 GitHub、jsDelivr、PyPI（或镜像源）与浏览器资源；运行需要访问 `links.lootlabs.gg`、Cloudflare 与 Platoboost。Termux 方案还需要能够访问 Termux 软件源（`x11-repo`）与 PyPI |
| 磁盘 | 桌面系统建议预留 2 GB 以上（Camoufox 浏览器缓存约 1.3 GB）；Termux 原生方案使用系统 Chromium 与 Playwright 驱动，建议预留 1 GB 以上 |
| 权限 | 普通用户权限即可；Linux/macOS 在系统缺少 Python 且需要用包管理器安装时可能要求 `sudo` 密码 |
| 输入 | 一个完整的 LootLabs 分享链接（`https://links.lootlabs.gg/s?...`）；LootLabs Cookie 可选，详见下一节 |
| 第三方依赖 | 桌面：`requests>=2.31.0`、`websocket-client>=1.6.0`、`cryptography>=42.0.0`、`camoufox==0.5.9`；Termux 原生：`requests`、`websocket-client`、`pyee`、`cryptography`、`greenlet`、Playwright 与系统 Chromium，由 `--setup` 自动准备 |

Python 3.10–3.14 的每个次版本都有独立的核心运行时包，安装脚本会按当前解释器版本下载对应的一份。程序不写入系统 Python 环境，依赖与浏览器缓存均放在用户目录下。

## 手把手安装与使用

### 第 1 步：运行安装脚本

**Linux / macOS**

```bash
curl -fsSL https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.sh | sh
```

**Windows 10/11 x64（PowerShell）**

```powershell
irm https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.ps1 | iex
```

安装过程会依次执行：

1. 识别系统与 CPU 架构，检查 64 位 Python 3.10–3.14，缺失时尝试自动安装
2. 下载 `delta_key.py` 与当前平台、当前 Python 次版本对应的核心包（优先 jsDelivr，失败时回退 GitHub Release）
3. 校验并解压核心包到 `core/<平台>/py<版本>/`
4. 执行 `--setup`，把 Python 依赖装入 `.deps/pyXY/`，并准备浏览器（桌面为 Camoufox，Termux 为 Chromium）
5. 自检通过后直接打开终端面板

默认安装目录为 `~/delta-key`（Windows 为 `%USERPROFILE%\delta-key`）。终端出现 `环境就绪` 与 `安装完成。` 即表示安装成功。

桌面首次安装需要下载约 1.3 GB 的 Camoufox 浏览器，Termux 原生安装需要下载系统 Chromium 与约 60 MB 的 Playwright 驱动，耗时取决于网络。中途关闭终端后重新运行同一条安装命令即可继续，已下载的缓存会保留。

### Android Termux（原生，无需 proot）

支持在原生 Termux 中直接运行，不需要 proot、Ubuntu、Root 或外接电脑。浏览器层使用 Termux 的 Chromium（来自 `x11-repo`），通过 Playwright 以 CDP 驱动；桌面系统仍使用 Camoufox。安装脚本会下载 `android_arm64` 核心包，并在 `--setup` 中安装 Chromium、Node.js、`python-greenlet`、`python-cryptography` 与 Playwright 的 arm64 驱动。

需要 Termux（F-Droid 或 GitHub 新版）、64 位 arm64 设备、Python 3.10–3.14、1 GB 以上可用存储，以及能够访问 Termux 软件源、PyPI 与 jsDelivr/GitHub 的网络。建议插电操作。

1. 更新 Termux 软件源并确认 Python 与 curl：

```bash
pkg update -y
pkg install -y python curl ca-certificates
```

2. 获取并运行安装脚本。移动网络经常重置 `raw.githubusercontent.com`，下面的循环依次尝试 jsDelivr 镜像：

```bash
cd ~
rm -f dk-install.sh dk-install.sh.part
for u in \
  https://fastly.jsdelivr.net/gh/Caesar1486/delta-key@v4.3.1/install.sh \
  https://testingcf.jsdelivr.net/gh/Caesar1486/delta-key@v4.3.1/install.sh \
  https://gcore.jsdelivr.net/gh/Caesar1486/delta-key@v4.3.1/install.sh; do
  echo "尝试 $u"
  if curl -fsSL --connect-timeout 8 -m 45 -o dk-install.sh.part "$u"; then
    mv dk-install.sh.part dk-install.sh
    break
  fi
done
sh dk-install.sh
```

Android 核心包内的 PyArmor 运行时已加入对应版本的 `libpython3.X.so` 依赖和 Termux 库路径，启动器在加载加密核心前也会把 `libpython` 预加载到全局符号表，避免 Termux 上出现 `dlopen failed: cannot locate symbol`。

安装脚本会依次完成：下载 `delta_key.py` 与 `core/android_arm64/py<版本>.zip`，安装依赖，调用 `--setup` 安装系统 Chromium 与 Playwright 驱动，最后打开终端面板。首次安装 `--setup` 会通过 `pkg` 安装 `x11-repo`、`chromium`、`nodejs`、`python-greenlet`、`python-cryptography`，并用 pip 安装 `requests`、`websocket-client`、`pyee` 与 Playwright。脚本不会下载 1.3 GB 的 Camoufox 浏览器。

3. 以后从 Termux 启动：

```bash
cd ~/delta-key
python3 delta_key.py
```

升级版本时重新运行上面的安装脚本，它会覆盖 `delta_key.py` 与对应核心包并保留 `.deps/`、`.vault/` 和 `config.json`；只在旧目录执行 `python3 delta_key.py --setup` 不会更新启动器。

安装过程为单行进度条：`[######----] 3/6` 表示当前阶段，右侧显示旋转标记与已用时间；pip 下载 Python 依赖或 Playwright 时显示实时百分比，例如 `[###---] 5/6 Playwright 49% | 3s`，宽屏额外显示已下载/总量。窄屏会自动缩短标签，不会换行。

依赖下载默认按阿里云、腾讯云、清华、中科大的顺序探测最快的 PyPI 镜像，官方源放在最后兜底；第 5 步下载 Playwright 驱动前会并发测速各镜像再选择，若当前镜像超过 20 秒没有进度或速度低于 80 KB/s，会自动终止并切换下一个，不再卡在单个慢源上。可用环境变量 `PIP_INDEX_URL` 指定自己的镜像，该地址会优先参与测速。

环境异常时可运行 `python3 delta_key.py --doctor` 查看 Chromium、Node.js 与 Playwright 路径，或重新运行安装脚本补齐依赖。

注意事项：

- Termux 进程在息屏或切到后台后可能被 Android 回收；运行前可执行 `termux-wake-lock`，结束后执行 `termux-wake-unlock`。
- 手机端使用 Chromium 代替 Camoufox，验证码页面的渲染与点击流程已按桌面视口（1280×800）适配；首次启动浏览器会慢于电脑。
- Termux 软件源下载失败时，先执行 `termux-change-repo` 选择可用镜像，再重新运行安装脚本或 `--setup`。
- 该方案使用 Termux 官方 Chromium、Node.js 与 Playwright 的 Android 平台补丁；当前验证环境为 Linux x86_64，原生 Termux 上已能启动面板，但尚未在真机完成完整密钥解析验证。遇到报错请用 `python3 delta_key.py --debug` 保留截图与终端输出。

### 第 2 步：首次配置

首次启动且没有保存链接与 Cookie 时，面板直接进入引导：

1. 粘贴完整的 LootLabs 分享链接，按回车。
2. 按提示粘贴 LootLabs Cookie，按回车。输入过程不回显；已有保存值时直接回车可沿用；没有 Cookie 时可留空跳过。
3. 程序自动开始解析，显示阶段进度与百分比。全新链接通常需要 25–38 秒。
4. 成功后显示 `FREE_` 开头的密钥；按 `c` 复制，按 `Enter` 继续，按 `q` 回主菜单。

链接与 Cookie 会写入本地加密保险库，下次启动无需重新输入。

### 第 3 步：日常使用

打开终端执行：

```bash
cd ~/delta-key
python3 delta_key.py
```

Windows：

```powershell
cd $HOME\delta-key
py -3 delta_key.py
```

也可以直接双击安装目录中的 `start.bat`。进入面板后：

- 选择 `01 解析密钥`：使用已保存的链接与 Cookie 解析；结果缓存命中时直接返回密钥。
- 选择 `02 设置链接`：更换并保存 LootLabs 分享链接。
- 选择 `03 设置 Cookie`：更换或清除 LootLabs Cookie。
- 选择 `04 密钥中心`：查看记录、缓存、浏览器状态与本地数据信息。
- 选择 `09 退出`，或按 `q`：关闭浏览器与面板。

### 第 4 步：更新与卸载

- **更新**：重新运行第 1 步的安装命令，或重新下载最新 Release。程序文件与核心包会更新，`.vault/`、`config.json`、`.deps/` 保留。
- **自定义目录**（Linux / macOS / Termux）：

```bash
curl -fsSL https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.sh | sh -s -- --dir ~/apps/delta-key
```

- **只安装不启动**：在命令末尾追加 `--no-run`；Windows 可设置 `$env:DELTA_KEY_NO_RUN = "1"` 后再运行安装脚本。
- **卸载**：删除安装目录即可移除程序、核心包、依赖与本地保险库。桌面版浏览器缓存位于用户缓存目录，如需彻底清理可一并删除 Camoufox 缓存目录。

### 手动安装

不方便运行安装脚本时，可以手动放置文件：

1. 从 [Releases](https://github.com/Caesar1486/delta-key/releases) 下载 `delta_key.py` 与对应平台、对应 Python 版本的核心压缩包 `delta_core_<平台键>_py<版本>.zip`。
2. 建立目录 `core/<平台键>/py<版本>/`，例如 Linux x86_64 + Python 3.12 对应 `core/linux_x64/py312/`，把压缩包内文件解压到该目录；目录内应直接包含 `manifest.json`、`dk_*.py`、`dv_*.py`、`ui_*.py` 与 `pyarmor_runtime_000000/`。
3. 在程序目录执行：

```bash
python3 delta_key.py --setup
python3 delta_key.py
```

平台键与 Python 版本必须和当前解释器一致，否则启动器会提示缺少运行时或版本不匹配。

## Cookie：作用与获取方法

### Cookie 是什么

Cookie 是浏览器访问 `links.lootlabs.gg` 时保存的会话数据，通常包含 `uid`、`__stripe_mid`、`__stripe_sid` 等字段，用来标识当前 LootLabs 登录会话。它相当于临时登录凭据，不等同于账号密码，也有有效期。

Delta Key 将 Cookie 作为请求头，仅用于访问 LootLabs 域名白名单内的链接（如 `links.lootlabs.gg`、`loot-link.com` 等）。发送前会校验链接域名，非 LootLabs 链接会被直接拒绝，不会发送页面请求或 Cookie；跨域重定向时也会移除自定义 Cookie 头。部分链接可以不携带 Cookie 解析；当页面要求登录会话、返回 403 或会话失效时，需要填入有效的 LootLabs Cookie。

Cookie 可以留空，也可以随时通过主菜单 `03 设置 Cookie` 更换。保存后的 Cookie 会进入 AES-256-GCM 加密保险库。

### 如何获取 Cookie

推荐在电脑浏览器中操作（Chrome、Edge 或 Firefox 均可），并先登录 LootLabs：

1. 打开 `https://links.lootlabs.gg/`，等待页面加载完成。
2. 按 `F12` 打开开发者工具，切换到 **Network（网络）** 面板。
3. 刷新页面，在请求列表中找到发往 `links.lootlabs.gg` 的请求（可按 `lootlabs` 过滤，通常是第一个文档请求或 `s?...` 请求）。
4. 选中该请求，打开 **Headers（标头）**，找到 **Request Headers（请求标头）** 中的 `Cookie` 一行。
5. 复制 `Cookie` 的完整值，形如：

```text
uid=...; __stripe_mid=...; __stripe_sid=...
```

6. 把整段文本粘贴到面板的 Cookie 输入框，或传给命令行参数 `-c`。面板会自动去掉开头的 `Cookie:` 前缀。

如果 Request Headers 中看不到 Cookie，可以改用 **Application（应用）→ Storage → Cookies → `https://links.lootlabs.gg`**，把需要的字段按 `name=value; name2=value2` 的格式拼接。Firefox 对应 **Storage → Cookies**。

注意：

- 请使用自己浏览器里的 Cookie，不要粘贴他人提供的 Cookie。
- Cookie 具有登录态效力，不要发到群聊、Issue、截图或公开日志中。
- Cookie 过期或被服务端注销后，重新按上述步骤获取，并在面板中选择 `03 设置 Cookie`。
- 程序只向 LootLabs 域名白名单内的链接发送 Cookie；误填其他域名时会在设置链接或解析前被拒绝，不会把 Cookie 发出去。
- 手机浏览器通常不提供完整的开发者工具；可先在电脑浏览器登录同一 LootLabs 账号，获取 Cookie 后粘贴到面板。如果提示会话无效，改在运行程序的设备上用支持开发者工具的浏览器重新获取。

## 运行流程

### 安装阶段

```text
install.sh / install.ps1
  ├─ 识别系统与架构
  ├─ 检查 64 位 Python 3.10–3.14，必要时安装
  ├─ 下载 delta_key.py 与 core/<平台>/py<版本>.zip
  ├─ 校验压缩包并解压到 core/<平台>/py<版本>/
  ├─ python delta_key.py --setup
  │    ├─ 桌面：安装 requests / websocket-client / cryptography / camoufox 到 .deps/pyXY/，获取 Camoufox 浏览器
  │    └─ Termux：安装 Chromium / Node.js / python-greenlet / python-cryptography，pip 安装 Playwright arm64 驱动
  └─ 启动终端面板
```

### 启动阶段

```text
python delta_key.py
  ├─ 查找受支持的 64 位 Python 3.10–3.14
  ├─ 读取 core/<平台>/py<版本>/manifest.json
  ├─ 校验平台、Python 次版本、模块文件与原生运行时
  ├─ 通过 pyarmor_runtime 加载 18 个受保护模块块
  └─ 运行核心 main()：进入终端面板或命令行模式
```

### 解析流程

```text
输入链接与 Cookie（首次或更换时）
  │
  ├─ 结果缓存：key 尚未过期 → 直接返回密钥
  │
  ├─ ticket 缓存：已有目标地址 → 查询 Platoboost 会话状态
  │    └─ 已获取密钥且在有效期内 → 返回密钥
  │
  └─ 完整流程
       ├─ 请求 LootLabs 分享页，取得会话参数
       ├─ 浏览器打开验证页面，完成 Cloudflare Turnstile（桌面 Camoufox / Termux Chromium）
       ├─ 提交验证，后台发送完成通知并解析 WebSocket 消息，取得 Platoboost 目标地址
       ├─ 查询 Platoboost 状态；未出钥则打开页面按状态推进（可重试错误自动重试一次）
       └─ 提取 FREE_ 开头的密钥，写入结果缓存、历史记录与分段耗时
```

结果缓存命中时不会启动浏览器，核心耗时接近 0 秒；ticket 仍在有效期内时只查询一次 Platoboost 状态接口，约 1 秒；全新链接需要完成完整验证流程。密钥过期时间由服务端返回，剩余时间按当前时间实时递减。

同一链接的缓存键会忽略域名大小写、末尾斜杠、fragment 与常见追踪参数（`utm_*`、`fbclid`、`gclid` 等），LootLabs 自身的查询参数保持不变；v4.2.0 及更早版本写入的原始缓存键仍可读取，命中后自动迁移。每次解析会按阶段累计实际耗时（缓存、分享页、任务、验证、校验、回传、状态、页面流程），在结果页、历史详情、密钥中心总览与命令行日志中展示，`--json` 的 `timings` 字段同步输出。

`--no-cache` 会跳过结果缓存与 ticket 缓存，强制走完整流程。

## 支持平台

| 平台 | 架构 | 平台键 | 安装方式 | 验证状态 |
| --- | --- | --- | --- | --- |
| Linux | x86_64 | `linux_x64` | `install.sh` | 已实机验证：安装脚本、Python 3.10–3.14 核心加载、`--setup`/`--doctor` |
| Linux | arm64 | `linux_arm64` | `install.sh` | 运行时已构建，未实机验证 |
| Android Termux（原生） | arm64 | `android_arm64` | Termux 内运行 `install.sh` | 运行时已构建，安装与面板启动已实机验证，尚未在真机完成完整解析验证 |
| macOS | Intel | `macos_x64` | `install.sh` | 运行时已构建，未实机验证 |
| macOS | Apple Silicon | `macos_arm64` | `install.sh` | 运行时已构建，未实机验证 |
| Windows 10/11 | x64 | `windows_x64` | `install.ps1`、`start.bat` | 运行时已构建，未实机验证 |

仓库按 6 个平台键 × 5 个 Python 版本生成 30 个核心包，每个组合绑定对应的平台与 Python 次版本，不能混用。其中 `android_arm64` 对应原生 Android Termux 的 Python 环境，浏览器层改为系统 Chromium 与 Playwright。

不在支持范围的环境：32 位 x86、Windows ARM64、Linux armv7、Linux riscv64、x86 架构的 Android，以及 Python 3.10 以下或 3.15 以上版本。

Python 与依赖说明：

- 启动器使用标准库，语法兼容 Python 3.8，仅用于在版本不匹配时给出提示并切换到受支持的 Python。
- 自动查找顺序：`python3.13` → `3.12` → `3.11` → `3.14` → `3.10` → `python3` → `python`；Windows 下依次使用 `py -3.13`、`-3.12` 等。
- 依赖安装在程序目录的 `.deps/pyXY/`，按 Python 次版本隔离。
- 桌面浏览器优先执行 `python -m camoufox fetch`；遇到 GitHub API 403 或下载失败时，从 Camoufox 官方 GitHub Release 下载对应平台压缩包，校验路径后解压到 Camoufox 缓存目录。
- Android Termux 使用 `pkg` 安装的 Chromium 与 pip 安装的 Playwright arm64 驱动；驱动只保留 arm64 平台包与补丁后的启动脚本，不需要下载 Camoufox。

## 命令行用法

不带参数直接运行进入终端面板；带链接、`--no-input` 或 `--json` 时走命令行模式。

```bash
python3 delta_key.py [url] [选项]
```

直接传入链接与 Cookie：

```bash
python3 delta_key.py -c "uid=...; __stripe_mid=...; __stripe_sid=..." "https://links.lootlabs.gg/s?..."
```

也可以使用环境变量：

```bash
export LOOTLABS_COOKIE="uid=...; __stripe_mid=...; __stripe_sid=..."
python3 delta_key.py "https://links.lootlabs.gg/s?..."
```

标准输出只写密钥，进度日志写 stderr：

```bash
python3 delta_key.py -c "$COOKIE" "$LINK" 2>/dev/null
```

使用已保存的链接与 Cookie：

```bash
python3 delta_key.py --no-input
python3 delta_key.py --no-input --json
```

检查与修复环境：

```bash
python3 delta_key.py --setup
python3 delta_key.py --doctor
```

`--setup` 检查 Python、依赖、浏览器与核心运行时，缺什么装什么；`--doctor` 输出依赖版本、浏览器路径、配置、保险库与缓存状态。

参数列表：

```text
url                    LootLabs 链接；省略时使用已保存链接
-c, --cookie COOKIE    LootLabs Cookie；也可用环境变量 LOOTLABS_COOKIE
--setup                检查并自动安装依赖与浏览器（桌面 Camoufox / Termux Chromium）
--doctor               检查 Python、依赖、浏览器、配置与保险库
--no-cache             忽略结果与 ticket 缓存，完整重跑 LootLabs
--no-input             跳过交互询问，直接使用参数和已保存配置
--json                 以 JSON 输出结果，进度日志仍走 stderr
--timeout SECONDS      等待 WebSocket 的秒数，默认读取配置（90）
--debug                失败时保存截图与 HTML 到 debug/
--tui                  强制启动终端面板
--cli                  强制使用命令行模式
-h, --help             显示帮助
-V, --version          显示版本
```

`--json` 输出字段：`ok`、`key`、`minutesLeft`、`source`、`elapsed`、`saved_at`、`expires_at`、`timings`（各阶段实际耗时，单位秒），部分场景附带 `targetHost`。输出不包含完整链接与 Platoboost ticket。

退出码：`0` 成功，`1` 运行失败，`2` 参数或配置错误。

## 面板说明

主菜单：

| 序号 | 功能 | 说明 |
| --- | --- | --- |
| 01 | 解析密钥 | 使用已保存链接与 Cookie；结果缓存命中时直接使用缓存 |
| 02 | 设置链接 | 更换并保存 LootLabs 分享链接，可立即解析 |
| 03 | 设置 Cookie | 更换或清除 LootLabs Cookie |
| 04 | 密钥中心 | 总览、记录、缓存、浏览器、保险库 |
| 05 | 浏览器预热 | 在后台提前启动浏览器（桌面 Camoufox / Termux Chromium） |
| 06 | 复制密钥 | 复制最近一次获取的密钥 |
| 07 | 偏好设置 | 缓存、自动复制、浏览器预热、历史条数 |
| 08 | 清除数据 | 按项删除 Cookie、链接、缓存、记录 |
| 09 | 退出 | 关闭浏览器并退出面板 |

界面样式：

- 标题字使用斜体双线 `DELTA KEY`：58 列手机终端显示单行 Slant，40 列窄屏显示双行 Slant，终端较矮时退化为单行 Bubble 或纯文字。
- 盒框、选中条与进度条采用 24 位色渐变；选中项为青蓝→紫→粉渐变底，深色终端下对比度稳定。
- 面板在 raw 模式下统一输出 CRLF，输入页、进度页与结果页不会再逐行右移。
- 结果页的 37 位密钥（`FREE_` + 32 位十六进制）在宽屏单行显示，窄屏按可用宽度均分为多行，不截断也不留单字孤行。
- 结果页、历史详情与密钥中心总览显示 `分段` 耗时；结果页同时显示总耗时与来源。
- 文案只说明当前操作与状态；窄屏自动隐藏菜单副说明，保留主标签与数字键。

按键约定：

- 主菜单：`↑↓` 或 `1-9` 选中，`Enter` 确认，`r` 刷新，`q` 退出。
- 密钥中心：`←→` / `Tab` / `Home` / `End` 切页，`↑↓` 滚动列表，数字选中条目后按 `Enter` 查看详情、复制或立即解析，`c` 复制密钥，`r` 刷新，`q` 返回。
- 结果卡：`c` 复制密钥，`Enter` 继续，`q` 回主菜单。
- 输入页：`q` 取消；Cookie 输入不回显；回车留空表示沿用已保存值。
- 进度页：阶段百分比、`█/░` 进度条；步骤文字按终端宽度截断。

速度参考（Linux x86_64 实测）：

| 场景 | 耗时 | 说明 |
| --- | --- | --- |
| 同一链接、密钥有效期内再次查询 | 核心 0.0s，界面约 0.36s | 结果缓存直接返回，剩余时间按真实时间递减 |
| ticket 仍在有效期内 | 约 1s | 只查询一次 Platoboost 状态接口 |
| 全新链接 | 约 25–38s | 启动浏览器、加载 Turnstile 并等待验证通过；实际耗时以结果页 `分段` 为准 |

各阶段耗时以本机实测为准。v4.3.0 将 `/td` 完成通知改为后台发送、缩短 Turnstile token 与页面状态轮询间隔、复用 Platoboost 状态接口连接，并将页面打开后的固定等待交给页面状态轮询；Turnstile 组件渲染等待与 Platoboost 页面按钮等待仍保留保守值，避免提高失败率。

## 核心保护与本地保险库

### 核心模块

核心模块 `delta_vault`、`delta_key`、`delta_ui` 在构建时去除注释与 docstring，`DeltaPanel` 拆成 5 个 mixin，再拆成 15 个模块块，由 PyArmor 9.3.2 混淆并绑定到平台原生运行时（`pyarmor_runtime.so` / `.pyd`）。

仓库中保存启动器 `delta_key.py`、安装脚本与 `core/<平台键>/py<版本>.zip`。每个压缩包包含 `manifest.json`、18 个受保护模块块与 `pyarmor_runtime_000000/`。启动器读取清单并校验版本、平台、Python 次版本、模块文件与运行时存在性，加载顺序为 `delta_vault` → `delta_key` → `delta_ui`，同一模块的多个块合并到独立命名空间后交给核心 `main`。

保护范围：PyArmor 字节码与原生运行时提高静态阅读和修改成本，启动器与安装脚本会拒绝缺失或被改动的核心文件。离线程序运行时会将字节码加载到内存，保护强度限于静态防护与篡改检测。当前核心包由 PyArmor 9.3.2 trial 版生成，适用于非商业分发；商业用途需要商业授权或原生实现。

### 本地保险库

- 存储位置：`.vault/secrets.dat`
- 内容：LootLabs 链接、Cookie、链接缓存、ticket 缓存、密钥结果与历史记录
- 加密算法：AES-256-GCM（AEAD），每个文件使用独立的 12 字节随机 nonce，AAD 为 `delta-key:vault:v1`
- 密钥派生：32 字节随机主密钥经 HKDF-SHA256 派生加密密钥
- 主密钥：默认保存在 `.vault/master.key`（权限 600），也可通过环境变量 `DELTA_KEY_MASTER_KEY` 提供 Base64 编码的 32 字节密钥
- 写入方式：临时文件 + `os.replace` 原子替换，权限 600
- `config.json` 只保存偏好设置，不保存链接与 Cookie
- 旧版明文配置与 `.cache/links.json` 首次运行时迁移进保险库并删除明文缓存

主密钥丢失或替换后，已有保险库无法解密，只能删除 `.vault/` 重新录入。`.vault/`、`config.json`、`debug/`、`.deps/` 属于本地运行数据，已写入 `.gitignore`。迁移或备份时携带 `.vault/` 目录并妥善保管主密钥。

详见 [SECURITY.md](SECURITY.md)。

## 文件结构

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

运行后会在程序目录生成：

- `.vault/master.key`、`.vault/secrets.dat`：主密钥与加密保险库
- `config.json`：偏好配置
- `.deps/pyXY/`：按 Python 次版本隔离的第三方依赖
- `debug/`：`--debug` 或失败时写入的截图与 HTML
- `core/`：安装脚本或手动解压得到的运行时目录，只保留当前平台与当前 Python 版本即可

## 常见问题

**提示缺少核心运行时或版本不匹配**

重新运行 `install.sh` 或 `install.ps1`，让脚本按当前平台与 Python 版本下载核心包。同一目录下不要混放不同 Python 次版本或不同平台的核心运行时。

**官方 fetch 下载浏览器失败**

启动器会自动改为直连 GitHub Release 下载 Camoufox。若两者都失败，检查网络能否访问 `github.com` 与 `release-assets.githubusercontent.com`，然后重跑：

```bash
python3 delta_key.py --setup
```

**依赖安装中途失败**

删除程序目录下的 `.deps/pyXY/` 后重新运行 `--setup`。国内网络可通过 `PIP_INDEX_URL` 指定可用镜像。

**Termux 安装或浏览器启动失败**

先在 Termux 内执行 `python3 delta_key.py --doctor`，确认 `chromium` 与 `node` 路径存在。缺少依赖时运行 `python3 delta_key.py --setup` 重新准备；软件源下载失败时先执行 `termux-change-repo` 切换镜像。若日志提示 `Unsupported platform: android`，删除 `.deps/pyXY/` 后重新运行 `--setup`，让启动器重装并修补 Playwright 驱动。

**Python 版本不在支持范围**

运行环境要求 64 位 Python 3.10–3.14。启动器会尝试切换到本机已安装的受支持版本；若本机只有 3.8、3.9 或 3.15 及以上版本，重新运行安装脚本安装 3.10–3.14，或手动安装后重试。

**保险库打不开**

主密钥被删除、替换，或 `DELTA_KEY_MASTER_KEY` 与创建保险库时使用的密钥不一致。保险库无法恢复，只能删除 `.vault/` 重新录入链接与 Cookie。

**面板退出后终端按键异常**

正常退出会恢复终端模式。若进程被强制终止，可在终端执行 `reset` 恢复。

**链接解析失败或提示会话无效**

先确认链接完整且未过期，再检查 Cookie 是否过期。按 [Cookie：作用与获取方法](#cookie作用与获取方法) 重新获取 Cookie，并通过 `03 设置 Cookie` 或 `-c` 参数传入。仍失败时运行 `python3 delta_key.py --debug`，查看 `debug/` 中的截图与 HTML。

**如何更换 Python 版本**

安装脚本按当前找到的 Python 次版本下载对应核心包。更改系统默认 Python 后重新运行安装脚本，会下载新版本核心包；旧版本目录可以删除。

## 使用边界

- 支持 LootLabs → Platoboost 流程中“完成 Cloudflare 验证后直接返回密钥”的任务。Google / Discord 登录解锁、hCaptcha、Linkvertise、Work.ink 等类型会返回错误。
- 全新链接必须完成 Cloudflare Turnstile 验证，实际耗时受网络与验证页面影响；结果缓存命中时才能立即返回。
- 目标 ticket 过期后需要重新走完整解析。
- 验证环境为 Linux x86_64：安装脚本完整流程、Python 3.10–3.14 核心加载与 `--doctor` 已通过；macOS、Windows、Linux arm64 与 Android Termux 的运行时已构建，安装与运行路径按同一接口实现，尚未实机验证。Android Termux 的 Chromium 路径已按 Termux 官方包与 Playwright 手机端补丁实现，真机验证时需留意浏览器启动与 Turnstile 通过情况。
- 服务端接口或页面结构变化可能影响解析流程，需要通过 Release 更新。
- 本项目用于个人学习与自动化测试；使用前请确认符合 LootLabs、Platoboost 及相关服务的使用条款。

## License

[MIT](LICENSE)