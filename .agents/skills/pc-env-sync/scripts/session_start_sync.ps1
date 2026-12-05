param(
    [int]$DebounceSeconds = 120,
    [int]$FetchIntervalMinutes = 30,
    [switch]$LogonMode
)

$ErrorActionPreference = "SilentlyContinue"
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

if (-not $LogonMode) {
    # Drain stdin JSON required by Antigravity hook contract
    try {
        $null = [Console]::In.ReadToEnd()
    } catch {}
}

$StateDir = Join-Path $env:LOCALAPPDATA "agy"
if (-not (Test-Path $StateDir)) {
    New-Item -ItemType Directory -Path $StateDir -Force | Out-Null
}
$StampFile = Join-Path $StateDir "last_auto_sync.txt"
$FetchStampFile = Join-Path $StateDir "last_fetch_check.txt"
$LogFile = if ($LogonMode) { Join-Path $StateDir "logon_sync.log" } else { Join-Path $StateDir "auto_sync.log" }
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SyncScript = Join-Path $ScriptDir "sync_pc_env.ps1"
$DoctorScript = Join-Path $ScriptDir "env_doctor.js"
$NodeCmd = Get-Command node -ErrorAction SilentlyContinue
$NodeExe = if ($NodeCmd) { $NodeCmd.Source } else { $null }
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

# OS Logon Mode: wait briefly for Google Drive mount, fetch remote Git state, and sync synchronously if needed
if ($LogonMode) {
    Start-Transcript -Path $LogFile -Force | Out-Null
    try {
        if ($NodeExe -and (Test-Path $DoctorScript)) {
            $doc = $null
            for ($attempt = 0; $attempt -lt 6; $attempt++) {
                $raw = (& $NodeExe $DoctorScript check --fetch --json 2>$null | Out-String)
                try { $doc = $raw | ConvertFrom-Json } catch { $doc = $null }
                if ($doc -and $doc.workspaceRoot) { break }
                Start-Sleep -Seconds 5
            }
            if ($doc -and $doc.needsSync -and (-not $doc.hasIndexLock) -and (Test-Path $SyncScript)) {
                Write-Host "Logon auto-sync triggered: $($doc.syncReasons -join ', ')"
                & $SyncScript | Out-Host
                [System.IO.File]::WriteAllText($StampFile, (Get-Date).ToString("o"), $utf8NoBom)
            } else {
                Write-Host "Logon env check: already up to date (or lock present)."
            }
            [System.IO.File]::WriteAllText($FetchStampFile, (Get-Date).ToString("o"), $utf8NoBom)
        }
    } finally {
        Stop-Transcript | Out-Null
    }
    exit 0
}

# SessionStart Hook Mode: fast diff-based smart sync + inline notice
$NeedBgSync = $false
$NeedBgFetch = $false
$DoctorObj = $null

if ($NodeExe -and (Test-Path $DoctorScript)) {
    $rawJson = (& $NodeExe $DoctorScript check --json 2>$null | Out-String)
    try { $DoctorObj = $rawJson | ConvertFrom-Json } catch { $DoctorObj = $null }
    if ($DoctorObj -and $DoctorObj.needsSync -and (-not $DoctorObj.hasIndexLock)) {
        $NeedBgSync = $true
    }
}

# Short debounce guard (120s) to avoid overlapping sync processes when opening multiple chats rapidly
if ($NeedBgSync -and (Test-Path $StampFile)) {
    try {
        $lastSync = [DateTimeOffset]::Parse((Get-Content -Path $StampFile -Raw -Encoding UTF8).Trim())
        if (((Get-Date) - $lastSync.LocalDateTime).TotalSeconds -lt $DebounceSeconds) {
            $NeedBgSync = $false
        }
    } catch {}
}

# If local diff is clean, check if periodic background git fetch is due (default every 30 min)
if (-not $NeedBgSync) {
    $NeedBgFetch = $true
    if (Test-Path $FetchStampFile) {
        try {
            $lastFetch = [DateTimeOffset]::Parse((Get-Content -Path $FetchStampFile -Raw -Encoding UTF8).Trim())
            if (((Get-Date) - $lastFetch.LocalDateTime).TotalMinutes -lt $FetchIntervalMinutes) {
                $NeedBgFetch = $false
            }
        } catch {}
    }
}

$BgSyncTriggered = $false
if ($NeedBgSync) {
    [System.IO.File]::WriteAllText($StampFile, (Get-Date).ToString("o"), $utf8NoBom)
    [System.IO.File]::WriteAllText($FetchStampFile, (Get-Date).ToString("o"), $utf8NoBom)
    $workerCmd = @"
`$ErrorActionPreference = 'Continue'
Start-Transcript -Path '$LogFile' -Force | Out-Null
try {
    foreach (`$bin in @("`$env:USERPROFILE\.gemini\bin\agy.exe", "`$env:LOCALAPPDATA\agy\bin\agy.exe")) {
        if (Test-Path `$bin) { & `$bin update 2>&1 | Out-Host }
    }
    if (Test-Path '$SyncScript') {
        & '$SyncScript' | Out-Host
    }
} finally {
    Stop-Transcript | Out-Null
}
"@
    $encoded = [Convert]::ToBase64String([System.Text.Encoding]::Unicode.GetBytes($workerCmd))
    Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", $encoded -WindowStyle Hidden | Out-Null
    $BgSyncTriggered = $true
} elseif ($NeedBgFetch -and $NodeExe -and (Test-Path $DoctorScript)) {
    [System.IO.File]::WriteAllText($FetchStampFile, (Get-Date).ToString("o"), $utf8NoBom)
    $fetchWorker = @"
`$ErrorActionPreference = 'Continue'
`$raw = (& '$NodeExe' '$DoctorScript' check --fetch --json 2>`$null | Out-String)
try { `$d = `$raw | ConvertFrom-Json } catch { `$d = `$null }
if (`$d -and `$d.needsSync -and (-not `$d.hasIndexLock) -and (Test-Path '$SyncScript')) {
    Start-Transcript -Path '$LogFile' -Force | Out-Null
    try { & '$SyncScript' | Out-Host } finally { Stop-Transcript | Out-Null }
}
"@
    $encodedFetch = [Convert]::ToBase64String([System.Text.Encoding]::Unicode.GetBytes($fetchWorker))
    Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", $encodedFetch -WindowStyle Hidden | Out-Null
}

# Emit official SessionStart hook JSON BEFORE overwriting active_machine.json so conflictWarning is preserved
if ($NodeExe -and (Test-Path $DoctorScript)) {
    $hookArgs = @($DoctorScript, "hook-json")
    if ($BgSyncTriggered) { $hookArgs += "--bg-sync-triggered" }
    $hookJson = (& $NodeExe @hookArgs 2>$null | Out-String).Trim()
    & $NodeExe $DoctorScript record --event start 2>$null | Out-Null
    if ($hookJson -and $hookJson.StartsWith("{")) {
        Write-Output $hookJson
        exit 0
    }
}

Write-Output "{}"
