$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$Repo = "Caesar1486/delta-key"
$RawBase = "https://raw.githubusercontent.com/$Repo/main"
$RelBase = "https://github.com/$Repo/releases/latest/download"
$MirrorTagFallback = "v4.1.6"
$MirrorHosts = @("fastly.jsdelivr.net", "testingcf.jsdelivr.net", "gcore.jsdelivr.net", "cdn.jsdelivr.net")
$MirrorBases = @()
$LoaderFile = "delta_key.py"

if ($env:DELTA_KEY_DIR) { $Dir = $env:DELTA_KEY_DIR } else { $Dir = Join-Path $HOME "delta-key" }
$NoRun = ($env:DELTA_KEY_NO_RUN -eq "1")

function Write-Step([string]$Msg) { Write-Host ""; Write-Host "▸ $Msg" -ForegroundColor Cyan }
function Write-Ok([string]$Msg) { Write-Host "  ✓ $Msg" -ForegroundColor Green }
function Write-Info([string]$Msg) { Write-Host "  $Msg" }
function Write-Warn([string]$Msg) { Write-Host "  ! $Msg" -ForegroundColor Yellow }
function Stop-Install([string]$Msg) { Write-Host ""; Write-Host "✗ $Msg" -ForegroundColor Red; return }

function Test-Python {
    param([string]$Exe, [string[]]$Pre = @())
    try {
        & $Exe @Pre -c "import sys; raise SystemExit(0 if (3, 10) <= sys.version_info[:2] <= (3, 14) and sys.maxsize > 2**32 else 1)" 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { return $true }
    } catch { }
    return $false
}

function Find-Python {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($flag in @("-3.13", "-3.12", "-3.11", "-3.14", "-3.10", "-3")) {
            if (Test-Python -Exe "py" -Pre @($flag)) { return @{ Exe = "py"; Pre = @($flag) } }
        }
    }
    if ((Get-Command python -ErrorAction SilentlyContinue) -and (Test-Python -Exe "python")) {
        return @{ Exe = "python"; Pre = @() }
    }
    if ((Get-Command python3 -ErrorAction SilentlyContinue) -and (Test-Python -Exe "python3")) {
        return @{ Exe = "python3"; Pre = @() }
    }
    $extra = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python314\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python310\python.exe"),
        (Join-Path $env:ProgramFiles "Python313\python.exe"),
        (Join-Path $env:ProgramFiles "Python312\python.exe")
    )
    foreach ($exe in $extra) {
        if ($exe -and (Test-Path $exe) -and (Test-Python -Exe $exe)) { return @{ Exe = $exe; Pre = @() } }
    }
    return $null
}

Write-Step "检查环境"
$found = Find-Python
if (-not $found) {
    Write-Info "没找到 64 位 Python 3.10–3.14，尝试自动安装 …"
    $installed = $false
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        try {
            winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements | Out-Null
            $installed = $true
        } catch { }
    } elseif (Get-Command choco -ErrorAction SilentlyContinue) {
        try {
            choco install -y python312 | Out-Null
            $installed = $true
        } catch { }
    }
    if ($installed) {
        $machine = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
        $user = [System.Environment]::GetEnvironmentVariable("Path", "User")
        $env:Path = "$machine;$user"
        $found = Find-Python
    }
}
if (-not $found) {
    Stop-Install "缺少 64 位 Python 3.10–3.14。请到 https://www.python.org/downloads/windows/ 安装（勾选 Add python.exe to PATH），然后重新运行本脚本。"
    return
}
$PyExe = $found.Exe
$PyPre = @($found.Pre)
$PyVer = (& $PyExe @PyPre -c "import platform; print(platform.python_version())").Trim()
$PyTag = (& $PyExe @PyPre -c "import sys; print('%d%d' % sys.version_info[:2])").Trim()
$Machine = (& $PyExe @PyPre -c "import platform; print(platform.machine().lower())").Trim()
if ($Machine -notin @("amd64", "x86_64")) {
    Stop-Install "Windows 仅支持 64 位 x64 Python；ARM64 环境没有官方 Camoufox 浏览器包。"
    return
}
$PlatKey = "windows_x64"
$CoreName = "delta_core_${PlatKey}_py${PyTag}.zip"
$CoreRel = "core/$PlatKey/py$PyTag.zip"
Write-Ok "Python $PyVer（$PyExe $($PyPre -join ' ')）"
Write-Info "运行时：$PlatKey / py$PyTag"

