# 安全说明

## 发布包保护

- 仓库只包含公开启动器 `delta_key.py`、`core/<平台>/py<版本>.zip` 与安装脚本；核心模块 `delta_vault`、`delta_key`、`delta_ui` 的明文源码不在公开仓库中。
- 构建脚本 `build_native.py` 位于仓库外。构建时先对三个模块做 AST 去 docstring、去注释，`DeltaPanel` 拆成 5 个 mixin，再按顶层语句边界拆成 15 个模块块。
- 每个模块块由 PyArmor 9.3.2（trial 版）混淆为受保护字节码，并绑定到 `pyarmor_runtime_000000` 原生扩展；同一平台、同一 Python 次版本共用一套运行时。
- 发布矩阵为 6 个平台（`linux_x64`、`linux_arm64`、`windows_x64`、`macos_x64`、`macos_arm64`、`android_arm64`）× 5 个 Python 版本（3.10–3.14），共 30 个压缩包。安装脚本只下载当前平台与当前 Python 次版本对应的一份。
- 每个压缩包内包含 `manifest.json`、15 个混淆块与 `pyarmor_runtime_000000/`。启动器校验清单中的版本、平台、Python 次版本、模块文件与运行时扩展，缺失或被改动时退出。
- 启动器按 `delta_vault` → `delta_key` → `delta_ui` 顺序加载模块块，同一模块的多个块合并到独立命名空间后调用核心 `main`；不向磁盘写出明文源码，也不包含旧版 `delta_core.dat` 与 `DK50` 分片。
- 原生运行时按平台与 Python 次版本绑定，不能跨次版本或跨平台混用；`core/` 下只应保留当前平台与当前 Python 版本的目录。

保护边界：PyArmor 把核心字节码交给原生扩展加载，能挡住直接读取源码、字符串提取和随手修改；但离线程序运行时仍需在内存中还原可执行字节码，无法做到数学意义上的绝对不可逆。PyArmor trial 版仅适用于非商业分发；商业发行或更高强度需要商业授权（RFT/BCC/Themida 等），或改成原生二进制、在线服务。针对运行环境的动态逆向不在防护范围内。

## 本地保险库

- 敏感数据（LootLabs 链接、Cookie、ticket 缓存、密钥结果、解题记录）统一存放在 `.vault/secrets.dat`。
- 加密方式为 AES-256-GCM（AEAD），每个文件使用独立随机 nonce，AAD 固定为 `delta-key:vault:v1`。
- 主密钥为 32 字节随机数，经 HKDF-SHA256 派生实际加密密钥；默认保存在 `.vault/master.key`（权限 600），也可用环境变量 `DELTA_KEY_MASTER_KEY` 提供 Base64 编码的 32 字节密钥。
- `config.json` 只保存偏好（缓存、超时、预热、自动复制、历史条数），不包含链接或 Cookie。
- 写入采用临时文件 + `os.replace` 原子替换，文件权限收紧为 600。
- 旧版明文配置与 `.cache/links.json` 首次运行迁移进保险库后删除。

## 主密钥与备份

- 丢失或替换 `.vault/master.key` 后，已有保险库无法解密，只能删除 `.vault/` 后重新录入链接和 Cookie。
- 不要把 `.vault/`、`config.json`、`debug/`、`.deps/` 提交到仓库或上传到公开位置。
- 保险库只保护本地静态数据；运行时链接与 Cookie 会照常发送给 LootLabs / Platoboost，浏览器验证过程会访问 Cloudflare 页面。

## 自动安装与下载来源

- Python 依赖通过 pip 安装到程序目录的 `.deps/pyXY/`，不写入系统 Python；安装源依次为 `PIP_INDEX_URL`、默认 PyPI、清华镜像、阿里云镜像。
- Camoufox 浏览器优先通过 `python -m camoufox fetch` 获取；失败时从 `daijro/camoufox` 的 GitHub Release 下载与 `camoufox==0.5.9` 锁定版本一致的平台压缩包。
- 浏览器压缩包解压前检查成员路径，拒绝绝对路径与 `..` 路径；解压后写入 `version.json`、`config.json` 与 `.0.5_FLAG`，并用 `camoufox_path(download_if_missing=False)` 复核目录有效。
- `install.sh` / `install.ps1` 通过 jsDelivr 精确版本镜像下载启动器与当前平台的核心压缩包，失败时回退 GitHub Release 与 raw 地址；核心压缩包解压前用 `zipfile` 校验完整性并拒绝绝对路径与 `..` 成员。
- 发布附件包含 `SHA256SUMS`，可校验 `delta_key.py`、安装脚本、`start.bat` 与 30 个核心压缩包。

## 报告问题

发现安全问题请通过 GitHub Issues 或私下联系仓库作者，不要在公开 Issue 中附带 Cookie、链接、主密钥或解密后的凭据。