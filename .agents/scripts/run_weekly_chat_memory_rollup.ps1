<#
.SYNOPSIS
Weekly AGY Chat Memory Rollup launcher for Windows Task Scheduler.
Pure ASCII only for Windows PowerShell 5.1 UTF-8 (no BOM) compatibility.
- Computes only the immediately preceding completed ISO week (Mon-Sun).
- Never passes --allow-partial to chat_memory_rollup.py.
- Skips weeks starting before -MinPeriodStart (default 2026-12-21 = 2026-W52+)
  so the partial trial push of 2026-W51 never causes recurring conflict errors.
#>
[CmdletBinding()]
param(
    [string]$NotebookId = "notebooks/b99f3886-b878-49b9-af70-bff1c1afa7a5",
    [string]$MinPeriodStart = "2026-12-21",
    [string]$ReferenceDate = "",
    [string]$RepoRoot = "",
    [string]$OutputDir = "",
    [int]$WaitMountSeconds = 30,
    [switch]$DryRun,
    [switch]$Strict
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

$StateDir = Join-Path $env:USERPROFILE ".local\state\chat_memory_rollup"
$LogFile = Join-Path $StateDir "weekly_rollup.log"
$LockFile = Join-Path $StateDir "weekly.lock"

function Ensure-StateDir {
    if (-not (Test-Path $StateDir)) {
        New-Item -ItemType Directory -Path $StateDir -Force | Out-Null
    }
}

function Write-RollupLog {
    param([string]$Level, [string]$Message)
    Ensure-StateDir
    $ts = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssK")
    $line = "[$ts] [$Level] $Message`n"
    [System.IO.File]::AppendAllText($LogFile, $line, $Utf8NoBom)
}

function Test-RollupRepo {
    param([string]$Candidate)
    if ([string]::IsNullOrWhiteSpace($Candidate)) { return $false }
    if (-not (Test-Path $Candidate)) { return $false }
    return (Test-Path (Join-Path $Candidate ".agents\scripts\chat_memory_rollup.py"))
}

function Resolve-RepoRootPath {
    param([string]$Explicit)
    if (Test-RollupRepo $Explicit) { return (Resolve-Path $Explicit).Path }
    if (Test-RollupRepo $env:AGY_REPO_ROOT) { return (Resolve-Path $env:AGY_REPO_ROOT).Path }

    # Check script parent when invoked directly inside repo
    if ($PSScriptRoot) {
        $rel = Join-Path $PSScriptRoot "..\.."
        if (Test-RollupRepo $rel) { return (Resolve-Path $rel).Path }
    }

    # Scan ready drives for <drive>\git\nobuyukitakahashi or <drive>\<subdir>\git\nobuyukitakahashi
    $drives = [System.IO.DriveInfo]::GetDrives() | Where-Object {
        $_.IsReady -and $_.DriveType -in @("Fixed", "Network", "Removable")
    }
    foreach ($drv in $drives) {
        $root = $drv.RootDirectory.FullName
        foreach ($direct in @((Join-Path $root "git\nobuyukitakahashi"), (Join-Path $root "nobuyukitakahashi"))) {
            if (Test-RollupRepo $direct) { return (Resolve-Path $direct).Path }
        }
        $subDirs = Get-ChildItem -Path $root -Directory -ErrorAction SilentlyContinue
        foreach ($sd in $subDirs) {
            foreach ($nested in @((Join-Path $sd.FullName "git\nobuyukitakahashi"), (Join-Path $sd.FullName "nobuyukitakahashi"))) {
                if (Test-RollupRepo $nested) { return (Resolve-Path $nested).Path }
            }
        }
    }

    $homeRepo = Join-Path $env:USERPROFILE "git\nobuyukitakahashi"
    if (Test-RollupRepo $homeRepo) { return (Resolve-Path $homeRepo).Path }
    return ""
}

function Resolve-Executable {
    param([string]$Name, [string[]]$Fallbacks)
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -and (Test-Path $cmd.Source)) {
        return $cmd.Source
    }
    foreach ($fb in $Fallbacks) {
        if ($fb -and (Test-Path $fb)) {
            return $fb
        }
    }
    return ""
}

function Get-CompletedWeekRange {
    param([datetime]$RefDate)
    $dow = [int]$RefDate.DayOfWeek
    $daysSinceMonday = if ($dow -eq 0) { 6 } else { $dow - 1 }
    $currentMonday = $RefDate.Date.AddDays(-$daysSinceMonday)
    $prevMonday = $currentMonday.AddDays(-7)
    $prevSunday = $currentMonday.AddDays(-1)
    return [pscustomobject]@{
        Since = $prevMonday
        Until = $prevSunday
    }
}

Ensure-StateDir

$ExtraPaths = @(
    "$env:LOCALAPPDATA\Programs\Python\Python313",
    "$env:LOCALAPPDATA\Programs\Python\Python312",
    "$env:LOCALAPPDATA\Programs\Python\Python311",
    "$env:ProgramFiles\nodejs",
    "$env:LOCALAPPDATA\Programs\nodejs",
    "$env:APPDATA\npm",
    "$env:USERPROFILE\.local\bin"
) | Where-Object { $_ -and (Test-Path $_) }
if ($ExtraPaths.Count -gt 0) {
    $env:PATH = ($ExtraPaths -join ";") + ";" + $env:PATH
}

