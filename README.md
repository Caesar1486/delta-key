# Delta Key

[![License](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%E2%80%933.14-3776ab.svg?style=flat-square)](https://www.python.org/)
[![Version](https://img.shields.io/badge/version-4.1.0-brightgreen.svg?style=flat-square)]

LootLabs → Platoboost（Delta）密钥工具。输入专属分享链接与 LootLabs Cookie，自动完成 Cloudflare Turnstile 验证、WebSocket 目标地址解析与 Platoboost 状态查询，输出 `FREE_` 开头的 32 位十六进制卡密。

v4.1.0 采用原生保护发行：核心模块去除注释与 docstring 后交给 PyArmor 9.3.2 分块混淆，按平台与 Python 次版本生成原生运行时；启动器 `delta_key.py` 负责环境检查、依赖与 Camoufox 浏览器安装、运行时校验和面板启动。

## 特性

- **开箱即用**：安装脚本自动准备 64 位 Python 3.10–3.14、Python 依赖与 Camoufox 浏览器；日常运行时发现缺失的依赖或浏览器也会自动补装
- **原生保护核心**：仓库不保存核心模块明文；15 个混淆模块由原生运行时（`.so` / `.pyd`）加载，启动器按清单校验版本、平台与完整性
- **秒解路径**：结果缓存直接出钥，核心耗时 0.0s，界面约 0.36s 刷新出钥；ticket 缓存约 1s；全新链接 20–45s
- **终端面板**：数字选项 + 回车确认，↑↓ 滚动，单行点状旋转进度条与 `█/░` 阶段进度，适配 720×1612 竖屏
- **密钥中心**：总览、记录、缓存、引擎、保险库五个分页，可查看、复制、切换链接
- **多平台**：Linux、macOS、Windows 10/11 x64、Android Termux，共 6 种 64 位目标；提供 `install.sh`、`install.ps1` 与 `start.bat`
- **Python 版本范围**：运行环境要求 Python 3.10–3.14（64 位）；低版本或过新版本会自动寻找并切换到本机已安装的受支持解释器

## 安装

### Linux / macOS / Android Termux

```bash
curl -fsSL https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.sh | sh
```

安装脚本会依次完成：识别平台 → 检查/安装 64 位 Python 3.10–3.14 → 通过 jsDelivr 精确版本镜像下载 `delta_key.py` 与当前平台/当前 Python 版本的加密核心包（失败时回退 GitHub）→ 校验并解压到 `core/<平台>/py<版本>/` → 执行 `python delta_key.py --setup` 安装依赖和 Camoufox 浏览器 → 打开面板。默认安装到 `~/delta-key`，重复运行即可更新，`.vault/`、`config.json`、`.deps/` 会保留。

Termux 下若没有 `curl`，先执行 `pkg install curl`。脚本用 `pkg install python` 安装 Python，当前 Termux 仓库版本在 3.10–3.14 范围内即可。

可用参数：

```bash
curl -fsSL https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.sh | sh -s -- --dir ~/apps/delta-key
curl -fsSL https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.sh | sh -s -- --no-run
```

- `--dir PATH`：指定安装目录
- `--no-run`：只下载、装环境并自检，不进入面板

### Windows 10/11（x64）

在 PowerShell 中运行：

```powershell
irm https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.ps1 | iex
```

脚本优先使用 `py` 启动器寻找 64 位 Python 3.10–3.14；找不到时用 `winget` 或 `choco` 安装 Python 3.12，随后下载启动器与 `windows_x64` 核心包、执行 `--setup` 并进入面板。默认安装到 `%USERPROFILE%\delta-key`。安装完成后可双击目录中的 `start.bat` 打开面板，或手动运行：

```powershell
cd $HOME\delta-key
py -3 delta_key.py
```

可用环境变量：`DELTA_KEY_DIR`（安装目录）、`DELTA_KEY_NO_RUN=1`（安装后不进入面板）。

### 手动安装

1. 从 [Releases](https://github.com/Caesar1486/delta-key/releases) 下载 `delta_key.py` 和对应平台的 `delta_core_<平台>_py<版本>.zip`（平台与版本对照见下表）
2. 将压缩包解压到程序目录下的 `core/<平台>/py<版本>/`，目录内应直接看到 `manifest.json`、`dk_*.py` 与 `pyarmor_runtime_000000/`
3. 运行 `python delta_key.py --setup` 安装依赖并下载浏览器，再运行 `python delta_key.py` 打开面板

| 系统 | 平台键 |
| --- | --- |
| Windows 10/11 x64 | `windows_x64` |
| Linux x86_64 | `linux_x64` |
| Linux arm64 | `linux_arm64` |
| macOS Intel | `macos_x64` |
| macOS Apple Silicon | `macos_arm64` |
| Android Termux arm64 | `android_arm64` |

启动器只依赖标准库，语法按 Python 3.8 编写用于在过旧解释器上给出提示并切换到受支持版本；核心运行时覆盖 Python 3.10–3.14，超出范围会提示重新安装，不再支持 3.8、3.9 与 3.15+。

## 快速开始

首次启动没有链接和 Cookie 时会直接进入引导：

1. 粘贴完整 LootLabs 分享链接（`https://links.lootlabs.gg/s?...`），回车
2. 粘贴 LootLabs Cookie，回车（不回显，自动去掉 `Cookie:` 前缀）
3. 自动开始解析，完成后显示 `FREE_...` 卡密并尝试复制到剪贴板

之后启动只需选择 `01 一键秒解` 并回车。

### 命令行调用

```bash
python3 delta_key.py -c "uid=...;__stripe_mid=...;__stripe_sid=..." "https://links.lootlabs.gg/s?..."
```

标准输出只有密钥，进度日志走 stderr：

```bash
python3 delta_key.py -c "$COOKIE" "$LINK" 2>/dev/null
```

使用已保存的链接与 Cookie：

```bash
python3 delta_key.py --no-input
python3 delta_key.py --no-input --json
```

### 检查与修复环境

```bash
python3 delta_key.py --setup
python3 delta_key.py --doctor
```

`--setup` 会检查 Python、依赖、浏览器与原生保护核心，缺什么装什么；`--doctor` 输出依赖版本、浏览器路径、配置、保险库与缓存状态。

## 面板操作

主菜单：

| 序号 | 功能 | 说明 |
| --- | --- | --- |
| 01 | 一键秒解 | 使用已保存链接与 Cookie，结果缓存命中直接出钥 |
| 02 | 输入链接 | 更换并加密保存链接，可直接进入解析 |
| 03 | 更新 Cookie | 更换并加密保存 Cookie |
| 04 | 密钥中心 | 总览 · 记录 · 缓存 · 引擎 · 保险库 |
| 05 | 引擎预热 | 让 Camoufox 在后台提前启动 |
| 06 | 复制密钥 | 复制最近一次拿到的密钥 |
| 07 | 偏好设置 | 缓存、自动复制、常驻预热、历史条数 |
| 08 | 清除数据 | 按项清除 Cookie、链接、缓存、记录 |
| 09 | 退出 | 关闭浏览器并退出面板 |

按键约定：

- 主菜单：`↑↓` 或 `1-9` 选中，`Enter` 确认，`r` 刷新，`q` 退出
- 密钥中心：`←→` / `Tab` / `Home` / `End` 切页，`↑↓` 滚动列表，数字选中条目后按 `Enter` 查看详情、复制或立即秒解，`c` 复制密钥，`r` 刷新，`q` 返回
- 结果卡：`c` 复制密钥，`Enter` 继续，`q` 回主菜单
- 输入页：`q` 取消；Cookie 输入不回显；回车留空表示沿用已保存值
- 进度页：阶段百分比 + `█/░` 进度条；步骤文字过长时按终端宽度截断

## 速度说明

| 场景 | 实测耗时 | 说明 |
| --- | --- | --- |
| 同一链接、24 小时内再次查询 | 核心 0.0s，界面约 0.36s | 结果缓存直接返回，密钥剩余时间随真实时间递减 |
| ticket 仍在有效期内 | 约 1s | 只查询一次 Platoboost 状态接口 |
| 全新链接 | 约 25–38s | 启动 Camoufox、加载 Cloudflare Turnstile 并等待验证通过 |

结果缓存命中时不会启动或等待浏览器：面板先查保险库里的结果与 ticket 缓存，命中后直接跳到结果卡，后台预热继续独立进行。全新链接的耗时主要卡在 Turnstile 页面加载与验证；token 与任务 urid 绑定，不能跨链接复用（服务端返回 403）。

## 运行环境与平台

| 平台 | 架构 | 平台键 | 安装方式 | 状态 |
| --- | --- | --- | --- | --- |
| Linux | x86_64 | `linux_x64` | `install.sh` | Python 3.10–3.14 核心加载已实测；3.12 完整安装与面板启动已实测 |
| Linux | arm64 | `linux_arm64` | `install.sh` | 已构建；未在 arm64 实机测试 |
| Android Termux | arm64 | `android_arm64` | `install.sh` | 已构建；未在 Termux 实机测试 |
| macOS | Intel | `macos_x64` | `install.sh` | 已构建；未在 macOS 实机测试 |
| macOS | Apple Silicon | `macos_arm64` | `install.sh` | 已构建；未在 macOS 实机测试 |
| Windows 10/11 | x64 | `windows_x64` | `install.ps1`、`start.bat` | 已构建；未在 Windows 实机测试 |

已移除 32 位 x86、Windows ARM64、Linux armv7 与 riscv64：这些环境没有官方 Camoufox 浏览器包，或原生运行时与浏览器环境不完整。

Python 与依赖：

- 运行环境：64 位 Python 3.10–3.14
- 启动器：语法兼容 Python 3.8，仅用标准库，用于在过低或过高版本上提示并自动切换；`--version`、`--help` 不触发环境安装
- 核心运行时：每个 Python 次版本单独生成，不能跨次版本混用
- 自动切换顺序：`python3.13` → `3.12` → `3.11` → `3.14` → `3.10` → `python3` → `python`；Windows 下用 `py -3.13`、`-3.12` 等依次探测
- 第三方依赖：`requests>=2.31.0`、`websocket-client>=1.6.0`、`cryptography>=42.0.0`、`camoufox==0.5.9`
- 依赖安装到程序目录的 `.deps/pyXY/`，不修改系统 Python 环境；每个 Python 次版本使用独立目录
- 浏览器：优先执行 `python -m camoufox fetch`；遇到 GitHub API 403 或 fetch 失败时，直接从 Camoufox 官方 GitHub Release 下载对应平台压缩包（约 1.2 GB），校验路径后解压到 Camoufox 缓存目录

## 加密模型

### 原生保护核心

核心由仓库外的 `build_native.py` 生成，仓库只提交产物：

- 构建时对 `delta_vault`、`delta_key`、`delta_ui` 做 AST 去 docstring、去注释处理；`DeltaPanel` 拆成 5 个 mixin，三个模块共拆为 15 个模块块，保证单块体积符合 PyArmor trial 限制
- 每个模块块由 PyArmor 9.3.2 混淆为受保护字节码，并绑定到对应平台与 Python 次版本的原生运行时（`pyarmor_runtime.so` / `.pyd`）；共 6 个平台 × 5 个 Python 版本（3.10–3.14），每个组合一个约 0.5–0.7 MB 的压缩包
- 安装脚本只下载当前平台与当前 Python 版本对应的压缩包，解压到 `core/<平台>/py<版本>/`；压缩包内包含 `manifest.json`、15 个混淆块和 `pyarmor_runtime_000000/`
- 启动器读取清单，校验版本、平台、Python 次版本、模块文件与运行时存在性；按 `delta_vault` → `delta_key` → `delta_ui` 顺序加载，同一模块的多个块合并到独立命名空间后交给核心 `main`，不落盘明文源码
- 源码不进入公开仓库，发布包不包含 `delta_core.dat` 或旧 `DK50` 密钥分片；被修改、缺失运行时或版本不匹配时直接退出

保护边界：PyArmor 原生运行时比纯 Python 内存解密更难直接提取与修改，核心代码不再以明文 `.py` 形式出现在安装包；但离线程序在运行时仍要在内存中还原可执行字节码，无法做到数学意义上的绝对不可逆。当前使用 PyArmor 9.3.2 trial 版生成，trial 仅适用于非商业分发；商业发行或更高强度需购买 PyArmor 商业授权（RFT/BCC/Themida 等）或把核心改写成原生程序。

### 本地保险库

- 敏感数据（链接、Cookie、链接/ticket 缓存、密钥结果、解题记录）统一存放在 `.vault/secrets.dat`
- 加密方式：AES-256-GCM（AEAD），每文件独立随机 12 字节 nonce，AAD 为 `delta-key:vault:v1`
- 主密钥：32 字节随机数，经 HKDF-SHA256 派生实际密钥；默认保存在 `.vault/master.key`（权限 600），也可用环境变量 `DELTA_KEY_MASTER_KEY`（Base64 编码的 32 字节）提供
- `config.json` 只保存偏好，不保存链接与 Cookie
- 写入使用临时文件 + 原子替换，权限收紧为 600
- 旧版明文 `config.json` / `.cache/links.json` 首次运行自动迁移进保险库并删除明文缓存

主密钥丢失后保险库无法恢复，只能删除 `.vault/` 重新录入。不要把 `.vault/`、`config.json`、`debug/` 提交到仓库或上传到公开位置。详见 [SECURITY.md](SECURITY.md)。

## 命令行参数

```text
python delta_key.py [url] [选项]

  url                   LootLabs 链接；省略时使用已保存链接
  -c, --cookie COOKIE   LootLabs Cookie；也可用环境变量 LOOTLABS_COOKIE
  --setup               检查并自动安装依赖与 Camoufox 浏览器
  --doctor              检查 Python、依赖、浏览器、配置与保险库
  --no-cache            忽略结果与 ticket 缓存，完整重跑 LootLabs
  --no-input            跳过交互询问，直接使用参数和已保存配置
  --json                以 JSON 输出结果，进度日志仍走 stderr
  --timeout SECONDS     等待 WebSocket 的秒数，默认读取配置（90）
  --debug               失败时保存截图/HTML 到 debug/
  --tui                 强制启动终端面板
  --cli                 强制使用命令行模式
  -h, --help            显示帮助
  -V, --version         显示版本
```

`--json` 输出字段：`ok`、`key`、`minutesLeft`、`source`、`elapsed`、`saved_at`、`expires_at`，部分场景附带 `targetHost`。不输出完整链接与 Platoboost ticket。

## 文件结构

```text
delta-key/
├── delta_key.py         公开启动器：环境检查、依赖安装、核心运行时加载、帮助与版本
├── core/                各平台 × Python 版本的原生保护核心包
│   ├── linux_x64/py310.zip … py314.zip
│   ├── linux_arm64/
│   ├── windows_x64/
│   ├── macos_x64/
│   ├── macos_arm64/
│   └── android_arm64/
├── config.example.json  偏好配置模板
├── requirements.txt     Python 依赖清单（由启动器自动安装）
├── install.sh           Linux / macOS / Termux 一键安装脚本
├── install.ps1          Windows PowerShell 安装脚本
├── start.bat            Windows 启动面板快捷方式
├── SECURITY.md          加密模型、密钥与供应链说明
├── README.md
└── LICENSE
```

运行后会在程序目录生成：

- `config.json`：偏好配置
- `.vault/master.key`、`.vault/secrets.dat`：主密钥与密文库
- `.deps/pyXY/`：按 Python 版本隔离的第三方依赖
- `debug/`：仅在 `--debug` 或失败时写入的截图与 HTML
- `core/` 由安装脚本或手动解压放置，只保留当前平台与 Python 版本的运行时

## 常见问题

**提示缺少核心运行时或版本不匹配**：重新运行 `install.sh` / `install.ps1` 下载当前平台与 Python 版本对应的核心包；不要把不同 Python 次版本或平台的运行时目录混用。

**官方 fetch 下载浏览器失败**：启动器会自动改为直连 GitHub Release 下载；若两者都失败，检查网络能否访问 `github.com` 与 `release-assets.githubusercontent.com`，然后重跑 `python delta_key.py --setup`。

**依赖装到一半失败**：删除程序目录下的 `.deps/pyXY/` 后重跑 `--setup`；国内网络可设置 `PIP_INDEX_URL` 指向可用镜像。

**Python 版本不在支持范围**：运行环境固定为 64 位 Python 3.10–3.14；启动器会尝试自动切换到本机已安装的受支持版本。只有 3.8/3.9 或 3.15+ 时，重新运行 `install.sh` / `install.ps1` 安装 3.10–3.14，或手动安装后重试。

**保险库打不开**：主密钥被删除、替换，或 `DELTA_KEY_MASTER_KEY` 与创建保险库时不一致。保险库无法恢复，只能删除 `.vault/` 重新录入。

**面板退出后终端按键异常**：脚本会恢复终端 raw 模式；若进程被强制终止，执行 `reset` 恢复。

**PyArmor 是什么**：核心模块使用了 PyArmor 9.3.2 的脚本混淆与原生运行时。它把字节码绑定到原生扩展，避免仓库出现明文源码；trial 版仅用于非商业项目，见 [SECURITY.md](SECURITY.md)。

## 已知边界

- 只支持 LootLabs → Platoboost 流程中“完成 Cloudflare 验证后直接返回密钥”的任务；Google / Discord 解锁、hCaptcha、Linkvertise、Work.ink 会直接报错
- 全新链接必须经过 Turnstile 验证，无法做到 1 秒出钥；只有结果缓存能稳定秒出
- 本轮验证环境为 Linux x86_64；Python 3.10–3.14 的核心加载与 `--doctor` 已覆盖，3.12 完整安装与 3.13 依赖自动安装已实测
- macOS、Windows、Termux 已生成对应运行时，安装与运行路径按同一接口实现，但未在对应实机测试
- 仅支持 64 位平台：Windows ARM64、32 位 x86、Linux armv7 与 riscv64 不在支持范围
- 目标 ticket 过期后需要重新走完整解析

## 免责声明

本项目仅用于个人学习与自动化研究，请遵守 LootLabs、Platoboost 及目标服务的使用条款。因使用本工具产生的账号限制或其他后果由使用者自行承担。

## License

[MIT](LICENSE)