# 安全说明

## 核心模块保护

- 仓库发布内容：启动器 `delta_key.py`、安装脚本、`core/<平台键>/py<版本>.zip` 运行时包与文档。核心模块 `delta_vault`、`delta_key`、`delta_ui` 以受保护字节码与原生运行时形式发布。
- 构建流程：三个模块去除注释与 docstring，`DeltaPanel` 拆分为 6 个 mixin，再按顶层语句边界拆成 23 个模块块（`delta_vault` 2 个、`delta_key` 12 个、`delta_ui` 9 个）；每个模块块由 PyArmor 9.3.2（trial 版）混淆为受保护字节码，并绑定到 `pyarmor_runtime_000000` 原生扩展。
- 发布矩阵：6 个平台（`linux_x64`、`linux_arm64`、`windows_x64`、`macos_x64`、`macos_arm64`、`android_arm64`）× 5 个 Python 次版本（3.10–3.14），共 30 个压缩包。安装脚本只下载当前平台与当前 Python 次版本对应的一份。
- 包结构：每个压缩包包含 `manifest.json`、23 个受保护模块块与 `pyarmor_runtime_000000/`。启动器校验清单中的版本、平台、Python 次版本、模块文件与运行时扩展，缺失或被改动时以非零状态退出。
- 加载流程：启动器按 `delta_vault` → `delta_key` → `delta_ui` 顺序加载，同一模块的多个块合并到独立命名空间后调用核心 `main`。运行时扩展直接加载受保护字节码，不向磁盘写入模块源码。
- 保护范围：PyArmor 字节码与原生运行时提高静态阅读、字符串提取和修改的成本，启动器负责完整性校验；离线运行时仍需在内存中加载并执行字节码，动态分析与内存提取不在防护范围内。PyArmor 9.3.2 trial 版适用于非商业分发，商业发行需要商业授权（RFT/BCC/Themida 等）或改用原生实现。

## 本地保险库

- 敏感数据（LootLabs 链接、Cookie、链接缓存、ticket 缓存、密钥结果、历史记录）保存在 `.vault/secrets.dat`。
- 加密方式为 AES-256-GCM（AEAD）：每个文件使用独立随机 12 字节 nonce，AAD 固定为 `delta-key:vault:v1`。
- 主密钥为 32 字节随机数，经 HKDF-SHA256 派生实际加密密钥。默认保存在 `.vault/master.key`（权限 600），也可通过环境变量 `DELTA_KEY_MASTER_KEY` 提供 Base64 编码的 32 字节密钥。
- `config.json` 只保存偏好设置，不保存链接与 Cookie。
- 写入使用临时文件 + `os.replace` 原子替换，文件权限为 600。
- 旧版明文配置与 `.cache/links.json` 首次运行时迁移进保险库，迁移完成后删除明文文件。
- 主密钥丢失或被替换后，已有保险库无法解密，只能删除 `.vault/` 后重新录入。`.vault/`、`config.json`、`debug/`、`.deps/` 已写入 `.gitignore`，属于本地运行数据。

## Cookie 与网络请求

- LootLabs Cookie 作为请求头用于访问 `links.lootlabs.gg`，用于标识 LootLabs 会话；保存时进入本地加密保险库。
- 解析过程会访问 LootLabs 分享页、Cloudflare Turnstile 验证页与 Platoboost 目标页面，属于正常业务请求。
- 主菜单本地信息中的位置、时间与天气由公开接口提供：位置按公网出口 IP 依次查询 `ipwho.is`、`ipinfo.io`、`api.ip.sb`、`get.geojs.io`、`ipapi.co`，再用 IP 坐标请求 BigDataCloud 反向地理编码补充区县参考；校时依次使用 Cloudflare Trace、Cloudflare / 阿里云 / 腾讯云 / NTP Pool / Google / Apple NTP、`timeapi.io` 与 Google 204 的 HTTP `Date` 头；天气按经纬度依次查询 Open-Meteo、MET Norway、`wttr.in` 与 7Timer!。该功能不采集硬件序列号、MAC、IMEI 等设备标识，也不读取系统账号、通讯录或本地文件；公网 IP 仅保存在内存快照中用于定位与时区判断，不写入仓库或日志。
- Cookie 具有登录态效力，请勿分享或写入日志。Cookie 失效后可在面板中更新。

## 安装与下载来源

- Python 依赖通过 pip 安装到程序目录的 `.deps/pyXY/`，不修改系统 Python 环境；安装源依次尝试 `PIP_INDEX_URL`、默认 PyPI、清华镜像与阿里云镜像。
- Camoufox 浏览器优先通过 `python -m camoufox fetch` 获取；失败时从 `daijro/camoufox` 的 GitHub Release 下载与 `camoufox==0.5.9` 锁定版本一致的平台压缩包。
- Android Termux 版本通过 `pkg` 安装 Termux 官方仓库中的 `chromium`、`nodejs`、`python-greenlet` 与 `python-cryptography`，并通过 pip 安装与当前 Python 版本匹配的 Playwright arm64 wheel；Playwright 驱动在本地写入平台识别补丁后启动系统 Chromium，不下载 Camoufox。
- 浏览器压缩包解压前检查成员路径，拒绝绝对路径与 `..` 路径；解压后写入 `version.json`、`config.json` 与 `.0.5_FLAG`，并用 `camoufox_path(download_if_missing=False)` 复核目录。
- `install.sh` / `install.ps1` 通过 jsDelivr 精确版本镜像下载启动器与当前平台的核心压缩包，失败时回退 GitHub Release 与 raw 地址。核心压缩包解压前用 `zipfile` 校验完整性并拒绝绝对路径与 `..` 成员。
- Release 附件提供 `SHA256SUMS`，覆盖 `delta_key.py`、安装脚本、`start.bat` 与 30 个核心压缩包。

## 报告问题

发现安全问题请通过 GitHub Issues 或私下联系仓库作者。提交前请移除 Cookie、链接、主密钥、保险库内容与其他个人凭据。