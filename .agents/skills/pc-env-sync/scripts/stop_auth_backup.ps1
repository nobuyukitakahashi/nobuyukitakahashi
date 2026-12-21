param(
    [int]$CooldownSeconds = 60
)

$ErrorActionPreference = "SilentlyContinue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Drain stdin JSON required by Antigravity hook contract
try {
    $null = [Console]::In.ReadToEnd()
}
catch {}

# Non-git Stop hook: silently backs up newer auth JSONs to Google Drive _private_backup
$StateDir = Join-Path $env:LOCALAPPDATA "agy"
if (-not (Test-Path $StateDir)) {
    New-Item -ItemType Directory -Path $StateDir -Force | Out-Null
}
$StampFile = Join-Path $StateDir "last_stop_auth_backup.txt"

$ShouldRun = $true
if (Test-Path $StampFile) {
    try {
        $raw = (Get-Content -Path $StampFile -Raw -Encoding UTF8).Trim()
        $last = [DateTimeOffset]::Parse($raw)
        if (((Get-Date) - $last.LocalDateTime).TotalSeconds -lt $CooldownSeconds) {
            $ShouldRun = $false
        }
    }
    catch {
        $ShouldRun = $true
    }
}

if ($ShouldRun) {
    try {
        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::WriteAllText($StampFile, (Get-Date).ToString("o"), $utf8NoBom)

        $driveRoot = ""
        foreach ($cfg in @(
                (Join-Path $env:USERPROFILE ".gemini\antigravity\mcp_config.json"),
                (Join-Path $env:USERPROFILE ".gemini\config\mcp_config.json")
            )) {
            if (-not (Test-Path $cfg)) { continue }
            try {
                $j = Get-Content -Path $cfg -Raw -Encoding UTF8 | ConvertFrom-Json
                $v = $j.mcpServers.obsidian.args[1]
                if ($v -and (Test-Path $v)) {
                    $cand = Split-Path -Parent (Resolve-Path $v).Path
                    if ($cand -and (Test-Path (Join-Path $cand "_private_backup"))) {
                        $driveRoot = $cand
                        break
                    }
                }
            }
            catch {}
        }

        if ($driveRoot) {
            $pairs = @(
                @{ Src = (Join-Path $env:LOCALAPPDATA "gemini-notebook-mcp\config.json"); Dst = (Join-Path $driveRoot "_private_backup\gemini-notebook-mcp\config.json"); Keys = @() },
                @{ Src = (Join-Path $env:LOCALAPPDATA "gemini-notebook-mcp\tokens.json"); Dst = (Join-Path $driveRoot "_private_backup\gemini-notebook-mcp\tokens.json"); Keys = @("refresh_token", "access_token") },
                @{ Src = (Join-Path $env:LOCALAPPDATA "ga4-mcp\service-account.json"); Dst = (Join-Path $driveRoot "_private_backup\ga4-mcp\service-account.json"); Keys = @("private_key", "client_email") },
                @{ Src = (Join-Path $env:LOCALAPPDATA "ga4-mcp\config.json"); Dst = (Join-Path $driveRoot "_private_backup\ga4-mcp\config.json"); Keys = @() },
                @{ Src = (Join-Path $env:LOCALAPPDATA "adsense-mcp\config.json"); Dst = (Join-Path $driveRoot "_private_backup\adsense-mcp\config.json"); Keys = @() },
                @{ Src = (Join-Path $env:LOCALAPPDATA "adsense-mcp\tokens.json"); Dst = (Join-Path $driveRoot "_private_backup\adsense-mcp\tokens.json"); Keys = @("refresh_token", "access_token") },
                @{ Src = (Join-Path $env:LOCALAPPDATA "google-ads-mcp\config.json"); Dst = (Join-Path $driveRoot "_private_backup\google-ads-mcp\config.json"); Keys = @() },
                @{ Src = (Join-Path $env:LOCALAPPDATA "google-ads-mcp\tokens.json"); Dst = (Join-Path $driveRoot "_private_backup\google-ads-mcp\tokens.json"); Keys = @("refresh_token", "access_token") },
                @{ Src = (Join-Path $env:USERPROFILE ".mcp-auth\mcp-remote-v1\a5ba835851857da83c08c180d3d5a8ab_client_info.json"); Dst = (Join-Path $driveRoot "_private_backup\dreamina-mcp\a5ba835851857da83c08c180d3d5a8ab_client_info.json"); Keys = @("client_id") },
                @{ Src = (Join-Path $env:USERPROFILE ".mcp-auth\mcp-remote-v1\a5ba835851857da83c08c180d3d5a8ab_tokens.json"); Dst = (Join-Path $driveRoot "_private_backup\dreamina-mcp\a5ba835851857da83c08c180d3d5a8ab_tokens.json"); Keys = @("refresh_token", "access_token") }
            )
            foreach ($p in $pairs) {
                if (-not (Test-Path $p.Src)) { continue }
                $srcRaw = Get-Content -Path $p.Src -Raw -Encoding UTF8
                if ([string]::IsNullOrWhiteSpace($srcRaw)) { continue }
                $srcObj = $null
                try { $srcObj = $srcRaw | ConvertFrom-Json } catch { continue }
                if (-not $srcObj) { continue }
                if ($p.Keys.Count -gt 0) {
                    $props = @($srcObj.PSObject.Properties.Name)
                    $okKey = $false
                    foreach ($k in $p.Keys) { if ($props -contains $k -and $srcObj.$k) { $okKey = $true; break } }
                    if (-not $okKey) { continue }
                }

                $needCopy = $false
                if (-not (Test-Path $p.Dst)) {
                    $needCopy = $true
                }
                else {
                    $sm = (Get-Item $p.Src).LastWriteTimeUtc
                    $dm = (Get-Item $p.Dst).LastWriteTimeUtc
                    if ($sm -gt $dm.AddSeconds(2)) { $needCopy = $true }
                }
                if ($needCopy) {
                    $dstDir = Split-Path -Parent $p.Dst
                    if (-not (Test-Path $dstDir)) { New-Item -ItemType Directory -Path $dstDir -Force | Out-Null }
                    $tmp = "$($p.Dst).$PID.tmp"
                    Copy-Item -Path $p.Src -Destination $tmp -Force
                    Move-Item -Path $tmp -Destination $p.Dst -Force
                }
            }
        }
    }
    catch {}
}

# Return valid empty hook JSON immediately
Write-Output "{}"
