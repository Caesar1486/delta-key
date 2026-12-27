#!/bin/sh
set -u

REPO="Caesar1486/delta-key"
RAW_BASE="https://raw.githubusercontent.com/$REPO/main"
REL_BASE="https://github.com/$REPO/releases/latest/download"
MIRROR_TAG_FALLBACK="v4.1.3"
MIRROR_HOSTS="fastly.jsdelivr.net testingcf.jsdelivr.net gcore.jsdelivr.net cdn.jsdelivr.net"
MIRROR_BASES=""
LOADER_FILE="delta_key.py"

DIR="${DELTA_KEY_DIR:-$HOME/delta-key}"
RUN_PANEL=1

TTY_UI=0
if [ -t 1 ] && [ "${TERM:-}" != "dumb" ]; then
    TTY_UI=1
fi

TICK_MS=100
sleep 0.1 2>/dev/null || TICK_MS=1000
COLS=80
LAST_LINE=""

term_cols() {
    c=""
    case "${COLUMNS:-}" in
        ''|*[!0-9]*) ;;
        *) [ "$COLUMNS" -ge 20 ] && c="$COLUMNS" ;;
    esac
    if [ -z "$c" ] && command -v tput >/dev/null 2>&1; then
        c=$(tput cols 2>/dev/null) || c=""
    fi
    if [ -z "$c" ] && command -v stty >/dev/null 2>&1; then
        for _sz in "$(stty size 2>/dev/null </dev/tty)" "$(stty size 2>/dev/null <&1)"; do
            _v=${_sz#* }
            case "$_v" in
                ''|*[!0-9]*) ;;
                *) [ "$_v" -ge 20 ] && [ "$_v" -le 1000 ] && c="$_v" && break ;;
            esac
        done
    fi
    if [ -z "$c" ] && [ -n "${PY:-}" ]; then
        c=$("$PY" - <<'PYEOF' 2>/dev/null
import os
try:
    print(os.get_terminal_size(2).columns)
except OSError:
    try:
        print(os.get_terminal_size(os.open("/dev/tty", os.O_RDONLY)).columns)
    except OSError:
        print(80)
PYEOF
) || c=""
    fi
    case "$c" in
        ''|*[!0-9]*) c=80 ;;
        *) { [ "$c" -lt 20 ] || [ "$c" -gt 1000 ]; } && c=80 ;;
    esac
    printf '%s' "$c"
}

if [ "$TTY_UI" = "1" ]; then
    trap 'printf "\033[?25h"' EXIT
fi

info() { printf '  %s\n' "$*"; }
step() { printf '\n▸ %s\n' "$*"; }
ok()   { printf '  ✓ %s\n' "$*"; }
warn() { printf '  ! %s\n' "$*" >&2; }
die()  { printf '\n✗ %s\n' "$*" >&2; exit 1; }

usage() {
    cat <<'EOF'
用法：install.sh [--dir PATH] [--no-run]
  --dir PATH     安装目录（默认 ~/delta-key）
  --no-run       只下载并完成环境安装，不进入面板
  -h, --help     显示本说明
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --dir)
            [ $# -ge 2 ] || die "--dir 后面要跟路径"
            DIR="$2"; shift 2 ;;
        --dir=*) DIR="${1#--dir=}"; shift ;;
        --no-run) RUN_PANEL=0; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "不认识的参数：$1（--help 看用法）" ;;
    esac
done

case "$DIR" in
    "~") DIR="$HOME" ;;
    "~/"*) DIR="$HOME/${DIR#\~/}" ;;
esac

step "检查环境"
OS="linux"
UNAME_S="$(uname -s 2>/dev/null || echo unknown)"
if [ "$UNAME_S" = "Darwin" ]; then
    OS="macos"
elif [ -n "${TERMUX_VERSION:-}" ] && [ -d /data/data/com.termux/files/usr ] && [ ! -f /etc/os-release ]; then
    OS="termux"
fi
info "平台：$OS"

