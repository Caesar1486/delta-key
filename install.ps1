$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$Repo = "Caesar1486/delta-key"
$RawBase = "https://raw.githubusercontent.com/$Repo/main"
$RelBase = "https://github.com/$Repo/releases/latest/download"
$MirrorTagFallback = "v4.0.0"
$MirrorHosts = @("fastly.jsdelivr.net", "testingcf.jsdelivr.net", "gcore.jsdelivr.net", "cdn.jsdelivr.net")
$MirrorBases = @()
$Files = @("delta_key.py", "delta_core.dat")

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
        & $Exe @Pre -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { return $true }
    } catch { }
    return $false
}

function Find-Python {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($flag in @("-3.13", "-3.12", "-3.11", "-3.10", "-3.14", "-3")) {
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
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\python.exe"),
        (Join-Path $env:ProgramFiles "Python312\python.exe"),
        (Join-Path $env:ProgramFiles "Python313\python.exe")
    )
    foreach ($exe in $extra) {
        if ($exe -and (Test-Path $exe) -and (Test-Python -Exe $exe)) { return @{ Exe = $exe; Pre = @() } }
    }
    return $null
}

Write-Step "检查环境"
$found = Find-Python
if (-not $found) {
    Write-Info "没找到 Python 3.10+，尝试自动安装 …"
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
    Stop-Install "缺少 Python 3.10+。请到 https://www.python.org/downloads/windows/ 安装（勾选 Add python.exe to PATH），然后重新运行本脚本。"
    return
}
$PyExe = $found.Exe
$PyPre = @($found.Pre)
$PyVer = & $PyExe @PyPre -c "import platform; print(platform.python_version())"
Write-Ok "Python $PyVer（$PyExe $($PyPre -join ' ')）"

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
$PreferredBase = ""
foreach ($f in $Files) {
    $dest = Join-Path $Dir $f
    $tmp = "$dest.download"
    $got = $false
    $bases = @()
    if ($PreferredBase) { $bases += $PreferredBase }
    foreach ($mb in $MirrorBases) { if ($mb -ne $PreferredBase) { $bases += $mb } }
    if (-not $GithubBroken) { $bases += @($RelBase, $RawBase) }
    foreach ($base in $bases) {
        Write-Host "  正在下载 $f …"
        try {
            Invoke-WebRequest -Uri "$base/$f" -OutFile $tmp -UseBasicParsing -TimeoutSec 30
            if ((Test-Path $tmp) -and ((Get-Item $tmp).Length -gt 0)) {
                if ($base -like "*jsdelivr.net*") { $PreferredBase = $base }
                Move-Item -Force $tmp $dest
                $got = $true
                break
            }
        } catch {
            if (-not $GithubBroken -and (($base -eq $RelBase) -or ($base -eq $RawBase))) {
                if ($base -eq $RawBase) { $GithubBroken = $true }
            }
        }
    }
    if (-not $got) {
        Remove-Item -Force -ErrorAction SilentlyContinue $tmp
        Stop-Install "下载失败：$f（检查网络能否访问 github.com 或任一 jsDelivr 镜像）"
        return
    }
    Write-Ok "$f（已下载完）"
}

$loaderText = Get-Content -Raw -Path (Join-Path $Dir "delta_key.py")
if ($loaderText -notmatch "delta-key") {
    Stop-Install "下载到的 delta_key.py 不完整，请重试。"
    return
}
try {
    $stream = [System.IO.File]::OpenRead((Join-Path $Dir "delta_core.dat"))
    $buf = New-Object byte[] 4
    [void]$stream.Read($buf, 0, 4)
    $stream.Close()
    $magic = [System.Text.Encoding]::ASCII.GetString($buf)
} catch { $magic = "" }
if ($magic -ne "DK50") {
    Stop-Install "下载到的 delta_core.dat 不完整，请重试。"
    return
}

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