$lockStream = $null
$lockOwned = $false
try {
    try {
        $lockStream = [System.IO.File]::Open(
            $LockFile,
            [System.IO.FileMode]::OpenOrCreate,
            [System.IO.FileAccess]::ReadWrite,
            [System.IO.FileShare]::None
        )
        $lockOwned = $true
    } catch {
        $msg = "Another instance holds lock: $LockFile"
        Write-RollupLog "WARN" $msg
        Write-Output (@{ ok = $true; skipped = $true; reason = $msg } | ConvertTo-Json -Compress)
        exit 0
    }

    $refDt = if ([string]::IsNullOrWhiteSpace($ReferenceDate)) {
        (Get-Date).Date
    } else {
        [datetime]::ParseExact($ReferenceDate, "yyyy-MM-dd", [System.Globalization.CultureInfo]::InvariantCulture).Date
    }
    $minDt = [datetime]::ParseExact($MinPeriodStart, "yyyy-MM-dd", [System.Globalization.CultureInfo]::InvariantCulture).Date
    $week = Get-CompletedWeekRange -RefDate $refDt
    $sinceStr = $week.Since.ToString("yyyy-MM-dd")
    $untilStr = $week.Until.ToString("yyyy-MM-dd")
    $modeStr = if ($DryRun) { "dry-run" } else { "push" }

    Write-RollupLog "INFO" "Start mode=$modeStr ref=$($refDt.ToString('yyyy-MM-dd')) range=$sinceStr..$untilStr min=$MinPeriodStart notebook=$NotebookId"

    if ($week.Since -lt $minDt) {
        $res = [ordered]@{
            ok = $true
            mode = $modeStr
            skipped = $true
            reason = "completed week $sinceStr..$untilStr starts before MinPeriodStart $MinPeriodStart"
            since = $sinceStr
            until = $untilStr
        }
        Write-RollupLog "INFO" "SKIP: $($res.reason)"
        Write-Output ($res | ConvertTo-Json -Compress)
        exit 0
    }

    $pythonExe = Resolve-Executable -Name "python" -Fallbacks @(
        "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe"
    )
    if (-not $pythonExe) {
        throw "python.exe not found"
    }

    $nodeExe = Resolve-Executable -Name "node" -Fallbacks @(
        "$env:ProgramFiles\nodejs\node.exe",
        "$env:LOCALAPPDATA\Programs\nodejs\node.exe"
    )
    if (-not $DryRun -and -not $nodeExe) {
        throw "node.exe not found (required for --push via cli.js)"
    }

    $resolvedRepo = ""
    $deadline = (Get-Date).AddSeconds([Math]::Max(0, $WaitMountSeconds))
    do {
        $resolvedRepo = Resolve-RepoRootPath -Explicit $RepoRoot
        if ($resolvedRepo) { break }
        if ((Get-Date) -ge $deadline) { break }
        Start-Sleep -Seconds 3
    } while ($true)

    if (-not $resolvedRepo) {
        throw "Repository root with .agents\scripts\chat_memory_rollup.py not found"
    }

    $rollupScript = Join-Path $resolvedRepo ".agents\scripts\chat_memory_rollup.py"
    $env:AGY_REPO_ROOT = $resolvedRepo

    $pyArgs = New-Object System.Collections.Generic.List[string]
    $pyArgs.Add($rollupScript)
    $pyArgs.Add("--granularity")
    $pyArgs.Add("weekly")
    $pyArgs.Add("--since")
    $pyArgs.Add($sinceStr)
    $pyArgs.Add("--until")
    $pyArgs.Add($untilStr)
    if (-not [string]::IsNullOrWhiteSpace($OutputDir)) {
        $pyArgs.Add("--output-dir")
        $pyArgs.Add($OutputDir)
    }
    if ($DryRun) {
        $pyArgs.Add("--dry-run")
    } else {
        if ([string]::IsNullOrWhiteSpace($NotebookId)) {
            throw "-NotebookId is required when not using -DryRun"
        }
        $pyArgs.Add("--push")
        $pyArgs.Add("--notebook")
        $pyArgs.Add($NotebookId)
    }
    if ($Strict) {
        $pyArgs.Add("--strict")
    }

    $env:PYTHONUTF8 = "1"
    $env:PYTHONIOENCODING = "utf-8"

    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $pythonExe
    $psi.Arguments = ($pyArgs | ForEach-Object {
        if ($_ -match '[\s"]') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ }
    }) -join " "
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = $Utf8NoBom
    $psi.StandardErrorEncoding = $Utf8NoBom
    $psi.CreateNoWindow = $true

    $proc = New-Object System.Diagnostics.Process
    $proc.StartInfo = $psi
    [void]$proc.Start()
    $stdout = $proc.StandardOutput.ReadToEnd()
    $stderr = $proc.StandardError.ReadToEnd()
    $proc.WaitForExit()
    $exitCode = $proc.ExitCode

    if ($stdout) { Write-RollupLog "INFO" ("STDOUT: " + ($stdout.Trim() -replace "\r?\n", " ")) }
    if ($stderr) { Write-RollupLog "WARN" ("STDERR: " + ($stderr.Trim() -replace "\r?\n", " ")) }
    Write-RollupLog "INFO" "End exitCode=$exitCode"

    if ($stdout) { Write-Output $stdout.Trim() }
    if ($stderr) { Write-Error $stderr.Trim() -ErrorAction Continue }
    exit $exitCode
} catch {
    $errMsg = $_.Exception.Message
    Write-RollupLog "ERROR" $errMsg
    Write-Output (@{ ok = $false; error = $errMsg } | ConvertTo-Json -Compress)
    exit 1
} finally {
    if ($null -ne $lockStream) {
        $lockStream.Dispose()
        $lockStream = $null
    }
    if ($lockOwned -and (Test-Path $LockFile)) {
        Remove-Item -Path $LockFile -Force -ErrorAction SilentlyContinue
    }
}