find_python() {
    for c in python3.13 python3.12 python3.11 python3.14 python3.10 python3 python; do
        if command -v "$c" >/dev/null 2>&1 \
            && "$c" -c 'import sys; raise SystemExit(0 if (3, 10) <= sys.version_info[:2] <= (3, 14) and sys.maxsize > 2**32 else 1)' >/dev/null 2>&1; then
            PY="$c"
            return 0
        fi
    done
    PY=""
    return 1
}

install_python() {
    SUDO=""
    if [ "$(id -u)" != "0" ]; then
        if command -v sudo >/dev/null 2>&1; then
            SUDO="sudo"
        elif command -v doas >/dev/null 2>&1; then
            SUDO="doas"
        fi
    fi
    if [ "$OS" = "termux" ]; then
        pkg update -y >/dev/null 2>&1 || true
        pkg install -y python || die "pkg install python 失败，请手动安装 Python 3.10–3.14 后重跑"
    elif [ "$OS" = "macos" ]; then
        if command -v brew >/dev/null 2>&1; then
            brew install python || die "brew install python 失败"
        else
            die "缺少 Python 3.10–3.14。请从 https://www.python.org/downloads/ 安装，或先安装 Homebrew 后重试"
        fi
    elif command -v apt-get >/dev/null 2>&1; then
        $SUDO apt-get update -y >/dev/null 2>&1 || true
        for pkg in python3 python3.13 python3.12 python3.11 python3.10 python3.14; do
            $SUDO apt-get install -y "$pkg" >/dev/null 2>&1 || true
            find_python && return 0
        done
    elif command -v dnf >/dev/null 2>&1; then
        for pkg in python3.13 python3.12 python3.11 python3.10 python3.14 python3; do
            $SUDO dnf install -y "$pkg" >/dev/null 2>&1 || true
            find_python && return 0
        done
    elif command -v yum >/dev/null 2>&1; then
        for pkg in python3.13 python3.12 python3.11 python3.10 python3.14 python3; do
            $SUDO yum install -y "$pkg" >/dev/null 2>&1 || true
            find_python && return 0
        done
    elif command -v pacman >/dev/null 2>&1; then
        $SUDO pacman -Sy --noconfirm python || die "pacman 安装 python 失败"
    elif command -v zypper >/dev/null 2>&1; then
        for pkg in python313 python312 python311 python310 python3; do
            $SUDO zypper -n install "$pkg" >/dev/null 2>&1 || true
            find_python && return 0
        done
    elif command -v apk >/dev/null 2>&1; then
        $SUDO apk add --no-cache python3 || die "apk add python3 失败"
    elif command -v xbps-install >/dev/null 2>&1; then
        $SUDO xbps-install -Sy python3 || die "xbps-install python3 失败"
    elif command -v nix-env >/dev/null 2>&1; then
        nix-env -iA nixpkgs.python3 || die "nix-env 安装 python3 失败"
    else
        die "系统里没有 Python 3.10–3.14，也没有可用的包管理器。请先从 https://www.python.org/downloads/ 安装"
    fi
}

PY=""
if ! find_python; then
    info "没找到 Python 3.10–3.14，尝试自动安装 …"
    install_python
    find_python || die "仍找不到 64 位 Python 3.10–3.14，请手动安装后重跑本脚本"
fi
ok "Python $("$PY" -c 'import platform; print(platform.python_version())')（$PY）"

PLATKEY=$("$PY" - <<'PYEOF'
import platform, sys
if sys.maxsize <= 2**32:
    print("")
    raise SystemExit(0)
m = platform.machine().lower()
m = "x64" if m in ("x86_64", "amd64", "x64") else "arm64" if m in ("aarch64", "arm64") else m
if sys.platform.startswith("win"):
    key = "windows_x64" if m == "x64" else ""
elif sys.platform == "darwin":
    key = {"arm64": "macos_arm64", "x64": "macos_x64"}.get(m, "")
elif sys.platform.startswith("linux"):
    key = {"x64": "linux_x64", "arm64": "linux_arm64"}.get(m, "")
elif sys.platform == "android":
    key = "android_arm64" if m == "arm64" else ""
else:
    key = ""
print(key)
PYEOF
)
[ -n "$PLATKEY" ] || die "当前平台或 Python 架构不受支持（仅提供 64 位 Linux/macOS/Windows/Android Termux）"
PYTAG=$("$PY" -c 'import sys; print("%d%d" % sys.version_info[:2])')
CORE_NAME="delta_core_${PLATKEY}_py${PYTAG}.zip"
CORE_REL="core/${PLATKEY}/py${PYTAG}.zip"
info "运行时：$PLATKEY / py$PYTAG"

