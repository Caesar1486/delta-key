import importlib
import importlib.util
import json
import os
import platform
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile
import zlib
from pathlib import Path

VERSION = "4.0.0"
BASE_DIR = Path(__file__).resolve().parent
BUNDLE_PATH = BASE_DIR / "delta_core.dat"
DEPS_DIR = BASE_DIR / ".deps" / ("py%d%d" % (sys.version_info[0], sys.version_info[1]))
MIN_ENGINE = (3, 10)
BUNDLE_MAGIC = b"DK50"
REQUIREMENTS = [
    "requests>=2.31.0",
    "websocket-client>=1.6.0",
    "cryptography>=42.0.0",
    "camoufox==0.5.9",
]
PIP_INDEXES = [
    os.environ.get("PIP_INDEX_URL") or "",
    "",
    "https://pypi.tuna.tsinghua.edu.cn/simple",
    "https://mirrors.aliyun.com/pypi/simple/",
]
_M0 = bytes((
    87, 25, 179, 120, 53, 36, 124, 143, 106, 155, 17, 191, 89, 176, 177, 86,
    120, 70, 28, 3, 191, 106, 232, 162, 48, 66, 214, 99, 149, 4, 242, 231,
))
_M1 = bytes((
    20, 152, 49, 150, 10, 113, 146, 23, 203, 72, 237, 28, 226, 23, 162, 222,
    13, 238, 108, 136, 137, 79, 167, 21, 95, 195, 165, 183, 13, 45, 101, 26,
))
_M2 = bytes((
    28, 17, 13, 111, 138, 120, 18, 93, 166, 50, 85, 168, 144, 48, 67, 83,
    9, 34, 23, 91, 42, 252, 101, 236, 112, 148, 10, 150, 153, 118, 226, 213,
))
_SPIN = "|/-\\"


def _enable_windows_ansi():
    if os.name != "nt":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


_enable_windows_ansi()


def _tty(stream):
    try:
        return stream.isatty()
    except Exception:
        return False


_COLOR = _tty(sys.stderr) and os.environ.get("NO_COLOR") is None and os.environ.get("TERM") != "dumb"
_GOLD = (250, 204, 92)
_MINT = (94, 234, 212)
_GREEN = (74, 222, 128)
_RED = (248, 113, 113)
_DIM = (100, 116, 139)


def _c(text, rgb, bold=False):
    if not _COLOR:
        return str(text)
    weight = "1;" if bold else ""
    return "\033[%s38;2;%d;%d;%dm%s\033[0m" % (weight, rgb[0], rgb[1], rgb[2], text)


def _dim(text):
    if not _COLOR:
        return str(text)
    return "\033[2m%s\033[0m" % text


def _emit(text):
    sys.stderr.write(text + "\n")
    sys.stderr.flush()


def _step(text):
    _emit("")
    _emit("  " + _c("▸ " + text, _GOLD, True))


def _ok(text):
    _emit("  " + _c("✓", _GREEN, True) + " " + text)


def _warn(text):
    _emit("  " + _c("!", _GOLD, True) + " " + text)


def _fail(text):
    sys.stderr.write("\033[?25h\r\033[K")
    _emit("  " + _c("✗", _RED, True) + " " + text)


def _cols():
    try:
        return max(36, shutil.get_terminal_size((80, 24)).columns)
    except Exception:
        return 80


def _cut(text, width):
    if len(text) <= width:
        return text
    return text[: max(1, width - 1)] + "…"


def _size(num):
    num = float(max(0, num))
    if num >= 1024 * 1024 * 1024:
        return "%.2f GB" % (num / 1024 / 1024 / 1024)
    if num >= 1024 * 1024:
        return "%.1f MB" % (num / 1024 / 1024)
    if num >= 1024:
        return "%.0f KB" % (num / 1024)
    return "%.0f B" % num


def _pair(got, total):
    if total >= 1024 * 1024 * 1024:
        return "%.2f/%.2f GB" % (got / 1073741824.0, total / 1073741824.0)
    if total >= 1024 * 1024:
        return "%.1f/%.1f MB" % (got / 1048576.0, total / 1048576.0)
    return "%s/%s" % (_size(got), _size(total))


