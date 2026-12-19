param(
    [string]$WorkspaceRoot = "",
    [string]$Message = "",
    [switch]$PauseOnExit,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$CandidatePaths = @(
    "$env:LOCALAPPDATA\Programs\nodejs",
    "$env:ProgramFiles\nodejs",
    "$env:APPDATA\npm",
    "$env:LOCALAPPDATA\Programs\Git\cmd",
    "$env:ProgramFiles\Git\cmd",
    "$env:USERPROFILE\.local\bin"
) | Where-Object { $_ -and (Test-Path $_) }
if ($CandidatePaths.Count -gt 0) {
    $env:PATH = ($CandidatePaths -join ";") + ";" + $env:PATH
}

function Test-AgyWorkspace {
    param([string]$PathToCheck)
    if ([string]::IsNullOrWhiteSpace($PathToCheck)) { return $false }
    if (-not (Test-Path $PathToCheck)) { return $false }
    return (Test-Path (Join-Path $PathToCheck ".agents\skills\pc-env-sync\SKILL.md"))
}

function Resolve-WorkspaceRoot {
    param([string]$ExplicitPath, [string]$ScriptDirectory)
    if ($ExplicitPath -and (Test-AgyWorkspace $ExplicitPath)) { return (Resolve-Path $ExplicitPath).Path }
    if ($env:AGY_WORKSPACE_ROOT -and (Test-AgyWorkspace $env:AGY_WORKSPACE_ROOT)) { return (Resolve-Path $env:AGY_WORKSPACE_ROOT).Path }

    $scriptCandidate = Join-Path $ScriptDirectory "..\..\..\.."
    if (Test-Path $scriptCandidate) {
        $resolved = (Resolve-Path $scriptCandidate).Path
        if ((Test-AgyWorkspace $resolved) -and (Test-Path (Join-Path $resolved ".git"))) { return $resolved }
    }

    $cur = (Get-Location).Path
    while ($cur) {
        if ((Test-AgyWorkspace $cur) -and (Test-Path (Join-Path $cur ".git"))) { return (Resolve-Path $cur).Path }
        $parent = Split-Path -Parent $cur
        if (-not $parent -or $parent -eq $cur) { break }
        $cur = $parent
    }

    foreach ($cfg in @(
        (Join-Path $env:USERPROFILE ".gemini\antigravity\mcp_config.json"),
        (Join-Path $env:USERPROFILE ".gemini\config\mcp_config.json")
    )) {
        if (Test-Path $cfg) {
            try {
                $cfgJson = Get-Content -Path $cfg -Raw -Encoding UTF8 | ConvertFrom-Json
                if ($cfgJson -and $cfgJson.mcpServers) {
                    foreach ($prop in $cfgJson.mcpServers.PSObject.Properties) {
                        foreach ($a in @($prop.Value.args)) {
                            if ($a -is [string] -and $a -match '^(.+?)[\\/]\.agents[\\/]mcp[\\/]') {
                                $extracted = $Matches[1]
                                if ((Test-AgyWorkspace $extracted) -and (Test-Path (Join-Path $extracted ".git"))) {
                                    return (Resolve-Path $extracted).Path
                                }
                            }
                        }
                    }
                }
            } catch {}
        }
    }

    throw "Could not detect nobuyukitakahashi workspace. Pass -WorkspaceRoot <path>."
}

function Test-ValidJsonFile {
    param([string]$Path, [string[]]$AnyRequiredKeys = @())
    if (-not (Test-Path $Path)) { return $false }
    try {
        $raw = Get-Content -Path $Path -Raw -Encoding UTF8
        if ([string]::IsNullOrWhiteSpace($raw)) { return $false }
        $obj = $raw | ConvertFrom-Json
        if (-not $obj) { return $false }
        if ($AnyRequiredKeys.Count -gt 0) {
            $props = @($obj.PSObject.Properties.Name)
            foreach ($k in $AnyRequiredKeys) {
                if ($props -contains $k -and $obj.$k) { return $true }
            }
            return $false
        }
        return $true
    } catch {
        return $false
    }
}

function Copy-FileAtomic {
    param([string]$Source, [string]$Destination)
    $dir = Split-Path -Parent $Destination
    if ($dir -and -not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    $tmp = "$Destination.$PID.tmp"
    Copy-Item -Path $Source -Destination $tmp -Force
    Move-Item -Path $tmp -Destination $Destination -Force
}

$exitCode = 0
try {
    $ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $WorkspaceRoot = Resolve-WorkspaceRoot -ExplicitPath $WorkspaceRoot -ScriptDirectory $ScriptDir
    $DriveRoot = Split-Path -Parent (Split-Path -Parent $WorkspaceRoot)

    Write-Host "============================================================"
    Write-Host "  Antigravity End-of-Session Sync (finish_sync)"
    Write-Host "============================================================"
    Write-Host "  Workspace : $WorkspaceRoot"
    Write-Host "  DriveRoot : $DriveRoot"
    if ($DryRun) { Write-Host "  Mode      : DRY-RUN" }

    # 1. Git index safety gate
    Write-Host "`n=== [1/3] Git Index & Secret Safety Check ==="
    $gitLock = Join-Path $WorkspaceRoot ".git\index.lock"
    if (Test-Path $gitLock) {
        throw "ABORT: Stale/active .git\index.lock detected. Do NOT commit. Recover with: Remove-Item '$gitLock' -Force; git -C '$WorkspaceRoot' reset"
    }

    $doctorJs = Join-Path $ScriptDir "env_doctor.js"
    if ((Get-Command node -ErrorAction SilentlyContinue) -and (Test-Path $doctorJs)) {
        $healArgs = @($doctorJs, "heal-git", "--workspace", $WorkspaceRoot)
        if ($DryRun) { $healArgs += "--dry-run" }
        $ErrorActionPreference = "Continue"
        & node @healArgs 2>&1 | ForEach-Object { Write-Host $_ }
        $healExit = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
        if ($healExit -ne 0) {
            throw "ABORT: Git repository health check / auto-heal failed. Resolve warnings before committing."
        }
    }

    $statusErrFile = [System.IO.Path]::GetTempFileName()
    try {
        $ErrorActionPreference = "Continue"
        $rawStatus = @(git -C $WorkspaceRoot status --porcelain -uall 2> $statusErrFile)
        $statusExit = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
        $statusErrText = (Get-Content -Path $statusErrFile -Raw -ErrorAction SilentlyContinue)
    } finally {
        Remove-Item -Path $statusErrFile -Force -ErrorAction SilentlyContinue
    }
    if ($statusExit -ne 0) {
        $errText = if ($statusErrText) { $statusErrText.Trim() } else { ($rawStatus -join "`n").Trim() }
        throw "ABORT: git status failed ($errText). Do NOT commit. Recover with: Remove-Item '$WorkspaceRoot\.git\index' -Force; git -C '$WorkspaceRoot' reset"
    }
    $statusLines = @($rawStatus | Where-Object { $_ -is [string] -and $_.Length -ge 3 })

    # Guard against catastrophic index loss using HEAD tree count as denominator
    $ErrorActionPreference = "Continue"
    $headCount = @(git -C $WorkspaceRoot ls-tree -r --name-only HEAD 2>$null).Count
    $ErrorActionPreference = "Stop"
    $stagedDeletedCount = @($statusLines | Where-Object { $_ -match '^D ' }).Count
    if ($headCount -ge 50 -and $stagedDeletedCount -ge [math]::Floor($headCount * 0.8)) {
        throw "ABORT: Massive staged deletion detected (D =$stagedDeletedCount / HEAD=$headCount). Do NOT commit. Recover with: Remove-Item '$WorkspaceRoot\.git\index' -Force; git -C '$WorkspaceRoot' reset"
    }
    Write-Host "  [OK] Git index healthy (HEAD=$headCount, changed=$($statusLines.Count))"

    # Secret file guard (handles -uall untracked files inside new dirs and rename/copy targets)
    $secretPattern = '(^|[\\/])(\.env($|\.(?!example$|sample$|template$))|id_(ed25519|rsa|ecdsa)[^\\/]*|tokens?\.json$|service-account\.json$|ga4-service-account\.json$|adsense-config\.json$|adsense-tokens\.json$|google-ads-config\.json$|google-ads-tokens\.json$|gemini-notebook-config\.json$|gemini-notebook-tokens\.json$|client_secret[^\\/]*\.json$|\.clasprc\.json$|[^\\/]+\.(key|pem|ppk|agyvault|pfx))$'
    $secretHits = @()
    foreach ($line in $statusLines) {
        if ($line.Length -ge 4) {
            $body = $line.Substring(3).Trim()
            $pathsToCheck = @()
            if ($body -match '^(.+?)\s+->\s+(.+)$') {
                $pathsToCheck += $Matches[1].Trim().Trim('"')
                $pathsToCheck += $Matches[2].Trim().Trim('"')
            } else {
                $pathsToCheck += $body.Trim('"')
            }
            foreach ($relPath in $pathsToCheck) {
                if ($relPath -match $secretPattern -and ($secretHits -notcontains $relPath)) {
                    $secretHits += $relPath
                }
            }
        }
    }
    if ($secretHits.Count -gt 0) {
        throw "ABORT: Potential secret file(s) detected: $($secretHits -join ', '). Add them to .gitignore before syncing."
    }

    # Google Drive conflict copy guard (prevents committing new/untracked ' (1)' copies while allowing deletion of stale ones)
    $conflictPattern = ' \([0-9]+\)([\\/]|$|\.)'
    $conflictHits = @()
    foreach ($line in $statusLines) {
        if ($line.Length -ge 4 -and $line.Substring(0, 2) -notmatch 'D') {
            $body = $line.Substring(3).Trim().Trim('"')
            if ($body -match $conflictPattern -and ($conflictHits -notcontains $body)) {
                $conflictHits += $body
            }
        }
    }
    if ($conflictHits.Count -gt 0) {
        throw "ABORT: Google Drive conflict copy detected in working tree ($($conflictHits.Count) item(s), e.g. $($conflictHits[0])). Reconcile conflict copies before syncing."
    }

    # 2. Commit & Push to GitHub
    Write-Host "`n=== [2/3] Git Commit & Push to GitHub ==="
    $gitSummary = "Clean (already up to date)"
    if ($statusLines.Count -gt 0) {
        $commitMsg = if (-not [string]::IsNullOrWhiteSpace($Message)) {
            $Message
        } else {
            $stamp = Get-Date -Format "yyyy-MM-dd HH:mm"
            "chore(sync): end-of-session sync ($env:COMPUTERNAME $stamp)"
        }
        if ($DryRun) {
            Write-Host "  [DRY-RUN] Would commit $($statusLines.Count) change(s): $commitMsg"
            $gitSummary = "DRY-RUN ($($statusLines.Count) change(s) detected)"
        } else {
            $ErrorActionPreference = "Continue"
            git -C $WorkspaceRoot add -A 2>&1 | ForEach-Object { Write-Host "  $_" }
            if ($LASTEXITCODE -ne 0) { throw "git add failed." }
            git -C $WorkspaceRoot diff --cached --quiet 2>$null
            $hasStaged = ($LASTEXITCODE -ne 0)
            if ($hasStaged) {
                git -C $WorkspaceRoot commit -m $commitMsg 2>&1 | ForEach-Object { Write-Host "  $_" }
                if ($LASTEXITCODE -ne 0) { throw "git commit failed." }
                $gitSummary = "Committed ($($statusLines.Count) change(s))"
            } else {
                Write-Host "  [OK] No effective staged changes to commit."
            }
            $ErrorActionPreference = "Stop"
        }
    } else {
        Write-Host "  [OK] Working tree is clean."
    }

    $ErrorActionPreference = "Continue"
    $aheadRaw = (git -C $WorkspaceRoot rev-list --count "origin/main..HEAD" 2>$null | Out-String).Trim()
    $aheadCount = if ($aheadRaw -match '^\d+$') { [int]$aheadRaw } else { 0 }
    $ErrorActionPreference = "Stop"
    if ($aheadCount -gt 0) {
        if ($DryRun) {
            Write-Host "  [DRY-RUN] Would push $aheadCount commit(s) to origin/main"
        } else {
            $ErrorActionPreference = "Continue"
            git -C $WorkspaceRoot push origin main 2>&1 | ForEach-Object { Write-Host "  $_" }
            $pushExit = $LASTEXITCODE
            $ErrorActionPreference = "Stop"
            if ($pushExit -ne 0) {
                throw "git push origin main failed (remote may have newer commits; run git pull --rebase origin main without force-push)."
            }
            $gitSummary = "$gitSummary / Pushed to GitHub ($aheadCount commit(s))"
        }
    } else {
        Write-Host "  [OK] In sync with GitHub (origin/main)."
    }

    $headShort = (git -C $WorkspaceRoot rev-parse --short HEAD 2>$null | Out-String).Trim()

    # 3. Backup newer auth tokens -> Google Drive (_private_backup)
    Write-Host "`n=== [3/3] Auth Token Backup -> Google Drive (_private_backup) ==="
    $authBackedUp = 0
    $authTargets = @(
        @{ Local = (Join-Path $env:LOCALAPPDATA "gemini-notebook-mcp\config.json"); Drive = (Join-Path $DriveRoot "_private_backup\gemini-notebook-mcp\config.json"); Keys = @(); Label = "Gemini Notebook config.json" },
        @{ Local = (Join-Path $env:LOCALAPPDATA "gemini-notebook-mcp\tokens.json"); Drive = (Join-Path $DriveRoot "_private_backup\gemini-notebook-mcp\tokens.json"); Keys = @("refresh_token", "access_token"); Label = "Gemini Notebook tokens.json" },
        @{ Local = (Join-Path $env:LOCALAPPDATA "ga4-mcp\service-account.json"); Drive = (Join-Path $DriveRoot "_private_backup\ga4-mcp\service-account.json"); Keys = @("private_key", "client_email"); Label = "GA4 service-account.json" },
        @{ Local = (Join-Path $env:LOCALAPPDATA "ga4-mcp\config.json"); Drive = (Join-Path $DriveRoot "_private_backup\ga4-mcp\config.json"); Keys = @(); Label = "GA4 config.json" },
        @{ Local = (Join-Path $env:LOCALAPPDATA "adsense-mcp\config.json"); Drive = (Join-Path $DriveRoot "_private_backup\adsense-mcp\config.json"); Keys = @(); Label = "AdSense config.json" },
        @{ Local = (Join-Path $env:LOCALAPPDATA "adsense-mcp\tokens.json"); Drive = (Join-Path $DriveRoot "_private_backup\adsense-mcp\tokens.json"); Keys = @("refresh_token", "access_token"); Label = "AdSense tokens.json" },
        @{ Local = (Join-Path $env:LOCALAPPDATA "google-ads-mcp\config.json"); Drive = (Join-Path $DriveRoot "_private_backup\google-ads-mcp\config.json"); Keys = @(); Label = "Google Ads config.json" },
        @{ Local = (Join-Path $env:LOCALAPPDATA "google-ads-mcp\tokens.json"); Drive = (Join-Path $DriveRoot "_private_backup\google-ads-mcp\tokens.json"); Keys = @("refresh_token", "access_token"); Label = "Google Ads tokens.json" }
    )
    if (Test-Path (Join-Path $DriveRoot "_private_backup")) {
        foreach ($t in $authTargets) {
            if (-not (Test-ValidJsonFile -Path $t.Local -AnyRequiredKeys $t.Keys)) { continue }
            $needCopy = $false
            if (-not (Test-ValidJsonFile -Path $t.Drive -AnyRequiredKeys $t.Keys)) {
                $needCopy = $true
            } else {
                $lm = (Get-Item $t.Local).LastWriteTimeUtc
                $dm = (Get-Item $t.Drive).LastWriteTimeUtc
                if ($lm -gt $dm.AddSeconds(2)) { $needCopy = $true }
            }
            if ($needCopy) {
                if ($DryRun) {
                    Write-Host "  [DRY-RUN] Would backup $($t.Label) -> _private_backup"
                } else {
                    Copy-FileAtomic -Source $t.Local -Destination $t.Drive
                    Write-Host "  [OK] Backed up $($t.Label) -> Google Drive (_private_backup)"
                }
                $authBackedUp++
            }
        }
        if ($authBackedUp -eq 0) {
            Write-Host "  [OK] All auth files are already up to date."
        }
    } else {
        Write-Warning "Google Drive _private_backup not found (unmounted?). Skipped auth backup."
    }

    $DoctorScript = Join-Path $ScriptDir "env_doctor.js"
    $NodeCmdFin = Get-Command node -ErrorAction SilentlyContinue
    if ((-not $DryRun) -and $NodeCmdFin -and (Test-Path $DoctorScript)) {
        $ErrorActionPreference = "Continue"
        & $NodeCmdFin.Source $DoctorScript record --event finish --workspace $WorkspaceRoot 2>$null | Out-Null
        $ErrorActionPreference = "Stop"
    }

    Write-Host ""
    Write-Host "============================================================"
    Write-Host "  [SYNC COMPLETE] End-of-session sync succeeded!"
    Write-Host "============================================================"
    Write-Host "  HEAD       : $headShort (synced with origin/main)"
    Write-Host "  Git Status : $gitSummary"
    Write-Host "  Auth Sync  : $authBackedUp file(s) backed up"
    Write-Host "  Next Step  : Close Antigravity and verify Google Drive sync is complete before switching PCs."
    Write-Host "============================================================"
} catch {
    $exitCode = 1
    Write-Host ""
    Write-Host "============================================================"
    Write-Host "  [SYNC ABORTED / ERROR] Safely stopped end-of-session sync"
    Write-Host "============================================================"
    Write-Host "  Detail: $($_.Exception.Message)"
    Write-Host "============================================================"
} finally {
    if ($PauseOnExit) {
        Write-Host ""
        Read-Host "Press Enter to close this window"
    }
}
exit $exitCode