fetch() {
    if command -v curl >/dev/null 2>&1; then
        case "$1" in
            *github*)
                curl -fsSL --connect-timeout 3 --max-time 15 -o "$2" "$1" 2>/dev/null && return 0 ;;
            *)
                curl -fsSL --connect-timeout 4 --max-time 30 --retry 1 --retry-delay 1 -o "$2" "$1" 2>/dev/null && return 0 ;;
        esac
        return 1
    fi
    if command -v wget >/dev/null 2>&1; then
        wget -q -T 5 -t 2 -O "$2" "$1" 2>/dev/null && return 0
        return 1
    fi
    if [ -n "${PY:-}" ]; then
        "$PY" - "$1" "$2" <<'PYEOF' 2>/dev/null && return 0
import sys, urllib.request
try:
    req = urllib.request.Request(sys.argv[1], headers={"User-Agent": "delta-key-installer"})
    with urllib.request.urlopen(req, timeout=30) as r, open(sys.argv[2], "wb") as f:
        f.write(r.read(20 * 1024 * 1024))
except Exception:
    sys.exit(1)
PYEOF
    fi
    return 1
}

file_size() {
    if [ -f "$1" ]; then
        s=$(wc -c < "$1" 2>/dev/null) || s=0
        printf '%s' "$((s + 0))"
    else
        printf '0'
    fi
}

human_size() {
    b="$1"
    if [ "$b" -ge 1048576 ]; then
        printf '%d.%d MB' $((b / 1048576)) $(( (b % 1048576) * 10 / 1048576 ))
    elif [ "$b" -ge 1024 ]; then
        printf '%d KB' $((b / 1024))
    else
        printf '%d B' "$b"
    fi
}

size_short() {
    b="$1"
    if [ "$b" -ge 1048576 ]; then
        printf '%d.%dM' $((b / 1048576)) $(( (b % 1048576) * 10 / 1048576 ))
    elif [ "$b" -ge 1024 ]; then
        printf '%dK' $((b / 1024))
    else
        printf '%dB' "$b"
    fi
}

size_pair_short() {
    a="$1"; b="$2"
    if [ "$b" -ge 1048576 ]; then
        printf '%d.%d/%d.%dM' $((a / 1048576)) $(( (a % 1048576) * 10 / 1048576 )) \
            $((b / 1048576)) $(( (b % 1048576) * 10 / 1048576 ))
    elif [ "$b" -ge 1024 ]; then
        printf '%d/%dK' $((a / 1024)) $((b / 1024))
    else
        printf '%d/%dB' "$a" "$b"
    fi
}

url_size() {
    n=""
    if command -v curl >/dev/null 2>&1; then
        n=$(curl -fsSIL --connect-timeout 3 --max-time 6 "$1" 2>/dev/null \
            | grep -i '^content-length:' | tail -n 1 | cut -d: -f2 | tr -cd '0-9')
    elif command -v wget >/dev/null 2>&1; then
        n=$(wget --spider -S -T 5 -t 1 "$1" 2>&1 \
            | grep -i '^ *content-length:' | tail -n 1 | cut -d: -f2 | tr -cd '0-9')
    elif [ -n "${PY:-}" ]; then
        n=$("$PY" - "$1" 2>/dev/null <<'PYEOF'
import sys, urllib.request
try:
    req = urllib.request.Request(sys.argv[1], method="HEAD",
                                 headers={"User-Agent": "delta-key-installer"})
    with urllib.request.urlopen(req, timeout=6) as r:
        print(r.headers.get("Content-Length", "0") or 0)
except Exception:
    print(0)
PYEOF
)
    fi
    printf '%s' "${n:-0}"
}

