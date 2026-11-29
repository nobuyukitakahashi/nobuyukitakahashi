param(
    [int]$CooldownHours = 2,
    [int]$FastPullCooldownSeconds = 60,
    [int]$MediaSyncCooldownSeconds = 600
)

$ErrorActionPreference = "SilentlyContinue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Drain stdin JSON required by Antigravity hook contract
try {
    $null = [Console]::In.ReadToEnd()
} catch {}

$StateDir = Join-Path $env:LOCALAPPDATA "agy"
if (-not (Test-Path $StateDir)) {
    New-Item -ItemType Directory -Path $StateDir -Force | Out-Null
}
$StampFile = Join-Path $StateDir "last_auto_sync.txt"
$FastPullStampFile = Join-Path $StateDir "last_fast_pull.txt"
$MediaStampFile = Join-Path $StateDir "last_media_sync.txt"
$LogFile = Join-Path $StateDir "auto_sync.log"

$NeedFullSync = $true
if (Test-Path $StampFile) {
    try {
        $raw = (Get-Content -Path $StampFile -Raw -Encoding UTF8).Trim()
        $last = [DateTimeOffset]::Parse($raw)
        if (((Get-Date) - $last.LocalDateTime).TotalHours -lt $CooldownHours) {
            $NeedFullSync = $false
        }
    } catch {
        $NeedFullSync = $true
    }
}

$NeedFastPull = $true
if (Test-Path $FastPullStampFile) {
    try {
        $rawFast = (Get-Content -Path $FastPullStampFile -Raw -Encoding UTF8).Trim()
        $lastFast = [DateTimeOffset]::Parse($rawFast)
        if (((Get-Date) - $lastFast.LocalDateTime).TotalSeconds -lt $FastPullCooldownSeconds) {
            $NeedFastPull = $false
        }
    } catch {
        $NeedFastPull = $true
    }
}

$NeedMediaSync = $true
if (Test-Path $MediaStampFile) {
    try {
        $rawMedia = (Get-Content -Path $MediaStampFile -Raw -Encoding UTF8).Trim()
        $lastMedia = [DateTimeOffset]::Parse($rawMedia)
        if (((Get-Date) - $lastMedia.LocalDateTime).TotalSeconds -lt $MediaSyncCooldownSeconds) {
            $NeedMediaSync = $false
        }
    } catch {
        $NeedMediaSync = $true
    }
}

if ($NeedFullSync -or $NeedFastPull -or $NeedMediaSync) {
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $nowIso = (Get-Date).ToString("o")
    if ($NeedFastPull) {
        [System.IO.File]::WriteAllText($FastPullStampFile, $nowIso, $utf8NoBom)
    }
    if ($NeedFullSync) {
        [System.IO.File]::WriteAllText($StampFile, $nowIso, $utf8NoBom)
    }
    if ($NeedMediaSync) {
        [System.IO.File]::WriteAllText($MediaStampFile, $nowIso, $utf8NoBom)
    }

    $ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $SyncScript = Join-Path $ScriptDir "sync_pc_env.ps1"
    $NeedFullFlag = if ($NeedFullSync) { '$true' } else { '$false' }
    $NeedMediaFlag = if ($NeedMediaSync) { '$true' } else { '$false' }

    $workerCmd = @"
`$ErrorActionPreference = 'Continue'
`$candPaths = @(
    "`$env:LOCALAPPDATA\Programs\nodejs",
    "`$env:ProgramFiles\nodejs",
    "`$env:APPDATA\npm",
    "`$env:LOCALAPPDATA\Programs\Git\cmd",
    "`$env:ProgramFiles\Git\cmd",
    "`$env:USERPROFILE\.local\bin",
    "`$env:LOCALAPPDATA\Microsoft\WinGet\Links"
) | Where-Object { `$_ -and (Test-Path `$_) }
if (`$candPaths.Count -gt 0) {
    `$env:PATH = (`$candPaths -join ';') + ';' + `$env:PATH
}
`$runFull = $NeedFullFlag
`$runMedia = $NeedMediaFlag
`$localRepo = @(
    'C:\dev\nobuyukitakahashi',
    'C:\git\nobuyukitakahashi',
    (Join-Path `$env:USERPROFILE 'dev\nobuyukitakahashi'),
    (Join-Path `$env:USERPROFILE 'git\nobuyukitakahashi')
) | Where-Object { Test-Path (Join-Path `$_ '.git') } | Select-Object -First 1

if (`$localRepo -and -not (Test-Path (Join-Path `$localRepo '.git\index.lock'))) {
    Push-Location `$localRepo
    try {
        `$beforeHead = (git rev-parse HEAD 2>`$null)
        git pull --rebase --autostash origin main 2>&1 | Out-Null
        if (`$LASTEXITCODE -ne 0 -and (Test-Path (Join-Path `$localRepo '.git\rebase-merge'))) {
            git rebase --abort 2>&1 | Out-Null
        }
        `$afterHead = (git rev-parse HEAD 2>`$null)
        if (`$beforeHead -and `$afterHead -and (`$beforeHead -ne `$afterHead)) {
            `$agentsDiff = (git diff --name-only `$beforeHead `$afterHead -- .agents 2>`$null)
            if (`$agentsDiff) {
                `$runFull = `$true
            }
        }
    } finally {
        Pop-Location
    }
}

if (`$runFull) {
    Start-Transcript -Path '$LogFile' -Force | Out-Null
    try {
        `$utf8 = New-Object System.Text.UTF8Encoding(`$false)
        [System.IO.File]::WriteAllText('$StampFile', (Get-Date).ToString('o'), `$utf8)
        foreach (`$bin in @("`$env:USERPROFILE\.gemini\bin\agy.exe", "`$env:LOCALAPPDATA\agy\bin\agy.exe")) {
            if (Test-Path `$bin) { & `$bin update 2>&1 | Out-Host }
        }
        if (Test-Path '$SyncScript') {
            & '$SyncScript' -SkipMedia | Out-Host
        }
    } finally {
        Stop-Transcript | Out-Null
    }
}

if (`$runMedia -and `$localRepo) {
    `$mediaScript = Join-Path `$localRepo '.agents\skills\pc-env-sync\scripts\sync_media.js'
    `$nodeCmd = Get-Command node -ErrorAction SilentlyContinue
    if (`$nodeCmd -and (Test-Path `$mediaScript)) {
        & `$nodeCmd.Source `$mediaScript sync --workspace `$localRepo 2>&1 | Out-Null
    }
}
"@
    $encoded = [Convert]::ToBase64String([System.Text.Encoding]::Unicode.GetBytes($workerCmd))
    Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", $encoded -WindowStyle Hidden | Out-Null
}

# Return valid empty hook JSON immediately without blocking session startup
Write-Output "{}"
