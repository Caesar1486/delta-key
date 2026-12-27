import importlib
import importlib.util
import json
import os
import platform
import queue
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

VERSION = "4.3.1"
BASE_DIR = Path(__file__).resolve().parent
DEPS_DIR = BASE_DIR / ".deps" / ("py%d%d" % (sys.version_info[0], sys.version_info[1]))
MIN_ENGINE = (3, 10)
MAX_ENGINE = (3, 14)
CORE_ROOT = BASE_DIR / "core"
REQUIREMENTS = [
    "requests>=2.31.0",
    "websocket-client>=1.6.0",
    "cryptography>=42.0.0",
    "camoufox==0.5.9",
]
ANDROID_REQUIREMENTS = [
    "requests>=2.31.0",
    "websocket-client>=1.6.0",
    "pyee",
]
PLAYWRIGHT_VERSION = "1.66.1"
ANDROID_STEALTH_FLAG = "Object.defineProperty(process, \"platform\""
PIP_INDEXES = [
    "https://mirrors.aliyun.com/pypi/simple/",
    "https://mirrors.cloud.tencent.com/pypi/simple/",
    "https://pypi.tuna.tsinghua.edu.cn/simple",
    "https://pypi.mirrors.ustc.edu.cn/simple",
    "",
]
_SPIN = "|/-\\"


def _pip_indexes():
    out = []
    env = os.environ.get("PIP_INDEX_URL") or ""
    if env:
        out.append(env)
    for item in PIP_INDEXES:
        if item not in out:
            out.append(item)
    return out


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
    if _tty(sys.stderr):
        sys.stderr.write("\r\033[2K\033[?25h")
        sys.stderr.flush()
    _emit("  " + _c("✗", _RED, True) + " " + _cut(text, max(8, _cols() - 5)))


def _cols():
    for stream in (sys.stderr, sys.stdout):
        try:
            if _tty(stream):
                cols = os.get_terminal_size(stream.fileno()).columns
                if cols > 0:
                    return max(24, cols)
        except Exception:
            pass
    try:
        return max(24, shutil.get_terminal_size((80, 24)).columns)
    except Exception:
        return 80


def _char_width(ch):
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def _display_width(text):
    return sum(_char_width(ch) for ch in str(text))


def _cut(text, width):
    text = str(text).replace("\r", " ").replace("\n", " ").replace("\t", " ")
    if width <= 0:
        return ""
    if _display_width(text) <= width:
        return text
    out = []
    total = 0
    limit = max(1, width - 1)
    for ch in text:
        cw = _char_width(ch)
        if total + cw > limit:
            break
        out.append(ch)
        total += cw
    return "".join(out) + "…"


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


