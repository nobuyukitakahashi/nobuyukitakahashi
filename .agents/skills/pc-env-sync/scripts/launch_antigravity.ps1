param(
    [ValidateSet("ide", "app", "auto")]
    [string]$Target = "ide",
    [switch]$SkipUpdate,
    [switch]$SkipSync,
    [switch]$ForceSync,
    [switch]$DoctorOnly
)

$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$CandidatePaths = @(
    "$env:LOCALAPPDATA\Programs\nodejs",
    "$env:ProgramFiles\nodejs",
    "$env:APPDATA\npm",
    "$env:LOCALAPPDATA\Programs\Git\cmd",
    "$env:ProgramFiles\Git\cmd",
    "$env:USERPROFILE\.local\bin",
    "$env:USERPROFILE\.gemini\bin",
    "$env:LOCALAPPDATA\agy\bin"
) | Where-Object { $_ -and (Test-Path $_) }
if ($CandidatePaths.Count -gt 0) {
    $env:PATH = ($CandidatePaths -join ";") + ";" + $env:PATH
}

$StateDir = Join-Path $env:LOCALAPPDATA "agy"
if (-not (Test-Path $StateDir)) {
    New-Item -ItemType Directory -Path $StateDir -Force | Out-Null
}
$StampFile = Join-Path $StateDir "last_auto_sync.txt"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$DoctorScript = Join-Path $ScriptDir "env_doctor.js"
$SyncScript = Join-Path $ScriptDir "sync_pc_env.ps1"
$NodeCmd = Get-Command node -ErrorAction SilentlyContinue
$NodeExe = if ($NodeCmd) { $NodeCmd.Source } else { $null }

$NeedSync = $true
$HasLock = $false
if ($NodeExe -and (Test-Path $DoctorScript)) {
    Write-Host "=== [1/4] Preflight Env Doctor (4-Machine Fleet & Diff Check) ==="
    & $NodeExe $DoctorScript check --fetch
    $jsonOut = (& $NodeExe $DoctorScript check --json 2>$null | Out-String)
    try {
        $doc = $jsonOut | ConvertFrom-Json
        if ($doc) {
            $NeedSync = [bool]$doc.needsSync
            $HasLock = [bool]$doc.hasIndexLock
            if ($doc.conflictWarning) {
                Write-Warning "FLEET WARNING: $($doc.conflictWarning)"
            }
        }
    } catch {}
}

if ($DoctorOnly) {
    exit 0
}

if ($HasLock) {
    Write-Warning "Detected .git/index.lock. Skipping auto-sync to protect Git index. Launching Antigravity for recovery."
    $SkipSync = $true
}

if (-not $SkipUpdate) {
    Write-Host "`n=== [2/4] Checking agy CLI updates ==="
    $agyBins = @(
        (Join-Path $env:USERPROFILE ".gemini\bin\agy.exe"),
        (Join-Path $env:LOCALAPPDATA "agy\bin\agy.exe")
    ) | Where-Object { Test-Path $_ }

    foreach ($bin in $agyBins) {
        Write-Host "  Checking: $bin"
        & $bin update 2>&1 | ForEach-Object { Write-Host "  $_" }
    }
}

if (-not $SkipSync) {
    if ($ForceSync -or $NeedSync) {
        Write-Host "`n=== [3/4] Running pc-env-sync (changes detected) ==="
        if (Test-Path $SyncScript) {
            & powershell -NoProfile -ExecutionPolicy Bypass -File $SyncScript
        } else {
            Write-Warning "sync_pc_env.ps1 not found at $SyncScript"
        }
    } else {
        Write-Host "`n=== [3/4] Environment already up to date (fast launch) ==="
    }
}

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($StampFile, (Get-Date).ToString("o"), $utf8NoBom)

if ($NodeExe -and (Test-Path $DoctorScript)) {
    & $NodeExe $DoctorScript record --event launcher_start 2>$null | Out-Null
}

Write-Host "`n=== [4/4] Launching Antigravity ($Target) ==="
$IdeExe = Join-Path $env:LOCALAPPDATA "Programs\Antigravity IDE\Antigravity IDE.exe"
$AppExe = Join-Path $env:LOCALAPPDATA "Programs\antigravity\Antigravity.exe"

$ExeToRun = $null
if ($Target -eq "ide") {
    $ExeToRun = if (Test-Path $IdeExe) { $IdeExe } elseif (Test-Path $AppExe) { $AppExe } else { $null }
} elseif ($Target -eq "app") {
    $ExeToRun = if (Test-Path $AppExe) { $AppExe } elseif (Test-Path $IdeExe) { $IdeExe } else { $null }
} else {
    $ExeToRun = if (Test-Path $IdeExe) { $IdeExe } elseif (Test-Path $AppExe) { $AppExe } else { $null }
}

if (-not $ExeToRun) {
    Write-Error "Antigravity executable not found."
    exit 1
}

Write-Host "  Starting: $ExeToRun"
Start-Process -FilePath $ExeToRun