def _spinner_run(cmd, label, env=None, quiet=False):
    use_tty = _tty(sys.stderr)
    if not quiet and not use_tty:
        _emit("  · " + label + "…")
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            env=env,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
    except Exception as exc:
        return 127, str(exc)
    tail = queue.Queue()
    lines = []

    def _reader():
        try:
            for line in proc.stdout:
                line = line.rstrip()
                if line:
                    lines.append(line)
                    if len(lines) > 120:
                        del lines[:40]
                    tail.put(line)
        except Exception:
            pass
        finally:
            try:
                proc.stdout.close()
            except Exception:
                pass

    reader = threading.Thread(target=_reader, daemon=True)
    reader.start()
    frame = 0
    start = time.time()
    last = ""
    while proc.poll() is None:
        try:
            while True:
                last = tail.get_nowait()
        except queue.Empty:
            pass
        if use_tty:
            dots = "." * (frame % 4)
            spin = _SPIN[frame % 4]
            line = "  %s %s %s (%ds)" % (dots, spin, label, int(time.time() - start))
            if last:
                room = _cols() - len(line) - 6
                if room >= 10:
                    line += " · " + _cut(last, room)
            sys.stderr.write("\r\033[K" + _cut(line, _cols() - 1))
            sys.stderr.flush()
        frame += 1
        time.sleep(0.12)
    reader.join(timeout=1.0)
    if use_tty:
        sys.stderr.write("\r\033[K")
        sys.stderr.flush()
    return proc.returncode, "\n".join(lines[-20:])