$MirrorTag = $MirrorTagFallback
try {
    $meta = Invoke-RestMethod -Uri "https://data.jsdelivr.com/v1/packages/gh/$Repo" -TimeoutSec 8
    $vers = @($meta.versions | ForEach-Object { [string]$_.version })
    $vers += $MirrorTagFallback.TrimStart("v")
    $vers = @($vers | Where-Object { $_ -match '^\d+\.\d+\.\d+$' })
    if ($vers.Count -gt 0) {
        $latest = $vers | Sort-Object { [version]$_ } | Select-Object -Last 1
        $MirrorTag = "v$latest"
    }
} catch { }
foreach ($host in $MirrorHosts) {
    $MirrorBases += "https://$host/gh/$Repo@$MirrorTag"
}
Write-Info "镜像版本：$MirrorTag"

Write-Step "下载程序到 $Dir"
New-Item -ItemType Directory -Force -Path $Dir | Out-Null
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch { }
$GithubBroken = $false
$Targets = @(
    @{ Rel = $LoaderFile; Name = $LoaderFile; Dest = (Join-Path $Dir $LoaderFile); Label = $LoaderFile },
    @{ Rel = $CoreRel; Name = $CoreName; Dest = (Join-Path $Dir ".core.zip"); Label = $CoreName }
)
foreach ($t in $Targets) {
    $dest = $t.Dest
    $tmp = "$dest.download"
    $got = $false
    $urls = @()
    foreach ($mb in $MirrorBases) { $urls += "$mb/$($t.Rel)" }
    if (-not $GithubBroken) {
        $urls += "$RelBase/$($t.Name)"
        $urls += "$RawBase/$($t.Rel)"
    }
    foreach ($url in $urls) {
        Write-Host "  正在下载 $($t.Label) …"
        try {
            Invoke-WebRequest -Uri $url -OutFile $tmp -UseBasicParsing -TimeoutSec 60
            if ((Test-Path $tmp) -and ((Get-Item $tmp).Length -gt 0)) {
                Move-Item -Force $tmp $dest
                $got = $true
                break
            }
        } catch {
            if (-not $GithubBroken -and ($url -eq "$RawBase/$($t.Rel)")) {
                $GithubBroken = $true
            }
        }
    }
    if (-not $got) {
        Remove-Item -Force -ErrorAction SilentlyContinue $tmp
        Stop-Install "下载失败：$($t.Label)（检查网络能否访问 github.com 或任一 jsDelivr 镜像）"
        return
    }
    Write-Ok "$($t.Label)（已下载完）"
}

$loaderText = Get-Content -Raw -Path (Join-Path $Dir $LoaderFile)
if ($loaderText -notmatch "delta-key") {
    Stop-Install "下载到的 delta_key.py 不完整，请重试。"
    return
}

$TargetCore = Join-Path $Dir "core\$PlatKey\py$PyTag"
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $TargetCore
New-Item -ItemType Directory -Force -Path $TargetCore | Out-Null
$ZipPath = Join-Path $Dir ".core.zip"
$ExtractCode = "import sys, zipfile`nz = zipfile.ZipFile(sys.argv[1])`nif z.testzip() is not None: raise SystemExit(1)`nfor n in z.namelist():`n    if n.startswith('/') or '..' in n.split('/'): raise SystemExit(2)`nz.extractall(sys.argv[2])"
& $PyExe @PyPre -c $ExtractCode $ZipPath $TargetCore
if ($LASTEXITCODE -ne 0 -or -not (Test-Path (Join-Path $TargetCore "manifest.json"))) {
    Remove-Item -Force -ErrorAction SilentlyContinue $ZipPath
    Stop-Install "核心运行时解压失败，请重试。"
    return
}
Remove-Item -Force -ErrorAction SilentlyContinue $ZipPath
Write-Ok "核心运行时 core/$PlatKey/py$PyTag"

Set-Location $Dir

Write-Step "安装运行环境"
& $PyExe @PyPre "delta_key.py" --setup
if ($LASTEXITCODE -ne 0) {
    Stop-Install "环境安装没通过，按上面的提示处理后重跑本脚本。"
    return
}

if (-not $NoRun) {
    Write-Step "启动面板"
    & $PyExe @PyPre "delta_key.py"
    if ($LASTEXITCODE -ne 0) {
        Write-Warn "面板没正常启动，可手动运行：cd `"$Dir`"; $PyExe $($PyPre -join ' ') delta_key.py"
    }
}

Write-Host ""
Write-Host "安装完成。"
Write-Info "安装目录  $Dir"
Write-Info "打开面板  cd `"$Dir`"; $PyExe $($PyPre -join ' ') delta_key.py"
Write-Info "检查环境  cd `"$Dir`"; $PyExe $($PyPre -join ' ') delta_key.py --doctor"
Write-Info "以后更新  重新运行本安装脚本即可，.vault/、config.json、.deps/ 会保留"