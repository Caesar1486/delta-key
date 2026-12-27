# Delta Key

[![License](https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776ab.svg?style=flat-square)](https://www.python.org/)
[![Version](https://img.shields.io/badge/version-4.0.0-brightgreen.svg?style=flat-square)]

LootLabs → Platoboost（Delta）密钥工具。输入专属分享链接与 LootLabs Cookie，自动完成 Cloudflare Turnstile 验证、WebSocket 目标地址解析与 Platoboost 状态查询，输出 `FREE_` 开头的 32 位十六进制卡密。

v4.0.0 采用加密发行：核心模块去除注释与 docstring 后封装进 `delta_core.dat`，启动器 `delta_key.py` 负责环境检查、依赖与 Camoufox 浏览器安装、内存解密和面板启动。

## 特性

- **开箱即用**：安装脚本自动准备 Python 3.10+、Python 依赖与 Camoufox 浏览器；日常运行时发现缺失的依赖或浏览器也会自动补装
- **加密发行**：仓库不保存核心模块明文；核心代码仅在内存中解密加载，不向磁盘写出明文
- **秒解路径**：结果缓存直接出钥，核心耗时 0.0s，界面约 0.36s 刷新出钥；ticket 缓存约 1s；全新链接 20–45s
- **终端面板**：数字选项 + 回车确认，↑↓ 滚动，单行点状旋转进度条与 `█/░` 阶段进度，适配 720×1612 竖屏
- **密钥中心**：总览、记录、缓存、引擎、保险库五个分页，可查看、复制、切换链接
- **多平台**：Linux、macOS、Windows 10/11 x64、Android Termux；提供 `install.sh`、`install.ps1` 与 `start.bat`
- **低版本 Python 切换**：启动器按 Python 3.8 语法编写；核心引擎要求 3.10+，检测到低版本时会自动寻找并切换到本机已安装的 3.10+ 解释器

## 安装

### Linux / macOS / Android Termux

```bash
curl -fsSL https://raw.githubusercontent.com/Caesar1486/delta-key/main/install.sh | sh
```

安装脚本会依次完成：识别平台 → 检查/安装 Python 3.10+ → 通过 jsDelivr 精确版本镜像下载 `delta_key.py` 与 `delta_core.dat`（失败时回退 GitHub）→ 执行 `python delta_key.py --setup` 安装依赖和 Camoufox 浏览器 → 打开面板。默认安装到 `~/delta-key`，重复运行即可更新，`.vault/`、`config.json`、`.deps/` 会保留。

Termux 下若没有 `curl`，先执行 `pkg install curl`。脚本用 `pkg install python` 安装 Python，当前 Termux 仓库版本为 3.11+。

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

脚本优先使用 `py` 启动器寻找 Python 3.10+；找不到时用 `winget` 或 `choco` 安装 Python 3.12，随后下载程序、执行 `--setup` 并进入面板。默认安装到 `%USERPROFILE%\delta-key`。安装完成后可双击目录中的 `start.bat` 打开面板，或手动运行：

```powershell
cd $HOME\delta-key
py -3 delta_key.py
```

可用环境变量：`DELTA_KEY_DIR`（安装目录）、`DELTA_KEY_NO_RUN=1`（安装后不进入面板）。

### 手动安装

1. 从 [Releases](https://github.com/Caesar1486/delta-key/releases) 下载同一版本的 `delta_key.py` 与 `delta_core.dat`，放在同一目录
2. 运行 `python delta_key.py --setup` 安装依赖并下载浏览器
3. 运行 `python delta_key.py` 打开面板

启动器本身只依赖标准库，兼容 Python 3.8+ 语法；Python 低于 3.10 时会自动切换到本机已安装的 3.10+ 解释器，找不到则提示使用安装脚本。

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

`--setup` 会检查 Python、依赖、浏览器与加密核心包，缺什么装什么；`--doctor` 输出依赖版本、浏览器路径、配置、保险库与缓存状态。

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

| 平台 | 架构 | 安装方式 | 状态 |
| --- | --- | --- | --- |
| Linux | x86_64 / arm64 | `install.sh` | x86_64 + Python 3.12 已实测 |
| Android Termux | aarch64 | `install.sh` | 使用 `lin.arm64` 浏览器包，未在 Termux 实机测试 |
| macOS | Intel / Apple Silicon | `install.sh` | 未在 macOS 实机测试 |
| Windows 10/11 | x64 | `install.ps1`、`start.bat` | 未在 Windows 实机测试；无官方 Windows ARM64 浏览器包 |

Python 与依赖：

- 启动器：Python 3.8+ 语法兼容，仅用标准库；`--version`、`--help` 不触发环境安装
- 核心引擎：Python 3.10+，这是 Camoufox 0.5.9 与 Playwright 1.62 的最低要求
- 自动切换顺序：`python3.13` → `3.12` → `3.11` → `3.10` → `3.14` → `python3` → `python`；Windows 下用 `py -3.13`、`-3.12` 等依次探测
- 第三方依赖：`requests>=2.31.0`、`websocket-client>=1.6.0`、`cryptography>=42.0.0`、`camoufox==0.5.9`
- 依赖安装到程序目录的 `.deps/pyXY/`，不修改系统 Python 环境；每个 Python 次版本使用独立目录
- 浏览器：优先执行 `python -m camoufox fetch`；遇到 GitHub API 403 或 fetch 失败时，直接从 Camoufox 官方 GitHub Release 下载对应平台压缩包（约 1.2 GB），校验路径后解压到 Camoufox 缓存目录

## 加密模型

### 核心包

`delta_core.dat` 由仓库外的构建脚本生成：

- 构建时对 `delta_vault`、`delta_key`、`delta_ui` 做 AST 去 docstring、去注释处理，并逐个校验不存在 `COMMENT` token
- 三个模块合并为 JSON，经 zlib 压缩后连续套两层 AES-256-GCM；两层使用独立 HKDF-SHA256 派生密钥与随机 nonce
- 文件格式：4 字节魔数 `DK50` + 16 字节盐 + 32 字节分片 + 12 字节 nonce1 + 12 字节 nonce2 + 外层密文；两层 AAD 分别绑定盐、分片与内层 nonce
- 32 字节种子拆成四段 XOR 分片：三段保存在启动器，一段保存在核心包头部；单独拿到启动器或核心包都无法还原种子
- 启动时校验版本、文件头、两层认证标签与模块完整性；文件被修改、损坏或启动器与核心包版本不一致时直接退出
- 解密后的模块只存在于 Python 进程内存，并用 `compile(..., filename)` 注册到 `sys.modules`，不写临时 `.py` 文件；种子缓冲区在派生密钥后清零

发布包属于离线源码加密打包：针对静态提取、随手篡改和明文进仓库做了多层防护，但纯 Python 程序在运行时仍会在内存中还原代码，不能等同于原生二进制加壳或商业 DRM。若需要更高的抗逆向强度，应使用 PyArmor 等商业工具或把核心改写成原生程序。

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
├── delta_key.py         公开启动器：环境检查、依赖安装、内存解密、帮助与版本
├── delta_core.dat       两层 AES-256-GCM 加密核心包（delta_vault / delta_key / delta_ui）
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

## 常见问题

**提示核心包校验失败**：`delta_key.py` 与 `delta_core.dat` 版本不一致或文件被修改，重新下载同一发布版本的两个文件。

**官方 fetch 下载浏览器失败**：启动器会自动改为直连 GitHub Release 下载；若两者都失败，检查网络能否访问 `github.com` 与 `release-assets.githubusercontent.com`，然后重跑 `python delta_key.py --setup`。

**依赖装到一半失败**：删除程序目录下的 `.deps/pyXY/` 后重跑 `--setup`；国内网络可设置 `PIP_INDEX_URL` 指向可用镜像。

**Python 版本过低**：启动器会尝试自动切换到本机已安装的 Python 3.10+；如果机器上只有 3.8/3.9，重新运行 `install.sh` 或 `install.ps1` 自动安装 3.10+，或手动安装后重试。

**保险库打不开**：主密钥被删除、替换，或 `DELTA_KEY_MASTER_KEY` 与创建保险库时不一致。保险库无法恢复，只能删除 `.vault/` 重新录入。

**面板退出后终端按键异常**：脚本会恢复终端 raw 模式；若进程被强制终止，执行 `reset` 恢复。

## 已知边界

- 只支持 LootLabs → Platoboost 流程中“完成 Cloudflare 验证后直接返回密钥”的任务；Google / Discord 解锁、hCaptcha、Linkvertise、Work.ink 会直接报错
- 全新链接必须经过 Turnstile 验证，无法做到 1 秒出钥；只有结果缓存能稳定秒出
- 本轮验证环境为 Linux x86_64 + Python 3.12；macOS、Windows、Termux 的安装与运行路径按同一接口实现，但未在对应实机测试
- Windows ARM64、32 位 Linux 暂无对应的 Camoufox 官方浏览器包
- 目标 ticket 过期后需要重新走完整解析

## 免责声明

本项目仅用于个人学习与自动化研究，请遵守 LootLabs、Platoboost 及目标服务的使用条款。因使用本工具产生的账号限制或其他后果由使用者自行承担。

## License

[MIT](LICENSE)