def _find_newer_python():
    test = "import sys; raise SystemExit(0 if sys.version_info[:2] >= (3, 10) else 1)"
    if os.name == "nt":
        py = shutil.which("py")
        if py:
            for flag in ("-3.13", "-3.12", "-3.11", "-3.10", "-3.14", "-3"):
                try:
                    code = subprocess.call([py, flag, "-c", test], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except Exception:
                    code = 1
                if code == 0:
                    return [py, flag]
    names = ["python3.13", "python3.12", "python3.11", "python3.10", "python3.14", "python3", "python"]
    for name in names:
        exe = shutil.which(name)
        if not exe:
            continue
        try:
            if Path(exe).resolve() == Path(sys.executable).resolve():
                continue
        except Exception:
            pass
        try:
            code = subprocess.call([exe, "-c", test], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            code = 1
        if code == 0:
            return [exe]
    return []


def _reexec(extra_env=None, prefix=None):
    args = list(prefix or [sys.executable])
    args.append(str(Path(__file__).resolve()))
    args.extend(sys.argv[1:])
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    sys.stdout.flush()
    sys.stderr.flush()
    if os.name == "nt":
        raise SystemExit(subprocess.call(args, env=env))
    os.execve(args[0], args, env)


HELP_TEXT = """用法：python delta_key.py [url] [选项]

不带参数且处于交互终端时启动面板。

位置参数：
  url                  LootLabs 链接；省略时使用已保存链接

选项：
  -c, --cookie COOKIE  LootLabs Cookie；省略时读取环境变量或保险库
  --setup              检查环境，自动安装依赖与 Camoufox 浏览器
  --doctor             检查 Python、依赖、浏览器、配置与保险库
  --no-cache           忽略结果缓存与 ticket 缓存
  --no-input           跳过交互询问，直接使用参数和已保存配置
  --json               以 JSON 输出结果，日志写入 stderr
  --timeout SECONDS    等待 WebSocket 的秒数，默认读取配置（90）
  --debug              失败时保存截图与 HTML 到 debug/
  --tui                强制启动终端面板
  --cli                强制使用命令行模式
  -h, --help           显示本说明
  -V, --version        显示版本
"""

if len(sys.argv) >= 2 and sys.argv[1] in ("--version", "-V"):
    print("delta-key %s" % VERSION)
    raise SystemExit(0)

if len(sys.argv) >= 2 and sys.argv[1] in ("--help", "-h"):
    print(HELP_TEXT)
    raise SystemExit(0)

if sys.version_info < MIN_ENGINE:
    newer = _find_newer_python()
    if newer:
        _reexec(prefix=newer)
    _fail("核心引擎需要 Python 3.10+（Camoufox 的最低要求），当前为 %s" % platform.python_version())
    _emit("    " + _dim("请运行 install.sh / install.ps1 自动安装，或手动安装 Python 3.10+ 后重试"))
    raise SystemExit(2)

if DEPS_DIR.is_dir():
    _deps_str = str(DEPS_DIR)
    if _deps_str not in sys.path:
        sys.path.insert(0, _deps_str)


def _deps_ok():
    for name in ("requests", "websocket", "cryptography", "camoufox"):
        try:
            if importlib.util.find_spec(name) is None:
                return False
        except Exception:
            return False
    probe = (
        "import requests, websocket\n"
        "from cryptography.hazmat.primitives.ciphers.aead import AESGCM\n"
        "from camoufox.sync_api import Camoufox\n"
    )
    env = os.environ.copy()
    if DEPS_DIR.is_dir():
        old = env.get("PYTHONPATH") or ""
        env["PYTHONPATH"] = str(DEPS_DIR) + ((os.pathsep + old) if old else "")
    try:
        code = subprocess.call(
            [sys.executable, "-c", probe],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        )
    except Exception:
        code = 1
    return code == 0


def _ensure_pip():
    cmd = [sys.executable, "-m", "pip", "--version"]
    try:
        if subprocess.call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
            return True
    except Exception:
        pass
    _warn("未找到 pip，正在自动初始化")
    _spinner_run([sys.executable, "-m", "ensurepip", "--upgrade"], "初始化 pip")
    try:
        if subprocess.call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
            return True
    except Exception:
        pass
    tmpdir = tempfile.mkdtemp(prefix="delta-key-pip-")
    try:
        dst = os.path.join(tmpdir, "get-pip.py")
        req = urllib.request.Request("https://bootstrap.pypa.io/get-pip.py", headers={"User-Agent": "delta-key/%s" % VERSION})
        with urllib.request.urlopen(req, timeout=30) as resp, open(dst, "wb") as fh:
            shutil.copyfileobj(resp, fh)
        for args in ([sys.executable, dst, "--user"], [sys.executable, dst, "--user", "--break-system-packages"]):
            _spinner_run(args, "初始化 pip")
            try:
                if subprocess.call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
                    return True
            except Exception:
                pass
    except Exception as exc:
        _emit("  ! get-pip 下载失败：%s" % exc)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    return False


def _install_deps():
    _step("准备运行环境")
    _emit("  Python %s · %s %s" % (platform.python_version(), platform.system(), platform.machine()))
    if not _ensure_pip():
        _fail("pip 不可用，无法自动安装依赖")
        _emit("    " + _dim("Debian/Ubuntu 可先执行：sudo apt install python3-pip python3-venv"))
        raise SystemExit(2)
    indexes = []
    for item in PIP_INDEXES:
        if item not in indexes:
            indexes.append(item)
    ok = False
    last_err = ""
    for index in indexes:
        shutil.rmtree(str(DEPS_DIR), ignore_errors=True)
        DEPS_DIR.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable, "-m", "pip", "install",
            "--disable-pip-version-check", "--no-warn-script-location",
            "--progress-bar", "off", "-q", "--timeout", "30", "--retries", "2",
            "--target", str(DEPS_DIR),
        ]
        if index:
            cmd.extend(["-i", index])
        cmd.extend(REQUIREMENTS)
        name = "安装 Python 依赖"
        code, out = _spinner_run(cmd, name)
        if code == 0:
            env = os.environ.copy()
            old = env.get("PYTHONPATH") or ""
            env["PYTHONPATH"] = str(DEPS_DIR) + ((os.pathsep + old) if old else "")
            probe = (
                "import requests, websocket\n"
                "from cryptography.hazmat.primitives.ciphers.aead import AESGCM\n"
                "from camoufox.sync_api import Camoufox\n"
            )
            vcode = subprocess.call([sys.executable, "-c", probe], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
            if vcode == 0:
                ok = True
                break
            last_err = "依赖安装后导入验证失败"
        else:
            last_err = out[-600:] if out else "pip 返回 %d" % code
    if not ok:
        _fail("依赖安装失败")
        if last_err:
            for line in str(last_err).splitlines()[-6:]:
                _emit("    " + _dim(_cut(line, _cols() - 6)))
        _emit("    " + _dim("可检查网络或代理后重试，也可先设置 PIP_INDEX_URL 指向可用镜像"))
        raise SystemExit(2)
    _ok("依赖已安装到 .deps/py%d%d" % (sys.version_info[0], sys.version_info[1]))
    _reexec(extra_env={"DELTA_DEPS_READY": "1"})


def _browser_ready():
    try:
        from camoufox.pkgman import camoufox_path

        path = Path(camoufox_path(download_if_missing=False))
        return path.exists() and path.is_dir()
    except Exception:
        return False


def _progress_line(label, done, total, started, frame, final=False):
    elapsed = max(0.001, time.time() - started)
    speed = done / elapsed
    pct = int(done * 100 / total) if total > 0 else 0
    if total > 0:
        pct = max(0, min(100, pct))
        n = pct * 5 // 100
        dots = "." * n
        spin = _SPIN[frame % len(_SPIN)]
        head = (dots + " " if dots else "") + spin
        eta = ""
        if speed > 0 and pct < 100:
            left = int(max(0, total - done) / speed)
            eta = " · 剩%dm%02ds" % (left // 60, left % 60) if left >= 60 else " · 剩%ds" % left
        body = "(%d%% · %s · %s/s%s)" % (pct, _pair(done, total), _size(speed), eta)
    else:
        n = int((time.time() - started) * 2) % 5
        head = "." * n + (" " if n else "") + _SPIN[frame % len(_SPIN)]
        body = "(已下载 %s · %s/s)" % (_size(done), _size(speed))
    line = "  %s %s %s" % (head, label, body)
    return _cut(line, _cols() - 1)


def _download(url, dest, label):
    req = urllib.request.Request(url, headers={"User-Agent": "delta-key/%s" % VERSION})
    started = time.time()
    frame = 0
    done = 0
    total = 0
    part = str(dest) + ".part"
    with urllib.request.urlopen(req, timeout=120) as resp, open(part, "wb") as fh:
        try:
            total = int(resp.headers.get("Content-Length") or 0)
        except Exception:
            total = 0
        while True:
            chunk = resp.read(256 * 1024)
            if not chunk:
                break
            fh.write(chunk)
            done += len(chunk)
            frame += 1
            if _tty(sys.stderr):
                sys.stderr.write("\r\033[K" + _progress_line(label, done, total, started, frame))
                sys.stderr.flush()
            elif not total or done * 10 // total > (done - len(chunk)) * 10 // total:
                _emit("  · %s %d%%" % (label, int(done * 100 / total) if total else 0))
    os.replace(part, str(dest))
    if _tty(sys.stderr):
        sys.stderr.write("\r\033[K  " + _c("✓", _GREEN, True) + " " + label + " " + _dim("已下载完 · " + _size(done)) + "\n")
        sys.stderr.flush()
    else:
        _emit("  ✓ %s 已下载完 · %s" % (label, _size(done)))


def _safe_extract(zip_path, target):
    with zipfile.ZipFile(str(zip_path)) as zf:
        for member in zf.infolist():
            name = member.filename
            if name.startswith("/") or name.startswith("\\") or ".." in Path(name).parts:
                raise RuntimeError("压缩包路径异常：%s" % name)
        zf.extractall(str(target))


def _browser_arch():
    machine = platform.machine().lower()
    if machine in ("x86_64", "amd64", "x64"):
        return "x86_64"
    if machine in ("arm64", "aarch64"):
        return "arm64"
    if machine in ("i386", "i686", "x86"):
        return "i686"
    return machine


def _browser_os():
    if sys.platform.startswith("win"):
        return "win"
    if sys.platform == "darwin":
        return "mac"
    return "lin"


def _install_browser_direct(reason=""):
    from camoufox import pkgman as pm
    from camoufox import multiversion as mv
    from camoufox.browser_pin import load_pin

    pin = load_pin()
    if pin is None:
        raise RuntimeError("当前 Camoufox 没有浏览器版本信息")
    os_name = _browser_os()
    arch = _browser_arch()
    filename = "camoufox-%s-%s-%s.%s.zip" % (pin.version, pin.build, os_name, arch)
    repo_name = mv.get_repo_name(pin.repo)
    folder = mv.version_folder_name(pin.version, pin.build)
    install_dir = Path(mv.BROWSERS_DIR) / repo_name / folder
    urls = []
    for repo in (pin.repo, "camoufox/camoufox"):
        url = "https://github.com/%s/releases/download/%s/%s" % (repo, pin.tag, filename)
        if url not in urls:
            urls.append(url)
    if reason:
        _warn(reason)
    _emit("  " + _dim("改为直连 GitHub Release 下载浏览器包"))
    last_err = ""
    for url in urls:
        tmpdir = tempfile.mkdtemp(prefix="delta-key-browser-")
        try:
            zip_path = Path(tmpdir) / filename
            _download(url, zip_path, "浏览器包")
            if install_dir.exists():
                shutil.rmtree(str(install_dir), ignore_errors=True)
            install_dir.mkdir(parents=True, exist_ok=True)
            if _tty(sys.stderr):
                sys.stderr.write("  " + _c("· 解压浏览器包…", _GOLD))
                sys.stderr.flush()
            _safe_extract(zip_path, install_dir)
            meta = {
                "version": pin.version,
                "build": pin.build,
                "prerelease": pin.build.startswith("beta") or pin.build.startswith("alpha"),
                "interface": 1,
            }
            with open(str(install_dir / "version.json"), "w", encoding="utf-8") as fh:
                json.dump(meta, fh)
            if os.name != "nt":
                for root, dirs, files in os.walk(str(install_dir)):
                    try:
                        os.chmod(root, 0o755)
                    except Exception:
                        pass
                    for fn in files:
                        try:
                            os.chmod(os.path.join(root, fn), 0o755)
                        except Exception:
                            pass
            try:
                cfg = mv.load_config()
                cfg["active_version"] = "browsers/%s/%s" % (repo_name, folder)
                mv.save_config(cfg)
            except Exception:
                cfg_file = Path(pm.INSTALL_DIR) / "config.json"
                cfg_file.parent.mkdir(parents=True, exist_ok=True)
                with open(str(cfg_file), "w", encoding="utf-8") as fh:
                    json.dump({"active_version": "browsers/%s/%s" % (repo_name, folder)}, fh)
            try:
                with open(str(Path(pm.INSTALL_DIR) / ".0.5_FLAG"), "w", encoding="utf-8") as fh:
                    fh.write("")
            except Exception:
                pass
            if _tty(sys.stderr):
                sys.stderr.write("\n")
            if _browser_ready():
                _ok("浏览器已就绪 · %s" % folder)
                return True
            last_err = "解压后校验失败"
        except Exception as exc:
            last_err = str(exc)
            shutil.rmtree(str(install_dir), ignore_errors=True)
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
    raise RuntimeError(last_err or "浏览器下载失败")


def _install_browser():
    if _browser_ready():
        return True
    _step("准备 Camoufox 浏览器")
    env = os.environ.copy()
    if DEPS_DIR.is_dir():
        old = env.get("PYTHONPATH") or ""
        env["PYTHONPATH"] = str(DEPS_DIR) + ((os.pathsep + old) if old else "")
    if _tty(sys.stderr):
        _emit("  " + _dim("调用官方 fetch 检查浏览器…"))
    try:
        code = subprocess.call([sys.executable, "-m", "camoufox", "fetch"], env=env)
    except Exception:
        code = 1
    if code == 0 and _browser_ready():
        _ok("浏览器已就绪")
        return True
    try:
        return _install_browser_direct("官方 fetch 不可用，已切换备用方案")
    except Exception as exc:
        _fail("Camoufox 浏览器安装失败")
        _emit("    " + _dim(str(exc)[:300]))
        _emit("    " + _dim("可检查网络后重试：python delta_key.py --setup"))
        raise SystemExit(2)


def _prepare_environment():
    if not _deps_ok():
        ready = os.environ.get("DELTA_DEPS_READY") == "1"
        if ready and DEPS_DIR.is_dir():
            temp_env = os.environ.copy()
            old = temp_env.get("PYTHONPATH") or ""
            temp_env["PYTHONPATH"] = str(DEPS_DIR) + ((os.pathsep + old) if old else "")
            _fail("依赖已安装但导入失败")
            _emit("    " + _dim("可删除 .deps 目录后重试：python delta_key.py --setup"))
            raise SystemExit(2)
        _install_deps()
    if not _browser_ready():
        _install_browser()


def _derive_layer_key(seed, salt, info):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=info).derive(seed)


def _load_bundle():
    if not BUNDLE_PATH.is_file():
        _fail("缺少核心包 delta_core.dat，请重新运行安装脚本")
        raise SystemExit(2)
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except Exception as exc:
        _fail("cryptography 加载失败：%s" % exc)
        raise SystemExit(2)
    raw = BUNDLE_PATH.read_bytes()
    if len(raw) < 92 or raw[:4] != BUNDLE_MAGIC:
        _fail("核心包格式无效，请重新下载最新版本")
        raise SystemExit(2)
    salt = raw[4:20]
    share3 = raw[20:52]
    nonce1 = raw[52:64]
    nonce2 = raw[64:76]
    outer = raw[76:]
    seed = bytearray(32)
    for i in range(32):
        seed[i] = _M0[i] ^ _M1[i] ^ share3[i] ^ _M2[i]
    try:
        key1 = _derive_layer_key(bytes(seed), salt, b"delta-key:layer1:v5")
        key2 = _derive_layer_key(bytes(seed), salt, b"delta-key:layer2:v5")
        layer1 = AESGCM(key2).decrypt(nonce2, outer, b"DK50:2:" + salt + share3 + nonce1)
        plain = AESGCM(key1).decrypt(nonce1, layer1, b"DK50:1:" + salt + share3)
        payload = json.loads(zlib.decompress(plain).decode("utf-8"))
    except Exception:
        _fail("核心包校验失败：文件损坏、被修改或版本不匹配")
        raise SystemExit(2)
    finally:
        for i in range(len(seed)):
            seed[i] = 0
        try:
            del key1, key2
        except Exception:
            pass
    if str(payload.get("version")) != VERSION:
        _fail("核心包版本 %s 与启动器 %s 不一致，请重新下载完整发布包" % (payload.get("version"), VERSION))
        raise SystemExit(2)
    modules = payload.get("modules")
    if not isinstance(modules, dict):
        _fail("核心包内容不完整，请重新下载")
        raise SystemExit(2)
    return modules


def _run_core():
    modules = _load_bundle()
    import types

    order = ("delta_vault", "delta_key", "delta_ui")
    for name in order:
        source = modules.get(name)
        if not isinstance(source, str) or not source:
            _fail("核心模块缺失：%s" % name)
            raise SystemExit(2)
        path = str(BASE_DIR / (name + ".py"))
        code = compile(source, path, "exec")
        mod = types.ModuleType(name)
        mod.__file__ = path
        mod.__package__ = ""
        sys.modules[name] = mod
        exec(code, mod.__dict__)
    core = sys.modules["delta_key"]
    try:
        result = core.main(sys.argv[1:])
    except KeyboardInterrupt:
        _emit("")
        return 130
    return int(result or 0)


def main():
    if len(sys.argv) >= 2 and sys.argv[1] in ("--version", "-V"):
        print("delta-key %s" % VERSION)
        return 0
    args = sys.argv[1:]
    _prepare_environment()
    if args == ["--setup"]:
        import requests
        import websocket
        import cryptography
        from camoufox.pkgman import camoufox_path

        browser_path = camoufox_path(download_if_missing=False)
        _step("运行环境")
        _ok("Python %s · %s %s" % (platform.python_version(), platform.system(), platform.machine()))
        _ok("requests %s · websocket-client %s · cryptography %s" % (
            getattr(requests, "__version__", "?"),
            getattr(websocket, "__version__", "?"),
            getattr(cryptography, "__version__", "?"),
        ))
        _ok("Camoufox 浏览器 %s" % Path(browser_path).name)
        _ok("加密核心包 delta_core.dat")
        _emit("")
        _emit("  " + _c("环境就绪", _GREEN, True) + _dim(" · 运行 python delta_key.py 启动面板"))
        return 0
    return _run_core()


if __name__ == "__main__":
    raise SystemExit(main())