def _fmt_seconds(seconds):
    seconds = int(max(0, seconds))
    if seconds >= 3600:
        return "%dh%02dm" % (seconds // 3600, (seconds % 3600) // 60)
    if seconds >= 60:
        return "%dm%02ds" % (seconds // 60, seconds % 60)
    return "%ds" % seconds


def _bar_text(ratio, width):
    width = max(0, int(width))
    if width <= 0:
        return ""
    ratio = max(0.0, min(1.0, float(ratio)))
    filled = int(round(ratio * width))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def _bar_colored(ratio, width, rgb=_GOLD):
    width = max(0, int(width))
    if width <= 0:
        return ""
    ratio = max(0.0, min(1.0, float(ratio)))
    filled = int(round(ratio * width))
    return "[" + _c("#" * filled, rgb) + "-" * (width - filled) + "]"


def _bar_width(cols):
    if cols >= 52:
        return 10
    if cols >= 44:
        return 8
    if cols >= 34:
        return 6
    return 0


def _fit_label(label, variant, avail, short=""):
    if avail < 1:
        return ""
    if variant:
        full_v = label + " · " + variant
        if _display_width(full_v) <= avail:
            return full_v
    if _display_width(label) <= avail:
        return label
    if short:
        if variant:
            short_v = short + " · " + variant
            if _display_width(short_v) <= avail:
                return short_v
        if _display_width(short) <= avail:
            return short
        return _cut(short, avail)
    return _cut(label, avail)


def _progress_text(label, variant, short, avail, done, total):
    if not total or total <= 0:
        return _fit_label(label, variant, avail, short)
    pct = max(0, min(100, int(done * 100 / total)))
    pct_s = "%d%%" % pct
    pair = _pair(done, total)
    bases = [label]
    if short and short != label:
        bases.append(short)
    candidates = []
    for base in bases:
        if variant:
            vt = base + " · " + variant
            candidates.append(vt + " " + pct_s + "  " + pair)
            candidates.append(vt + " " + pct_s)
        candidates.append(base + " " + pct_s + "  " + pair)
        candidates.append(base + " " + pct_s)
    candidates.append(pct_s + "  " + pair)
    candidates.append(pct_s)
    for cand in candidates:
        if _display_width(cand) <= avail:
            return cand
    return _cut(candidates[-1], avail)


def _spinner_line(label, step, total, elapsed, frame, variant="", short="", bytes_done=0, bytes_total=0):
    cols = max(20, _cols() - 1)
    spin = _SPIN[frame % len(_SPIN)]
    timer = _fmt_seconds(elapsed)
    has_pct = bool(bytes_total and bytes_total > 0)
    ratio = None
    if has_pct:
        ratio = max(0.0, min(1.0, float(bytes_done) / float(bytes_total)))
    elif step and total:
        ratio = float(step) / float(total)
    bw = _bar_width(cols)
    bar = _bar_text(ratio, bw) if (ratio is not None and bw) else ""
    if step and total:
        head = "  " + (bar + " " if bar else "") + ("%d/%d " % (step, total))
        right = spin + " " + timer
        if _COLOR and bar:
            head_c = "  " + _bar_colored(ratio, bw) + " " + _c("%d/%d" % (step, total), _GOLD, True) + " "
        else:
            head_c = head
        right_c = _c(spin, _GOLD) + " " + _dim(timer)
    elif has_pct and bar:
        head = "  " + bar + " " + spin + " "
        right = timer
        head_c = "  " + _bar_colored(ratio, bw) + " " + _c(spin, _GOLD) + " "
        right_c = _dim(timer)
    else:
        head = "  " + spin + " "
        right = timer
        head_c = "  " + _c(spin, _GOLD) + " "
        right_c = _dim(timer)
    avail = cols - _display_width(head) - _display_width(right) - 1
    if avail >= 4:
        if has_pct:
            text = _progress_text(label, variant, short, avail, bytes_done, bytes_total)
        else:
            text = _fit_label(label, variant, avail, short)
    else:
        text = ""
    return head_c + text + ((" " + right_c) if text else right_c)

def _progress_done(label, step, total, elapsed, variant="", short=""):
    cols = max(20, _cols() - 1)
    timer = _fmt_seconds(elapsed)
    text = ""
    tail = "  " + timer
    if step and total:
        bw = _bar_width(cols)
        bar = (" " + _bar_text(1.0, bw)) if bw else ""
        head = "  ✓" + bar + " %d/%d " % (step, total)
        avail = cols - _display_width(head) - _display_width(tail)
        text = _fit_label(label, variant, avail, short) if avail >= 4 else ""
        if _COLOR and bw:
            head_c = "  " + _c("✓", _GREEN, True) + " " + _bar_colored(1.0, bw, _GREEN) + " " + _c("%d/%d" % (step, total), _GREEN, True) + " "
        else:
            head_c = head
    else:
        head = "  ✓ "
        avail = cols - _display_width(head) - _display_width(tail)
        text = _fit_label(label, variant, avail, short) if avail >= 4 else ""
        head_c = "  " + _c("✓", _GREEN, True) + " "
    return head_c + text + (_dim(tail) if text else "")


def _spinner_run(cmd, label, env=None, quiet=False, step=None, total=None, variant="", short="", progress=False, stall_timeout=0, min_kbps=0):
    use_tty = _tty(sys.stderr) and not quiet
    plain_label = label + ((" · " + variant) if variant else "")
    if not quiet and not use_tty:
        _emit("  · " + plain_label + "…")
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
    lines = []
    prog = {"value": (0, 0), "last": time.time()}

    def _reader():
        try:
            for raw in proc.stdout:
                line = raw.rstrip()
                if not line:
                    continue
                if progress and line.startswith("Progress ") and " of " in line:
                    try:
                        left, right = line[len("Progress "):].split(" of ", 1)
                        got = int(left.strip())
                        size = int(right.strip())
                        if size > 0:
                            value = (max(0, min(got, size)), size)
                            if value != prog["value"]:
                                prog["value"] = value
                                prog["last"] = time.time()
                    except Exception:
                        pass
                    continue
                lines.append(line)
                if len(lines) > 160:
                    del lines[:60]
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
    prog["last"] = start
    aborted = False
    if use_tty:
        sys.stderr.write("\033[?25l")
        sys.stderr.flush()
    try:
        while proc.poll() is None:
            now = time.time()
            if progress and stall_timeout and not aborted:
                pd, pt = prog["value"]
                spent = now - start
                idle = now - prog["last"]
                slow = bool(min_kbps and pd > 0 and spent >= 12.0 and (pd / 1024.0 / spent) < min_kbps)
                if idle >= stall_timeout or slow:
                    aborted = True
                    try:
                        proc.kill()
                    except Exception:
                        pass
                    break
            if use_tty:
                pd, pt = prog["value"] if progress else (0, 0)
                sys.stderr.write("\r\033[2K" + _spinner_line(
                    label, step, total, now - start, frame, variant, short, pd, pt
                ))
                sys.stderr.flush()
            frame += 1
            time.sleep(0.12)
        reader.join(timeout=1.0)
    finally:
        if use_tty:
            sys.stderr.write("\r\033[2K\033[?25h")
            sys.stderr.flush()
    elapsed = time.time() - start
    returncode = 124 if aborted else proc.returncode
    if not quiet:
        if use_tty and returncode == 0:
            sys.stderr.write(_progress_done(label, step, total, elapsed, variant, short) + "\n")
            sys.stderr.flush()
        elif not use_tty and returncode == 0:
            _emit("  ✓ " + plain_label + "  " + _fmt_seconds(elapsed))
    return returncode, "\n".join(lines[-20:])

def _find_supported_python():
    test = "import sys; raise SystemExit(0 if (3, 10) <= sys.version_info[:2] <= (3, 14) else 1)"
    if os.name == "nt":
        py = shutil.which("py")
        if py:
            for flag in ("-3.13", "-3.12", "-3.11", "-3.14", "-3.10", "-3"):
                try:
                    code = subprocess.call([py, flag, "-c", test], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except Exception:
                    code = 1
                if code == 0:
                    return [py, flag]
    names = ["python3.13", "python3.12", "python3.11", "python3.14", "python3.10", "python3", "python"]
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

if not (MIN_ENGINE <= sys.version_info[:2] <= MAX_ENGINE):
    newer = _find_supported_python()
    if newer:
        _reexec(prefix=newer)
    _fail("需要 Python 3.10–3.14，当前为 %s" % platform.python_version())
    _emit("    " + _dim("请运行 install.sh / install.ps1 自动安装，或手动安装 Python 3.10–3.14 后重试"))
    raise SystemExit(2)

if DEPS_DIR.is_dir():
    _deps_str = str(DEPS_DIR)
    if _deps_str not in sys.path:
        sys.path.insert(0, _deps_str)


def _is_android():
    return sys.platform == "android"


def _deps_ok():
    if _is_android():
        for name in ("requests", "websocket", "cryptography", "greenlet", "playwright"):
            try:
                if importlib.util.find_spec(name) is None:
                    return False
            except Exception:
                return False
        probe = (
            "import requests, websocket, greenlet\n"
            "from cryptography.hazmat.primitives.ciphers.aead import AESGCM\n"
            "from playwright.sync_api import sync_playwright\n"
        )
    else:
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


def _termux_prefix():
    return Path(os.environ.get("PREFIX") or "/data/data/com.termux/files/usr")


def _android_chromium_path():
    env_path = os.environ.get("PLAYWRIGHT_CHROMIUM_PATH") or ""
    prefix = _termux_prefix()
    candidates = [
        env_path,
        str(prefix / "lib" / "chromium" / "chrome"),
        str(prefix / "lib" / "chromium" / "chromium-launcher.sh"),
        str(prefix / "bin" / "chromium-browser"),
        str(prefix / "bin" / "chromium"),
        shutil.which("chromium-browser") or "",
        shutil.which("chromium") or "",
    ]
    for item in candidates:
        if item and os.path.isfile(item) and os.access(item, os.X_OK):
            return os.path.realpath(item)
    return ""


def _android_node_path():
    env_path = os.environ.get("PLAYWRIGHT_NODEJS_PATH") or ""
    prefix = _termux_prefix()
    candidates = [
        env_path,
        shutil.which("node") or "",
        str(prefix / "bin" / "node"),
    ]
    for item in candidates:
        if item and os.path.isfile(item) and os.access(item, os.X_OK):
            return os.path.realpath(item)
    return ""


def _android_playwright_target():
    return DEPS_DIR / "playwright" / "driver" / "package" / "lib" / "coreBundle.js"


def _android_playwright_patched():
    target = _android_playwright_target()
    try:
        with open(str(target), "r", encoding="utf-8", errors="ignore") as fh:
            return ANDROID_STEALTH_FLAG in fh.read(4096)
    except Exception:
        return False


def _android_playwright_patch():
    target = _android_playwright_target()
    if not target.is_file():
        return False
    if _android_playwright_patched():
        return True
    try:
        content = target.read_text(encoding="utf-8", errors="ignore")
        payload = (
            'Object.defineProperty(process, "platform", {value: "linux", configurable: true});\n'
            'try { Object.defineProperty(require("os"), "platform", {value: () => "linux", configurable: true}); } catch (e) {}\n'
        )
        target.write_text(payload + content, encoding="utf-8")
        return _android_playwright_patched()
    except Exception:
        return False


def _android_env(extra=None):
    env = os.environ.copy()
    env["DEBIAN_FRONTEND"] = "noninteractive"
    chrome = _android_chromium_path()
    node = _android_node_path()
    if chrome:
        env["PLAYWRIGHT_CHROMIUM_PATH"] = chrome
    if node:
        env["PLAYWRIGHT_NODEJS_PATH"] = node
    env["PLAYWRIGHT_CHROMIUM_USE_HEADLESS_NEW"] = "1"
    env["PW_EXPERIMENTAL_CHROMIUM_USE_HEADLESS_NEW"] = "1"
    env["PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD"] = "1"
    if extra:
        env.update(extra)
    return env


ANDROID_SETUP_STEPS = 6


def _android_pkg_system(total=3):
    env = os.environ.copy()
    env["DEBIAN_FRONTEND"] = "noninteractive"
    steps = [
        (["pkg", "install", "-y", "x11-repo"], "启用 x11 软件源", "启用 x11 软件源"),
        (["pkg", "update", "-y"], "刷新软件源索引", "刷新软件源"),
        (["pkg", "install", "-y", "chromium", "nodejs", "python-greenlet", "python-cryptography"], "安装 Chromium / Node.js / Python 扩展", "安装 Chromium 等组件"),
    ]
    for idx, (cmd, label, short) in enumerate(steps, 1):
        code, out = _spinner_run(cmd, label, env=env, step=idx, total=total, short=short)
        if code != 0:
            _fail("%d/%d %s 失败" % (idx, total, label))
            for line in (out or "").splitlines()[-8:]:
                _emit("    " + _dim(_cut(line, _cols() - 6)))
            _emit("    " + _dim("可先执行 termux-change-repo 切换软件源镜像，再重新运行"))
            raise SystemExit(2)


def _probe_mirror_speed(index, package, needles):
    base = index.rstrip("/")
    page = base + "/" + package + "/"
    req = urllib.request.Request(page, headers={"User-Agent": "pip/24.0"})
    with urllib.request.urlopen(req, timeout=4) as resp:
        body = resp.read(1000000).decode("utf-8", "ignore")
    href = ""
    for part in body.split('href="')[1:]:
        cand = part.split('"', 1)[0]
        low = cand.lower()
        if all(n.lower() in low for n in needles):
            href = cand.split("#", 1)[0]
            break
    if not href:
        return 0.0
    wheel = urllib.parse.urljoin(page, href)
    started = time.time()
    req = urllib.request.Request(
        wheel, headers={"Range": "bytes=0-262143", "User-Agent": "pip/24.0"}
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        if resp.status not in (200, 206):
            return 0.0
        chunk = resp.read(262144)
    if len(chunk) < 65536:
        return 0.0
    return len(chunk) / max(time.time() - started, 0.001)


def _rank_pip_indexes(indexes, package, needles):
    if len(indexes) < 2:
        return indexes
    speeds = {}
    threads = []
    for idx in indexes:
        if not idx:
            continue

        def run(i=idx):
            try:
                speeds[i] = _probe_mirror_speed(i, package, needles)
            except Exception:
                speeds[i] = 0.0

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        threads.append(thread)
    deadline = time.time() + 5.5
    for thread in threads:
        left = deadline - time.time()
        if left <= 0:
            break
        thread.join(left)
    ranked = [(-(speeds.get(idx, 0.0)), pos, idx) for pos, idx in enumerate(indexes)]
    ranked.sort()
    ordered = [idx for _, _, idx in ranked]
    if "" in ordered and len(ordered) > 1:
        ordered = [x for x in ordered if x != ""] + [""]
    return ordered


def _android_install_deps():
    total = ANDROID_SETUP_STEPS
    _step("准备 Termux 原生浏览器环境")
    plan = "共 %d 步：软件源 → 浏览器 → 依赖 → Playwright → 校验" % total
    header = "delta-key %s · %s" % (VERSION, plan)
    if _display_width("  " + header) > _cols() - 1:
        header = "delta-key %s · 共 %d 步" % (VERSION, total)
    _emit("  " + _dim(header))
    _android_pkg_system(total=total)
    if not _ensure_pip():
        _fail("pip 不可用，无法自动安装依赖")
        raise SystemExit(2)
    indexes = _pip_indexes()
    pyver = "%d.%d" % sys.version_info[:2]
    last_err = ""
    deps_ok = False
    deps_attempt = 0
    for attempt, index in enumerate(indexes, 1):
        last_err = ""
        variant = "源 %d/%d" % (attempt, len(indexes))
        shutil.rmtree(str(DEPS_DIR), ignore_errors=True)
        DEPS_DIR.mkdir(parents=True, exist_ok=True)
        common = [
            sys.executable, "-m", "pip", "install",
            "--disable-pip-version-check", "--no-warn-script-location",
            "--progress-bar", "raw", "--timeout", "30", "--retries", "2",
            "--target", str(DEPS_DIR),
        ]
        if index:
            common.extend(["-i", index])
        code, out = _spinner_run(
            common + ANDROID_REQUIREMENTS, "安装 Python 依赖",
            step=4, total=total, variant=variant, short="Python 依赖", progress=True,
        )
        if code == 0:
            deps_ok = True
            deps_attempt = attempt
            break
        last_err = out[-600:] if out else "pip 返回 %d" % code
        _warn("Python 依赖安装失败，切换下一镜像")
    if not deps_ok:
        _fail("Termux 运行环境安装失败")
        if last_err:
            for line in str(last_err).splitlines()[-6:]:
                _emit("    " + _dim(_cut(line, _cols() - 6)))
        _emit("    " + _dim("可先执行 termux-change-repo 切换软件源，再运行 python delta_key.py --setup"))
        raise SystemExit(2)

    remaining = indexes[deps_attempt - 1:]
    _emit("  " + _dim("选择下载源…"))
    pw_indexes = _rank_pip_indexes(
        remaining, "playwright", ("playwright-" + PLAYWRIGHT_VERSION, "aarch64")
    )
    pw_ok = False
    for attempt, index in enumerate(pw_indexes, 1):
        last_err = ""
        variant = "源 %d/%d" % (attempt, len(pw_indexes))
        cmd_pw = [
            sys.executable, "-m", "pip", "install",
            "--disable-pip-version-check", "--no-warn-script-location",
            "--progress-bar", "raw", "--timeout", "60", "--retries", "2",
            "--target", str(DEPS_DIR), "--upgrade", "--no-deps", "--only-binary=:all:",
            "--platform", "manylinux_2_17_aarch64",
            "--python-version", pyver, "--implementation", "py", "--abi", "none",
            "playwright==" + PLAYWRIGHT_VERSION,
        ]
        if index:
            cmd_pw.extend(["-i", index])
        last_source = attempt == len(pw_indexes)
        code, out = _spinner_run(
            cmd_pw, "安装 Playwright（arm64）",
            step=5, total=total, variant=variant, short="Playwright", progress=True,
            stall_timeout=0 if last_source else 20,
            min_kbps=0 if last_source else 80,
        )
        if code != 0:
            last_err = out[-600:] if out else "pip 返回 %d" % code
            _warn("下载过慢，切换下一镜像" if code == 124 else "Playwright 安装失败，切换下一镜像")
            continue
        unused_node = DEPS_DIR / "playwright" / "driver" / "node"
        try:
            if unused_node.is_file():
                unused_node.unlink()
        except Exception:
            pass
        if not _android_playwright_patch():
            last_err = "Playwright 平台补丁写入失败"
            _warn("Playwright 平台补丁写入失败，切换下一镜像")
            continue
        env = _android_env()
        old = env.get("PYTHONPATH") or ""
        env["PYTHONPATH"] = str(DEPS_DIR) + ((os.pathsep + old) if old else "")
        probe = (
            "import requests, websocket, greenlet\n"
            "from cryptography.hazmat.primitives.ciphers.aead import AESGCM\n"
            "from playwright.sync_api import sync_playwright\n"
        )
        vcode, _ = _spinner_run(
            [sys.executable, "-c", probe], "校验运行环境",
            env=env, step=6, total=total, short="校验环境",
        )
        if vcode == 0:
            pw_ok = True
            break
        last_err = "依赖安装后导入验证失败"
        _warn("导入校验失败，切换下一镜像")
    if not pw_ok:
        _fail("Termux 运行环境安装失败")
        if last_err:
            for line in str(last_err).splitlines()[-6:]:
                _emit("    " + _dim(_cut(line, _cols() - 6)))
        _emit("    " + _dim("可先执行 termux-change-repo 切换软件源，再运行 python delta_key.py --setup"))
        raise SystemExit(2)
    _ok("依赖已安装到 .deps/py%d%d" % (sys.version_info[0], sys.version_info[1]))
    _reexec(extra_env={"DELTA_DEPS_READY": "1"})

def _install_deps():
    _step("准备运行环境")
    _emit("  Python %s · %s %s" % (platform.python_version(), platform.system(), platform.machine()))
    if _is_android():
        _android_install_deps()
        return
    if not _ensure_pip():
        _fail("pip 不可用，无法自动安装依赖")
        _emit("    " + _dim("Debian/Ubuntu 可先执行：sudo apt install python3-pip python3-venv"))
        raise SystemExit(2)
    indexes = _pip_indexes()
    ok = False
    last_err = ""
    for attempt, index in enumerate(indexes, 1):
        variant = "源 %d/%d" % (attempt, len(indexes))
        shutil.rmtree(str(DEPS_DIR), ignore_errors=True)
        DEPS_DIR.mkdir(parents=True, exist_ok=True)
        cmd = [
            sys.executable, "-m", "pip", "install",
            "--disable-pip-version-check", "--no-warn-script-location",
            "--progress-bar", "raw", "--timeout", "30", "--retries", "2",
            "--target", str(DEPS_DIR),
        ]
        if index:
            cmd.extend(["-i", index])
        cmd.extend(REQUIREMENTS)
        name = "安装 Python 依赖"
        code, out = _spinner_run(cmd, name, variant=variant, progress=True)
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
            _warn("Python 依赖安装失败，切换下一镜像")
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
    if _is_android():
        return bool(_android_chromium_path() and _android_node_path() and _android_playwright_patched())
    try:
        from camoufox.pkgman import camoufox_path

        path = Path(camoufox_path(download_if_missing=False))
        return path.exists() and path.is_dir()
    except Exception:
        return False


def _pick_line(candidates, cols):
    for line in candidates:
        if _display_width(line) <= cols:
            return line
    return _cut(candidates[-1], cols)


def _progress_line(label, done, total, started, frame, final=False):
    cols = max(20, _cols() - 1)
    elapsed = max(0.001, time.time() - started)
    speed = done / elapsed
    spin = _SPIN[frame % len(_SPIN)]
    if total > 0:
        pct = max(0, min(100, int(done * 100 / total)))
        bw = _bar_width(cols)
        bar = _bar_text(float(done) / float(total), bw) if bw else ""
        prefix = ("  " + bar + " " if bar else "  ") + "%d%%" % pct
        eta = ""
        if speed > 0 and pct < 100:
            eta = "剩" + _fmt_seconds(max(0, total - done) / speed)
        pair = _pair(done, total)
        rate = "%s/s" % _size(speed)
        candidates = [
            "%s %s  %s %s %s %s" % (prefix, label, pair, rate, eta, spin),
            "%s %s  %s %s %s" % (prefix, label, pair, rate, spin),
            "%s %s  %s %s" % (prefix, label, pair, spin),
            "%s %s  %s" % (prefix, label, pair),
            "%s %s %s" % (prefix, label, rate),
            "%s %s" % (prefix, label),
        ]
        avail = cols - _display_width(prefix) - 2
        if avail >= 6:
            short = _cut(label, avail)
            candidates.append("%s %s %s" % (prefix, short, spin))
            candidates.append("%s %s" % (prefix, short))
        candidates.append("%s %s" % (prefix, spin))
        candidates.append(prefix)
        line = _pick_line(candidates, cols)
        if bar and _COLOR and bar in line:
            line = line.replace(bar, _bar_colored(float(done) / float(total), bw), 1)
        return line
    prefix = "  " + spin + " "
    size_txt = _size(done)
    rate = "%s/s" % _size(speed)
    candidates = [
        "%s%s  已下载 %s · %s" % (prefix, label, size_txt, rate),
        "%s%s  已下载 %s" % (prefix, label, size_txt),
        "%s已下载 %s · %s" % (prefix, size_txt, rate),
        "%s已下载 %s" % (prefix, size_txt),
        prefix + spin,
    ]
    avail = cols - _display_width(prefix) - 2
    if avail >= 6:
        candidates.insert(2, "%s%s  已下载 %s" % (prefix, _cut(label, avail), size_txt))
    line = _pick_line(candidates, cols)
    return line


def _download(url, dest, label):
    req = urllib.request.Request(url, headers={"User-Agent": "delta-key/%s" % VERSION})
    started = time.time()
    frame = 0
    done = 0
    total = 0
    part = str(dest) + ".part"
    use_tty = _tty(sys.stderr)
    last_draw = 0.0
    if use_tty:
        sys.stderr.write("\033[?25l")
        sys.stderr.flush()
    try:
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
                if use_tty:
                    now = time.time()
                    if frame == 1 or now - last_draw >= 0.1:
                        sys.stderr.write("\r\033[2K" + _progress_line(label, done, total, started, frame))
                        sys.stderr.flush()
                        last_draw = now
                elif not total or done * 10 // total > (done - len(chunk)) * 10 // total:
                    _emit("  · %s %d%%" % (label, int(done * 100 / total) if total else 0))
        os.replace(part, str(dest))
    except BaseException:
        try:
            os.unlink(part)
        except Exception:
            pass
        raise
    finally:
        if use_tty:
            sys.stderr.write("\r\033[2K\033[?25h")
            sys.stderr.flush()
    cols = max(20, _cols() - 1)
    head = "  ✓ "
    tail = " 已下载完 · " + _size(done)
    avail = cols - _display_width(head) - _display_width(tail)
    shown = _cut(label, max(1, avail))
    if use_tty:
        sys.stderr.write("  " + _c("✓", _GREEN, True) + " " + shown + _dim(tail) + "\n")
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


def _android_install_browser():
    _step("准备 Termux 原生浏览器")
    if not (_android_chromium_path() and _android_node_path()):
        _android_pkg_system()
    if not _android_playwright_patch():
        _fail("Playwright 平台补丁写入失败")
        _emit("    " + _dim("可删除 .deps 目录后重试：python delta_key.py --setup"))
        raise SystemExit(2)
    chrome = _android_chromium_path()
    env = _android_env()
    _ok("浏览器已就绪 · Chromium %s" % chrome)
    if not env.get("PLAYWRIGHT_NODEJS_PATH"):
        _fail("Node.js 路径未找到")
        raise SystemExit(2)
    return True


def _install_browser():
    if _browser_ready():
        return True
    if _is_android():
        return _android_install_browser()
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


def _machine():
    name = platform.machine().lower()
    if name in ("x86_64", "amd64", "x64"):
        return "x64"
    if name in ("aarch64", "arm64"):
        return "arm64"
    return name


def _platform_key():
    if struct.calcsize("P") != 8:
        return None
    machine = _machine()
    if sys.platform.startswith("win"):
        return "windows_x64" if machine == "x64" else None
    if sys.platform == "darwin":
        if machine == "arm64":
            return "macos_arm64"
        if machine == "x64":
            return "macos_x64"
        return None
    if sys.platform.startswith("linux"):
        if machine == "x64":
            return "linux_x64"
        if machine == "arm64":
            return "linux_arm64"
    if sys.platform == "android":
        return "android_arm64" if machine == "arm64" else None
    return None


def _core_manifest():
    key = _platform_key()
    if not key:
        if sys.platform == "android":
            _fail("原生 Termux 不支持：Camoufox 没有 Android 浏览器包，请在 proot-distro Ubuntu arm64 中运行（见 README「Android Termux」）")
        else:
            _fail("当前平台不受支持：%s %s（仅提供 64 位 Linux、macOS、Windows 运行时）" % (platform.system(), platform.machine()))
        raise SystemExit(2)
    pyver = "%d%d" % sys.version_info[:2]
    expect_py = "%d.%d" % sys.version_info[:2]
    core_dir = CORE_ROOT / key / ("py" + pyver)
    manifest_path = core_dir / "manifest.json"
    if not manifest_path.is_file():
        _fail("缺少核心运行时 core/%s/py%s，请重新运行安装脚本" % (key, pyver))
        raise SystemExit(2)
    try:
        info = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        _fail("核心运行时清单损坏，请重新运行安装脚本")
        raise SystemExit(2)
    if str(info.get("version")) != VERSION or info.get("platform") != key or info.get("python") != expect_py:
        _fail("核心运行时与启动器版本不匹配（需要 %s / %s / py%s），请重新运行安装脚本更新" % (VERSION, key, pyver))
        raise SystemExit(2)
    modules = info.get("modules")
    runtime = info.get("runtime") or "pyarmor_runtime_000000"
    runtime_dir = core_dir / runtime
    if not isinstance(modules, dict) or not (runtime_dir / "__init__.py").is_file() or not list(runtime_dir.glob("pyarmor_runtime.*")):
        _fail("核心运行时不完整，请重新运行安装脚本")
        raise SystemExit(2)
    for name in ("delta_vault", "delta_key", "delta_ui"):
        files = modules.get(name)
        if not isinstance(files, list) or not files:
            _fail("核心运行时缺少模块：%s，请重新运行安装脚本" % name)
            raise SystemExit(2)
        for filename in files:
            if not isinstance(filename, str) or "/" in filename or "\\" in filename or ".." in filename or not (core_dir / filename).is_file():
                _fail("核心运行时文件缺失：%s，请重新运行安装脚本" % name)
                raise SystemExit(2)
    return core_dir, key, pyver, modules, runtime


def _preload_android_libpython():
    if not _is_android():
        return True
    try:
        import ctypes
    except Exception:
        return False
    mode = getattr(ctypes, "RTLD_GLOBAL", 0x100)
    ver = "%d.%d" % sys.version_info[:2]
    major = str(sys.version_info[0])
    dirs = []
    for item in (os.environ.get("PREFIX") or "", str(Path(sys.prefix) / "lib"), "/data/data/com.termux/files/usr/lib"):
        if item and item not in dirs:
            dirs.append(item)
    for libdir in dirs:
        for pattern in ("libpython%s.so*" % ver, "libpython%s.so*" % major):
            for cand in sorted(Path(libdir).glob(pattern)):
                try:
                    ctypes.CDLL(str(cand), mode=mode)
                    return True
                except Exception:
                    pass
    for name in ("libpython%s.so" % ver, "libpython%s.so.1.0" % ver, "libpython%s.so" % major):
        try:
            ctypes.CDLL(name, mode=mode)
            return True
        except Exception:
            pass
    return False


def _run_core():
    _preload_android_libpython()
    core_dir, key, pyver, modules, runtime = _core_manifest()
    core_path = str(core_dir)
    if core_path not in sys.path:
        sys.path.insert(0, core_path)
    os.environ["DELTA_KEY_HOME"] = str(BASE_DIR)
    import types

    for name in ("delta_vault", "delta_key", "delta_ui"):
        files = modules[name]
        shared = {}
        chunks = []
        for index, filename in enumerate(files):
            path = core_dir / filename
            modname = "_delta_core_%s_%d" % (name, index)
            spec = importlib.util.spec_from_file_location(modname, str(path))
            if spec is None or spec.loader is None:
                _fail("核心运行时加载失败：%s" % filename)
                raise SystemExit(2)
            mod = importlib.util.module_from_spec(spec)
            mod.__dict__.update(shared)
            mod.__package__ = ""
            mod.__file__ = str(path)
            sys.modules[modname] = mod
            try:
                spec.loader.exec_module(mod)
            except Exception as exc:
                _fail("核心运行时加载失败：%s" % exc)
                raise SystemExit(2)
            for key_name, value in list(mod.__dict__.items()):
                if not (key_name.startswith("__") and key_name.endswith("__")):
                    shared[key_name] = value
            chunks.append(mod)
        for mod in chunks:
            mod.__dict__.update(shared)
        fake = types.ModuleType(name)
        fake.__file__ = str(core_dir / files[0])
        fake.__package__ = ""
        fake.__dict__.update(shared)
        sys.modules[name] = fake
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
    core_dir, core_key, core_pyver, core_modules, core_runtime = _core_manifest()
    _prepare_environment()
    if args == ["--setup"]:
        import requests
        import websocket
        import cryptography

        _step("运行环境")
        _ok("Python %s · %s %s" % (platform.python_version(), platform.system(), platform.machine()))
        _ok("requests %s · websocket-client %s · cryptography %s" % (
            getattr(requests, "__version__", "?"),
            getattr(websocket, "__version__", "?"),
            getattr(cryptography, "__version__", "?"),
        ))
        if _is_android():
            try:
                from playwright._repo_version import version as pw_version
            except Exception:
                pw_version = "?"
            _ok("Playwright %s · Chromium %s" % (pw_version, _android_chromium_path() or "未找到"))
        else:
            from camoufox.pkgman import camoufox_path

            browser_path = camoufox_path(download_if_missing=False)
            _ok("Camoufox 浏览器 %s" % Path(browser_path).name)
        chunk_count = sum(len(v) for v in core_modules.values())
        _ok("加密核心 %s · py%s" % (core_key, core_pyver))
        _ok("%d 个受保护模块" % chunk_count)
        _emit("")
        _emit("  " + _c("环境就绪", _GREEN, True) + _dim(" · python delta_key.py"))
        return 0
    return _run_core()


if __name__ == "__main__":
    raise SystemExit(main())