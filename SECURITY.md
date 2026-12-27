# 安全说明

## 发布包加密

- 仓库只包含公开启动器 `delta_key.py` 与加密核心包 `delta_core.dat`，核心模块 `delta_vault`、`delta_key`、`delta_ui` 的明文不进入公开仓库。
- 构建时执行 AST 去 docstring、去注释，并校验模块源码中不存在 `COMMENT` token；模块合并后经 zlib 压缩，再连续套两层 AES-256-GCM，两层各自使用 HKDF-SHA256 派生密钥与独立 nonce。
- 核心包格式：4 字节魔数 `DK50` + 16 字节随机盐 + 32 字节分片 + 12 字节 nonce1 + 12 字节 nonce2 + 外层密文（含两层 GCM 标签）；两层 AAD 分别绑定盐、分片和 nonce。
- 32 字节种子由四段随机分片 XOR 组合：三段保存在启动器，一段保存在核心包头部，单独拿到任一文件都无法还原种子；种子在派生两层密钥后清零。
- 启动时校验文件头、两层 GCM 标签、核心包版本与模块完整性；被修改、损坏或与启动器版本不一致都会退出。
- 解密后的代码只在进程内存中编译执行，不写临时 `.py` 文件。

这套机制用于提高静态提取、随手修改发布包和明文进仓库的成本。Python 进程运行时仍需在内存中还原代码，因此它不等同于原生二进制或商业 DRM；针对运行环境的逆向分析不在防护范围内。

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
- `install.sh` / `install.ps1` 通过 jsDelivr 精确版本镜像下载程序文件，失败时回退 GitHub Release 与 raw 地址，不执行来源不明的第三方二进制。

## 报告问题

发现安全问题请通过 GitHub Issues 或私下联系仓库作者，不要在公开 Issue 中附带 Cookie、链接、主密钥或解密后的凭据。