spin_char() {
    case $(( $1 % 4 )) in
        0) printf '|' ;;
        1) printf '/' ;;
        2) printf '-' ;;
        *) printf '%s' '\' ;;
    esac
}

draw_bar() {
    label="$1"; now="$2"; total="$3"; frame="${4:-0}"
    spin=$(spin_char "$frame")

    speed=0
    if [ "$frame" -gt 0 ]; then
        speed=$((now * 1000 / (frame * TICK_MS)))
    fi
    speed_txt="0B/s"
    [ "$speed" -gt 0 ] && speed_txt="$(size_short "$speed")/s"

    if [ "$total" -gt 0 ]; then
        pct=$((now * 100 / total))
        [ "$pct" -gt 100 ] && pct=100
        [ "$pct" -lt 0 ] && pct=0
        filled=$((pct / 10))
        bar="["
        i=0
        while [ "$i" -lt 10 ]; do
            if [ "$i" -lt "$filled" ]; then bar="${bar}#"; else bar="${bar}-"; fi
            i=$((i + 1))
        done
        bar="${bar}]"
        pair=$(size_pair_short "$now" "$total")
        eta=""
        if [ "$speed" -gt 0 ] && [ "$pct" -lt 100 ]; then
            eta=$(( (total - now) / speed ))
            [ "$eta" -lt 0 ] && eta=0
            if [ "$eta" -ge 60 ]; then
                eta="$((eta / 60))m$((eta % 60))s"
            else
                eta="${eta}s"
            fi
        fi
        body="(${pct}% $pair $speed_txt${eta:+ ETA$eta})"
        short_body="(${pct}% $pair)"
        mini_body="(${pct}%)"
    else
        bar=""
        now_txt=$(size_short "$now")
        body="($now_txt $speed_txt)"
        short_body="($now_txt)"
        mini_body=""
    fi

    lead=""
    [ -n "$bar" ] && lead="$bar "
    if [ $((2 + ${#lead} + ${#label} + 1 + ${#body})) -lt "$COLS" ]; then
        line="  ${lead}${label} ${body}"
    else
        len_no_label=$((2 + ${#lead} + ${#short_body}))
        avail=$((COLS - 1 - len_no_label - 1))
        if [ "$avail" -ge 6 ]; then
            s_label="$label"
            while [ "${#s_label}" -gt "$avail" ]; do s_label="${s_label%?}"; done
            if [ "$s_label" != "$label" ]; then
                while [ "${#s_label}" -gt $((avail - 2)) ]; do s_label="${s_label%?}"; done
                s_label="${s_label}.."
            fi
            line="  ${lead}${s_label} ${short_body}"
        elif [ "$len_no_label" -lt "$COLS" ]; then
            line="  ${lead}${short_body}"
        elif [ -n "$mini_body" ] && [ $((2 + ${#lead} + ${#mini_body})) -lt "$COLS" ]; then
            line="  ${lead}${mini_body}"
        elif [ -n "$bar" ]; then
            line="  ${lead% }"
        else
            line="  $spin"
        fi
    fi
    [ "$line" = "${LAST_LINE:-}" ] && return 0
    LAST_LINE="$line"
    printf '\r\033[2K%s' "$line"
}

draw_probe() {
    label="$1"; frame="${2:-0}"
    spin=$(spin_char "$frame")
    line="  $spin $label ..."
    if [ "${#line}" -ge "$COLS" ]; then
        line="  $spin ..."
    fi
    [ "$line" = "${LAST_LINE:-}" ] && return 0
    LAST_LINE="$line"
    printf '\r\033[2K%s' "$line"
}

fetch_show() {
    url="$1"; dest="$2"; label="$3"
    if [ "$TTY_UI" != "1" ]; then
        info "下载 $label …"
        fetch "$url" "$dest" && [ -s "$dest" ]
        return $?
    fi
    rm -f "$dest"
    size_file="$dest.size"
    url_size "$url" >"$size_file" 2>/dev/null &
    ppid=$!
    frame=0
    LAST_LINE=""
    printf '\033[?25l'
    while kill -0 "$ppid" 2>/dev/null; do
        draw_probe "$label" "$frame"
        frame=$((frame + 1))
        sleep 0.1 2>/dev/null || sleep 1
    done
    wait "$ppid" 2>/dev/null || true
    total=$(tr -cd '0-9' <"$size_file" 2>/dev/null)
    rm -f "$size_file"
    [ -n "$total" ] || total=0
    fetch "$url" "$dest" </dev/null >/dev/null 2>&1 &
    dpid=$!
    frame=0
    LAST_LINE=""
    draw_bar "$label" 0 "$total" 0
    while kill -0 "$dpid" 2>/dev/null; do
        now=$(file_size "$dest")
        draw_bar "$label" "$now" "$total" "$frame"
        frame=$((frame + 1))
        sleep 0.1 2>/dev/null || sleep 1
    done
    wait "$dpid"
    rc=$?
    now=$(file_size "$dest")
    if [ "$rc" -eq 0 ] && [ "$now" -gt 0 ]; then
        draw_bar "$label" "$now" "$total" "$frame"
        printf '\033[?25h\r\033[2K'
        return 0
    fi
    printf '\033[?25h\r\033[2K'
    return 1
}

MIRROR_TAG=""
if [ -n "$PY" ] && command -v "$PY" >/dev/null 2>&1; then
    MIRROR_TAG="$("$PY" - "$REPO" "$MIRROR_TAG_FALLBACK" <<'PYEOF' 2>/dev/null || true
import json, re, sys, urllib.request
try:
    data = {}
    try:
        url = "https://data.jsdelivr.com/v1/packages/gh/" + sys.argv[1]
        req = urllib.request.Request(url, headers={"User-Agent": "delta-key-installer"})
        with urllib.request.urlopen(req, timeout=6) as r:
            data = json.loads(r.read(300000).decode("utf-8"))
    except Exception:
        pass
    versions = [str(x.get("version") or "") for x in (data.get("versions") or []) if isinstance(x, dict)]
    versions.append(sys.argv[2].lstrip("v"))
    versions = [v for v in versions if re.match(r"^\d+\.\d+\.\d+$", v)]
    if versions:
        print("v" + max(versions, key=lambda v: tuple(int(n) for n in v.split(".")[:3])))
except Exception:
    pass
PYEOF
)"
fi
case "$MIRROR_TAG" in
    v[0-9]*.[0-9]*.[0-9]*) ;;
    *) MIRROR_TAG="$MIRROR_TAG_FALLBACK" ;;
esac
for host in $MIRROR_HOSTS; do
    MIRROR_BASES="$MIRROR_BASES https://$host/gh/$REPO@$MIRROR_TAG"
done
MIRROR_BASES="${MIRROR_BASES# }"

step "下载程序到 $DIR"
COLS=$(term_cols)
mkdir -p "$DIR" || die "创建目录失败：$DIR"
GITHUB_BROKEN=0
PREFERRED_BASE=""
tmp="$DIR/.$LOADER_FILE.download"
fetched=0
for src_base in $PREFERRED_BASE $MIRROR_BASES; do
    [ -n "$src_base" ] || continue
    if fetch_show "$src_base/$LOADER_FILE" "$tmp" "$LOADER_FILE"; then
        mv -f "$tmp" "$DIR/$LOADER_FILE"
        PREFERRED_BASE="$src_base"
        fetched=1
        break
    fi
done
if [ "$fetched" != "1" ] && [ "$GITHUB_BROKEN" != "1" ]; then
    if fetch_show "$REL_BASE/$LOADER_FILE" "$tmp" "$LOADER_FILE"; then
        mv -f "$tmp" "$DIR/$LOADER_FILE"
        fetched=1
    elif fetch_show "$RAW_BASE/$LOADER_FILE" "$tmp" "$LOADER_FILE"; then
        mv -f "$tmp" "$DIR/$LOADER_FILE"
        fetched=1
    else
        GITHUB_BROKEN=1
    fi
fi
if [ "$fetched" != "1" ]; then
    rm -f "$tmp"
    die "下载失败：$LOADER_FILE（检查网络能否访问任一 jsDelivr 镜像或 github.com）"
fi
ok "$LOADER_FILE（已下载完 · $(human_size "$(file_size "$DIR/$LOADER_FILE")")）"

tmp="$DIR/.core.zip.download"
fetched=0
for src_base in $PREFERRED_BASE $MIRROR_BASES; do
    [ -n "$src_base" ] || continue
    if fetch_show "$src_base/$CORE_REL" "$tmp" "$CORE_NAME"; then
        mv -f "$tmp" "$DIR/.core.zip"
        fetched=1
        break
    fi
done
if [ "$fetched" != "1" ] && [ "$GITHUB_BROKEN" != "1" ]; then
    if fetch_show "$REL_BASE/$CORE_NAME" "$tmp" "$CORE_NAME"; then
        mv -f "$tmp" "$DIR/.core.zip"
        fetched=1
    elif fetch_show "$RAW_BASE/$CORE_REL" "$tmp" "$CORE_NAME"; then
        mv -f "$tmp" "$DIR/.core.zip"
        fetched=1
    fi
fi
if [ "$fetched" != "1" ]; then
    rm -f "$tmp"
    die "下载失败：$CORE_NAME（检查网络能否访问任一 jsDelivr 镜像或 github.com）"
fi
ok "$CORE_NAME（已下载完 · $(human_size "$(file_size "$DIR/.core.zip")")）"

grep -q "delta-key" "$DIR/delta_key.py" || die "下载到的 delta_key.py 不完整，请重试"
chmod +x "$DIR/delta_key.py" 2>/dev/null || true

TARGET_CORE="$DIR/core/$PLATKEY/py$PYTAG"
rm -rf "$TARGET_CORE"
mkdir -p "$TARGET_CORE" || die "创建核心目录失败：$TARGET_CORE"
"$PY" - "$DIR/.core.zip" "$TARGET_CORE" <<'PYEOF' || die "核心运行时解压失败，请重试"
import sys, zipfile
src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(src) as z:
    if z.testzip() is not None:
        raise SystemExit(1)
    for name in z.namelist():
        if name.startswith("/") or ".." in name.split("/"):
            raise SystemExit(2)
    z.extractall(dst)
PYEOF
rm -f "$DIR/.core.zip"
[ -f "$TARGET_CORE/manifest.json" ] || die "核心运行时不完整，请重试"
ok "核心运行时 core/$PLATKEY/py$PYTAG"

step "安装运行环境"
cd "$DIR" || die "进不去 $DIR"
"$PY" delta_key.py --setup || die "环境安装没通过，按上面的提示处理后重跑本脚本"

CAN_TTY=0
if ( : </dev/tty ) 2>/dev/null && ( : >/dev/tty ) 2>/dev/null; then
    CAN_TTY=1
fi

if [ "$RUN_PANEL" = "1" ]; then
    step "启动面板"
    if [ "$CAN_TTY" = "1" ]; then
        "$PY" delta_key.py </dev/tty >/dev/tty 2>&1 || warn "面板没正常启动，可手动运行：cd \"$DIR\" && $PY delta_key.py"
    else
        warn "当前没有交互终端，跳过面板。手动运行：cd \"$DIR\" && $PY delta_key.py"
    fi
fi

printf '\n安装完成。\n'
info "安装目录  $DIR"
info "打开面板  cd \"$DIR\" && $PY delta_key.py"
info "检查环境  cd \"$DIR\" && $PY delta_key.py --doctor"
info "以后更新  重新运行本安装脚本即可，.vault/、config.json、.deps/ 会保留"