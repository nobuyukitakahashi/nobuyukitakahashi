param(
    [string]$WorkspaceRoot = "",
    [ValidateSet("core", "full")]
    [string]$McpProfile = "core",
    [ValidateSet("", "core", "design", "suno", "media")]
    [string]$PluginProfile = ""
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$CandidatePaths = @(
    "$env:LOCALAPPDATA\Programs\nodejs",
    "$env:ProgramFiles\nodejs",
    "$env:APPDATA\npm",
    "$env:LOCALAPPDATA\Programs\Git\cmd",
    "$env:ProgramFiles\Git\cmd",
    "$env:USERPROFILE\.local\bin",
    "$env:LOCALAPPDATA\Microsoft\WinGet\Links"
) | Where-Object { $_ -and (Test-Path $_) }
if ($CandidatePaths.Count -gt 0) {
    $env:PATH = ($CandidatePaths -join ";") + ";" + $env:PATH
}

function Test-AgyWorkspace {
    param([string]$PathToCheck)
    if ([string]::IsNullOrWhiteSpace($PathToCheck)) { return $false }
    if (-not (Test-Path $PathToCheck)) { return $false }
    if (-not (Test-Path (Join-Path $PathToCheck ".git"))) { return $false }
    $skillFile = Join-Path $PathToCheck ".agents\skills\pc-env-sync\SKILL.md"
    $selfScript = Join-Path $PathToCheck ".agents\skills\pc-env-sync\scripts\sync_pc_env.ps1"
    if (-not (Test-Path $skillFile) -or -not (Test-Path $selfScript)) { return $false }
    return ((Get-Item $skillFile).Length -gt 0)
}

function Resolve-AgyWorkspaceRoot {
    param([string]$ExplicitPath, [string]$ScriptDirectory)

    if ($ExplicitPath -and (Test-AgyWorkspace $ExplicitPath)) {
        return (Resolve-Path $ExplicitPath).Path
    }
    if ($env:AGY_WORKSPACE_ROOT -and (Test-AgyWorkspace $env:AGY_WORKSPACE_ROOT)) {
        return (Resolve-Path $env:AGY_WORKSPACE_ROOT).Path
    }

    # 1) Relative to script location (when invoked inside repository)
    $scriptCandidate = Join-Path $ScriptDirectory "..\..\..\.."
    if (Test-Path $scriptCandidate) {
        $resolvedScriptCandidate = (Resolve-Path $scriptCandidate).Path
        if ((Test-AgyWorkspace $resolvedScriptCandidate) -and (Test-Path (Join-Path $resolvedScriptCandidate ".git"))) {
            return $resolvedScriptCandidate
        }
    }

    # 2) Walk up from current working directory
    $cur = (Get-Location).Path
    while ($cur) {
        if (Test-AgyWorkspace $cur) {
            return (Resolve-Path $cur).Path
        }
        $parent = Split-Path -Parent $cur
        if (-not $parent -or $parent -eq $cur) { break }
        $cur = $parent
    }

    # 3) Extract from existing mcp_config.json entries
    $existingConfigs = @(
        (Join-Path $env:USERPROFILE ".gemini\antigravity\mcp_config.json"),
        (Join-Path $env:USERPROFILE ".gemini\config\mcp_config.json")
    )
    foreach ($cfg in $existingConfigs) {
        if (Test-Path $cfg) {
            try {
                $cfgJson = Get-Content -Path $cfg -Raw -Encoding UTF8 | ConvertFrom-Json
                if ($cfgJson -and $cfgJson.mcpServers) {
                    foreach ($prop in $cfgJson.mcpServers.PSObject.Properties) {
                        $argsList = $prop.Value.args
                        if ($argsList) {
                            foreach ($a in $argsList) {
                                if ($a -is [string] -and $a -match '^(.+?)[\\/]\.agents[\\/]mcp[\\/]') {
                                    $extracted = $Matches[1]
                                    if (Test-AgyWorkspace $extracted) {
                                        return (Resolve-Path $extracted).Path
                                    }
                                }
                            }
                        }
                    }
                }
            } catch {
                # Ignore malformed JSON during discovery
            }
        }
    }

    # 4) Scan ready drives (root, 1st-level subdirs like My Drive / localized drive folders) and USERPROFILE
    $searchBases = New-Object System.Collections.Generic.List[string]
    if ($env:USERPROFILE -and (Test-Path $env:USERPROFILE)) {
        $searchBases.Add($env:USERPROFILE)
    }
    $readyDrives = [System.IO.DriveInfo]::GetDrives() | Where-Object {
        $_.IsReady -and $_.DriveType -in @("Fixed", "Network", "Removable")
    }
    foreach ($drv in $readyDrives) {
        $searchBases.Add($drv.RootDirectory.FullName)
    }

    foreach ($base in $searchBases) {
        $directCandidates = @(
            (Join-Path $base "git\nobuyukitakahashi"),
            (Join-Path $base "nobuyukitakahashi")
        )
        foreach ($cand in $directCandidates) {
            if (Test-AgyWorkspace $cand) {
                return (Resolve-Path $cand).Path
            }
        }
        try {
            $firstLevelDirs = Get-ChildItem -Path $base -Directory -ErrorAction SilentlyContinue
            foreach ($dir in $firstLevelDirs) {
                $subCandidates = @(
                    (Join-Path $dir.FullName "git\nobuyukitakahashi"),
                    (Join-Path $dir.FullName "nobuyukitakahashi")
                )
                foreach ($cand in $subCandidates) {
                    if (Test-AgyWorkspace $cand) {
                        return (Resolve-Path $cand).Path
                    }
                }
            }
        } catch {
            # Ignore permission errors on system directories
        }
    }

    throw "Could not locate 'nobuyukitakahashi' workspace. Pass -WorkspaceRoot <path> or run inside the repository."
}

function Resolve-ObsidianVaultPath {
    param([string]$DriveRootPath)

    $candidates = @(
        (Join-Path $DriveRootPath "obsidian"),
        (Join-Path $DriveRootPath "obsidian\nobuyukitakahashi")
    )
    foreach ($cand in $candidates) {
        if (Test-Path (Join-Path $cand ".obsidian")) {
            return (Resolve-Path $cand).Path
        }
    }

    # Check existing mcp_config.json for a valid vault path
    $existingConfigs = @(
        (Join-Path $env:USERPROFILE ".gemini\antigravity\mcp_config.json"),
        (Join-Path $env:USERPROFILE ".gemini\config\mcp_config.json")
    )
    foreach ($cfg in $existingConfigs) {
        if (Test-Path $cfg) {
            try {
                $cfgJson = Get-Content -Path $cfg -Raw -Encoding UTF8 | ConvertFrom-Json
                if ($cfgJson -and $cfgJson.mcpServers -and $cfgJson.mcpServers.obsidian -and $cfgJson.mcpServers.obsidian.args.Count -ge 2) {
                    $existingVault = $cfgJson.mcpServers.obsidian.args[1]
                    if ($existingVault -and (Test-Path (Join-Path $existingVault ".obsidian"))) {
                        return (Resolve-Path $existingVault).Path
                    }
                }
            } catch {
                # Ignore malformed JSON
            }
        }
    }

    foreach ($cand in $candidates) {
        if (Test-Path $cand) {
            return (Resolve-Path $cand).Path
        }
    }
    return $candidates[0]
}

Write-Host "=== [1/6] Detecting Workspace, Tools & Google Drive Paths ==="
foreach ($requiredCmd in @("git", "node", "npm")) {
    if (-not (Get-Command $requiredCmd -ErrorAction SilentlyContinue)) {
        throw "Required command '$requiredCmd' was not found in PATH. Please install it first."
    }
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$WorkspaceRoot = Resolve-AgyWorkspaceRoot -ExplicitPath $WorkspaceRoot -ScriptDirectory $ScriptDir
$DriveRoot = Split-Path -Parent (Split-Path -Parent $WorkspaceRoot)
$ObsidianVaultPath = Resolve-ObsidianVaultPath -DriveRootPath $DriveRoot

Write-Host "  Workspace : $WorkspaceRoot"
Write-Host "  DriveRoot : $DriveRoot"
Write-Host "  VaultPath : $ObsidianVaultPath"
if (-not (Test-Path (Join-Path $ObsidianVaultPath ".obsidian"))) {
    Write-Host "  [WARN] .obsidian directory not found at VaultPath yet (Google Drive sync may still be in progress)"
}

Write-Host "`n=== [1.5/6] Ensuring Git Global Config, ~/.ssh/config & Local Bin PATH ==="
$NpmRoamingDir = Join-Path $env:APPDATA "npm"
if (-not (Test-Path $NpmRoamingDir)) {
    New-Item -ItemType Directory -Path $NpmRoamingDir -Force | Out-Null
}
$LocalBinDir = Join-Path $env:USERPROFILE ".local\bin"
if (-not (Test-Path $LocalBinDir)) {
    New-Item -ItemType Directory -Path $LocalBinDir -Force | Out-Null
}
$CurrentUserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($CurrentUserPath -notlike "*$LocalBinDir*") {
    [Environment]::SetEnvironmentVariable("Path", "$LocalBinDir;$CurrentUserPath", "User")
}

git config --global user.name "nobuyukitakahashi"
git config --global user.email "nobuyukitakahashi@outlook.com"
git config --global core.quotepath false
git config --global core.autocrlf false
git config --global core.filemode false
git config --global core.precomposeunicode true
git config --global init.defaultBranch main
git config --global --replace-all safe.directory "*"
if (Test-Path (Join-Path $WorkspaceRoot ".git")) {
    git -C $WorkspaceRoot config core.filemode false
    git -C $WorkspaceRoot config core.autocrlf false
    git -C $WorkspaceRoot config core.precomposeunicode true
    git -C $WorkspaceRoot config core.quotepath false
}
Write-Host "  [OK] Configured ~/.gitconfig & repo .git/config (filemode=false, autocrlf=false, precomposeunicode=true, safe.directory)"

$SshDir = Join-Path $env:USERPROFILE ".ssh"
if (-not (Test-Path $SshDir)) {
    New-Item -ItemType Directory -Path $SshDir -Force | Out-Null
}
$SshConfigPath = Join-Path $SshDir "config"
if (-not (Test-Path $SshConfigPath)) {
    $DefaultSshConfig = @"
Host *
    ServerAliveInterval 60
    TCPKeepAlive yes
    StrictHostKeyChecking accept-new

Host github.com
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519

Host ssh-hoshinomorijp.heteml.net heteml-stella heteml-shinshu
    HostName ssh-hoshinomorijp.heteml.net
    Port 2222
    User hoshinomori
    IdentityFile ~/.ssh/id_ed25519

Host ssh-ilcsupporters.heteml.net heteml-fit heteml-iidacable
    HostName ssh-ilcsupporters.heteml.net
    Port 2222
    User ilcsupporters
    IdentityFile ~/.ssh/id_ed25519

Host ssh-iidajob.heteml.net heteml-iidajob
    HostName ssh-iidajob.heteml.net
    Port 2222
    User iidajob
    IdentityFile ~/.ssh/id_ed25519

Host ssh-vill-tenryu.heteml.net heteml-shimoinakyoikukai
    HostName ssh-vill-tenryu.heteml.net
    Port 2222
    User vill-tenryu
    IdentityFile ~/.ssh/id_ed25519

Host ssh-iikou-d.heteml.net heteml-iikoud
    HostName ssh-iikou-d.heteml.net
    Port 2222
    User iikoud
    IdentityFile ~/.ssh/id_ed25519

Host xserver-kumashiro sv228.xbiz.ne.jp
    HostName sv228.xbiz.ne.jp
    User xb704395
    Port 10022
    IdentityFile ~/.ssh/id_rsa_kumashiro.key
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes

Host xserver-iida-hs sv898.xbiz.ne.jp
    HostName sv898.xbiz.ne.jp
    User xb320696
    Port 10022
    IdentityFile ~/.ssh/id_rsa_iida_hs.key
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes

Host xserver-takey sv256.xbiz.ne.jp
    HostName sv256.xbiz.ne.jp
    User xb499609
    Port 10022
    IdentityFile ~/.ssh/xb499609.key
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes

Host coreserver-hiraya v2008.coreserver.jp
    HostName v2008.coreserver.jp
    Port 22
    User rvzmiulh
    IdentityFile ~/.ssh/id_rsa_coreserver
    IdentityFile ~/.ssh/id_rsa_coreserver_nopass
    IdentityFile ~/.ssh/id_ed25519_coreserver
    IdentityFile ~/.ssh/id_ed25519

Host coreserver-hinokigasa v2011.coreserver.jp
    HostName v2011.coreserver.jp
    Port 22
    User zhxahtdr
    IdentityFile ~/.ssh/hinokigasa_rsa
    IdentityFile ~/.ssh/id_rsa_coreserver
    IdentityFile ~/.ssh/id_rsa_coreserver_nopass
    IdentityFile ~/.ssh/id_ed25519_coreserver
    IdentityFile ~/.ssh/id_ed25519

Host sakura-beig beig.sakura.ne.jp
    HostName beig.sakura.ne.jp
    Port 22
    User beig
    IdentityFile ~/.ssh/id_ecdsa_sakura_decrypted
    IdentityFile ~/.ssh/id_ecdsa_sakura
    IdentityFile ~/.ssh/id_ed25519

Host lolipop-maezawa ssh.lolipop.jp
    HostName ssh.lolipop.jp
    Port 2222
    User main.jp-92260324ac787746
    IdentityFile ~/.ssh/id_ed25519
"@
    $utf8NoBomInit = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($SshConfigPath, $DefaultSshConfig, $utf8NoBomInit)
    Write-Host "  [OK] Created unified ~/.ssh/config ($SshConfigPath)"
} else {
    Write-Host "  [OK] ~/.ssh/config already present ($SshConfigPath)"
}
$DefaultSshKey = Join-Path $SshDir "id_ed25519"
$SshVaultFile = Join-Path $DriveRoot "_private_backup\ssh\ssh_keys_latest.agyvault"
$SshVaultScript = Join-Path $WorkspaceRoot ".agents\skills\pc-env-sync\scripts\ssh_vault.js"
if (-not (Test-Path $DefaultSshKey)) {
    if ((Test-Path $SshVaultFile) -and (Test-Path $SshVaultScript)) {
        Write-Host "  [INFO] ~/.ssh/id_ed25519 not found, but encrypted SSH backup exists:"
        Write-Host "         $SshVaultFile"
        Write-Host "         To restore all SSH keys, run in your terminal:"
        Write-Host "         node `"$SshVaultScript`" restore"
    } else {
        Write-Host "  [INFO] ~/.ssh/id_ed25519 not found on this PC (run 'node `"$SshVaultScript`" backup' on your main PC first)"
    }
}

Write-Host "`n=== [2/6] Syncing Latest GitHub Repository (git pull) ==="
Push-Location $WorkspaceRoot
try {
    $gitIndexLock = Join-Path $WorkspaceRoot ".git\index.lock"
    if (Test-Path $gitIndexLock) {
        Write-Warning "Detected .git/index.lock at $gitIndexLock; skipped git pull. Do NOT commit. After closing other Git apps, run: Remove-Item .git\index.lock -Force; git reset"
    } else {
        $ErrorActionPreference = "Continue"
        $DoctorJsPre = Join-Path $WorkspaceRoot ".agents\skills\pc-env-sync\scripts\env_doctor.js"
        if (Test-Path $DoctorJsPre) {
            node $DoctorJsPre heal-git --workspace $WorkspaceRoot 2>&1 | ForEach-Object { Write-Host $_ }
        }
        $statusErr = (git status --porcelain 2>&1 | Out-String)
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Git index health check failed ($($statusErr.Trim())); skipped git pull. Do NOT commit. Run: node .agents\skills\pc-env-sync\scripts\env_doctor.js heal-git"
        } else {
            git pull origin main --ff-only 2>&1 | ForEach-Object { Write-Host "  $_" }
        }
        $ErrorActionPreference = "Stop"
    }
} catch {
    Write-Warning "git pull skipped: $_"
}
Pop-Location

Write-Host "`n=== [3/6] Syncing Global Skills (.gemini/config/skills) ==="
$GlobalSkillsDir = Join-Path $env:USERPROFILE ".gemini\config\skills"
if (-not (Test-Path $GlobalSkillsDir)) {
    New-Item -ItemType Directory -Path $GlobalSkillsDir -Force | Out-Null
}

$WorkspaceAgentsRoot = Join-Path $WorkspaceRoot ".agents\agents"
$GlobalAgentsDir = Join-Path $env:USERPROFILE ".gemini\config\agents"
if (Test-Path $WorkspaceAgentsRoot) {
    if (-not (Test-Path $GlobalAgentsDir)) {
        New-Item -ItemType Directory -Path $GlobalAgentsDir -Force | Out-Null
    }
    Get-ChildItem -Path $WorkspaceAgentsRoot -Filter "*.md" -File -ErrorAction SilentlyContinue | ForEach-Object {
        Copy-Item -Path $_.FullName -Destination (Join-Path $GlobalAgentsDir $_.Name) -Force
        Write-Host "  [OK] Synced agent: $($_.BaseName)"
    }
}

$WorkspaceSkillsRoot = Join-Path $WorkspaceRoot ".agents\skills"
$SkillsToSync = @(
    Get-ChildItem -Path $WorkspaceSkillsRoot -Directory -ErrorAction SilentlyContinue |
        Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") } |
        Select-Object -ExpandProperty Name |
        Sort-Object
)

if ($SkillsToSync.Count -gt 0) {
    Get-ChildItem -Path $GlobalSkillsDir -Directory -ErrorAction SilentlyContinue | ForEach-Object {
        if ($SkillsToSync -notcontains $_.Name) {
            Remove-Item -Path $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
            Write-Host "  [CLEAN] Purged stale/conflict skill folder: $($_.Name)"
        }
    }
}

foreach ($skill in $SkillsToSync) {
    $src = Join-Path $WorkspaceSkillsRoot $skill
    $dst = Join-Path $GlobalSkillsDir $skill
    if (Test-Path $dst) {
        Remove-Item -Path $dst -Recurse -Force -ErrorAction SilentlyContinue
    }
    Copy-Item -Path $src -Destination $GlobalSkillsDir -Recurse -Force
    Write-Host "  [OK] Synced skill: $skill"
}

$GlobalPluginsDir = Join-Path $env:USERPROFILE ".gemini\config\plugins"
if (-not (Test-Path $GlobalPluginsDir)) {
    New-Item -ItemType Directory -Path $GlobalPluginsDir -Force | Out-Null
}
# Remove legacy MCP wrapper plugins and stale schema caches (MCP registration is unified in global mcp_config.json)
foreach ($legacyPlugin in @("notebooklm-plugin", "blender-plugin")) {
    $legacyPluginPath = Join-Path $GlobalPluginsDir $legacyPlugin
    if (Test-Path $legacyPluginPath) {
        Remove-Item -Path $legacyPluginPath -Recurse -Force -ErrorAction SilentlyContinue
    }
}
$AntigravityMcpCacheDir = Join-Path $env:USERPROFILE ".gemini\antigravity\mcp"
foreach ($legacyMcpCache in @("blender-plugin_blender", "notebooklm-plugin_notebooklm-research")) {
    $legacyMcpCachePath = Join-Path $AntigravityMcpCacheDir $legacyMcpCache
    if (Test-Path $legacyMcpCachePath) {
        Remove-Item -Path $legacyMcpCachePath -Recurse -Force -ErrorAction SilentlyContinue
    }
}
$GlobalMasterPluginSrc = Join-Path $WorkspaceRoot ".agents\plugins\global-master-rules"
if (Test-Path $GlobalMasterPluginSrc) {
    $GlobalMasterPluginDst = Join-Path $GlobalPluginsDir "global-master-rules"
    if (Test-Path $GlobalMasterPluginDst) {
        Remove-Item -Path $GlobalMasterPluginDst -Recurse -Force -ErrorAction SilentlyContinue
    }
    Copy-Item -Path $GlobalMasterPluginSrc -Destination $GlobalPluginsDir -Recurse -Force
    # Remove legacy duplicate rule copies so global-master-rules is injected only once within the 20k-token rules budget
    $GlobalConfigDir = Join-Path $env:USERPROFILE ".gemini\config"
    foreach ($dupPath in @(
        (Join-Path $GlobalConfigDir "AGENTS.md"),
        (Join-Path $GlobalConfigDir "rules\AGENTS.md")
    )) {
        if (Test-Path $dupPath) {
            Remove-Item -Path $dupPath -Force -ErrorAction SilentlyContinue
        }
    }
    Write-Host "  [OK] Synced account-wide master rules (single source: ~/.gemini/config/plugins/global-master-rules/rules/AGENTS.md)"
}
foreach ($optPlugin in @("neon-db-plugin", "blender-live-plugin", "cascadeur-mcp-plugin", "suno-mcp-plugin", "dreamina-plugin", "adobe-express-plugin")) {
    $optSrc = Join-Path $WorkspaceRoot ".agents\plugins\$optPlugin"
    if (Test-Path $optSrc) {
        $optDst = Join-Path $GlobalPluginsDir $optPlugin
        if (Test-Path $optDst) {
            Remove-Item -Path $optDst -Recurse -Force -ErrorAction SilentlyContinue
        }
        Copy-Item -Path $optSrc -Destination $GlobalPluginsDir -Recurse -Force
        Write-Host "  [OK] Synced on-demand plugin (disabled by default): $optPlugin"
    }
}

Write-Host "`n=== [4/6] Verifying Obsidian MCP, NotebookLM MCP & Official Blender Lab MCP ==="
$NpmGlobalModules = (npm root -g).Trim()
$McpVaultScript = Join-Path $NpmGlobalModules "@bitbonsai\mcpvault\dist\server.js"
$NotebookLmMcpScript = Join-Path $NpmGlobalModules "notebooklm-mcp\dist\index.js"

if (-not (Test-Path $McpVaultScript)) {
    Write-Host "  Installing @bitbonsai/mcpvault globally..."
    npm install -g "@bitbonsai/mcpvault" | Out-Host
} else {
    Write-Host "  [OK] @bitbonsai/mcpvault already installed: $McpVaultScript"
}

if (-not (Test-Path $NotebookLmMcpScript)) {
    Write-Host "  Installing notebooklm-mcp globally..."
    npm install -g "notebooklm-mcp" | Out-Host
} else {
    Write-Host "  [OK] notebooklm-mcp already installed: $NotebookLmMcpScript"
}

function Find-UvTool {
    param([string]$ToolName)
    $cmd = Get-Command $ToolName -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $localCand = Join-Path $env:USERPROFILE ".local\bin\$ToolName.exe"
    if (Test-Path $localCand) { return $localCand }
    $wingetPkgDir = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages"
    if (Test-Path $wingetPkgDir) {
        $found = Get-ChildItem -Path $wingetPkgDir -Filter "$ToolName.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($found) { return $found.FullName }
    }
    return $null
}

$UvExe = Find-UvTool -ToolName "uv"
$UvxExe = Find-UvTool -ToolName "uvx"
if (-not $UvExe -or -not $UvxExe) {
    Write-Host "  [INFO] uv/uvx not found; attempting automatic installation..."
    $ErrorActionPreference = "Continue"
    $WingetCmd = Get-Command winget -ErrorAction SilentlyContinue
    if ($WingetCmd) {
        & $WingetCmd.Source install -e --id Astral-sh.uv --accept-package-agreements --accept-source-agreements --silent 2>&1 | Out-Host
    }
    $UvExe = Find-UvTool -ToolName "uv"
    $UvxExe = Find-UvTool -ToolName "uvx"
    if (-not $UvExe) {
        try {
            Invoke-RestMethod "https://astral.sh/uv/install.ps1" | Invoke-Expression
        } catch {
            Write-Warning "uv installer failed: $_"
        }
        $UvExe = Find-UvTool -ToolName "uv"
        $UvxExe = Find-UvTool -ToolName "uvx"
    }
    $ErrorActionPreference = "Stop"
}

$UvxPath = if ($UvxExe) { $UvxExe } else { "uvx" }
if ($UvExe) {
    Write-Host "  [OK] uv detected: $UvExe"
    $GeminiVideoVenv = Join-Path $env:USERPROFILE ".gemini\venvs\gemini-video"
    $GeminiVideoPy = Join-Path $GeminiVideoVenv "Scripts\python.exe"
    $gvReady = $false
    $gvBlocked = $false
    if (Test-Path $GeminiVideoPy) {
        $ErrorActionPreference = "Continue"
        try {
            & $GeminiVideoPy -c "import re, sys, google.genai as g, imageio_ffmpeg; v=(tuple(int(x) for x in re.findall(r'\d+', getattr(g,'__version__','0'))[:3])+(0,0,0))[:3]; sys.exit(0 if v >= (3, 10, 0) else 1)" 2>$null
            if ($LASTEXITCODE -eq 0) { $gvReady = $true }
        } catch {
            $gvBlocked = $true
        }
        $ErrorActionPreference = "Stop"
    }
    if ($gvReady) {
        Write-Host "  [OK] gemini-video hybrid venv ready: $GeminiVideoPy"
    } else {
        Write-Host "  Setting up Python 3.12 venv for gemini-video (google-genai + imageio-ffmpeg)..."
        $VenvParent = Join-Path $env:USERPROFILE ".gemini\venvs"
        if (-not (Test-Path $VenvParent)) { New-Item -ItemType Directory -Path $VenvParent -Force | Out-Null }
        if ($gvBlocked -and (Test-Path $GeminiVideoVenv)) {
            Remove-Item -Path $GeminiVideoVenv -Recurse -Force -ErrorAction SilentlyContinue
        }
        $ErrorActionPreference = "Continue"
        if (-not (Test-Path $GeminiVideoPy)) {
            & $UvExe venv $GeminiVideoVenv --python 3.12 2>&1 | Out-Null
        }
        $gvRunnable = $false
        if (Test-Path $GeminiVideoPy) {
            try {
                & $GeminiVideoPy --version 2>&1 | Out-Null
                if ($LASTEXITCODE -eq 0) { $gvRunnable = $true }
            } catch {
                $gvRunnable = $false
            }
        }
        if (-not $gvRunnable) {
            if (Test-Path $GeminiVideoVenv) {
                Remove-Item -Path $GeminiVideoVenv -Recurse -Force -ErrorAction SilentlyContinue
            }
            $py312Base = (& $UvExe python find 3.12 2>$null | Out-String).Trim()
            if (-not $py312Base) {
                & $UvExe python install 3.12 2>&1 | Out-Null
                $py312Base = (& $UvExe python find 3.12 2>$null | Out-String).Trim()
            }
            if ($py312Base -and (Test-Path $py312Base)) {
                & $py312Base -m venv $GeminiVideoVenv 2>&1 | Out-Null
                try {
                    & $GeminiVideoPy --version 2>&1 | Out-Null
                    if ($LASTEXITCODE -eq 0) { $gvRunnable = $true }
                } catch {}
            }
        }
        if ($gvRunnable -and (Test-Path $GeminiVideoPy)) {
            & $UvExe pip install --python $GeminiVideoPy -U google-genai imageio-ffmpeg 2>&1 | Out-Null
            try {
                & $GeminiVideoPy -c "import re, sys, google.genai as g, imageio_ffmpeg; v=(tuple(int(x) for x in re.findall(r'\d+', getattr(g,'__version__','0'))[:3])+(0,0,0))[:3]; sys.exit(0 if v >= (3, 10, 0) else 1)" 2>$null
                if ($LASTEXITCODE -eq 0) { $gvReady = $true }
            } catch {}
        }
        $ErrorActionPreference = "Stop"
        if ($gvReady) {
            Write-Host "  [OK] gemini-video hybrid venv installed: $GeminiVideoPy"
        } else {
            Write-Warning "gemini-video hybrid venv setup incomplete (check network/uv and retry)"
        }
    }
    if ($gvReady -and (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue))) {
        $LocalBinFfmpegDir = Join-Path $env:USERPROFILE ".local\bin"
        $LocalFfmpegExe = Join-Path $LocalBinFfmpegDir "ffmpeg.exe"
        if (-not (Test-Path $LocalFfmpegExe)) {
            $ErrorActionPreference = "Continue"
            $StaticFfSrc = (& $GeminiVideoPy -c "import imageio_ffmpeg as f; print(f.get_ffmpeg_exe())" 2>$null | Out-String).Trim()
            $ErrorActionPreference = "Stop"
            if ($StaticFfSrc -and (Test-Path $StaticFfSrc)) {
                if (-not (Test-Path $LocalBinFfmpegDir)) { New-Item -ItemType Directory -Path $LocalBinFfmpegDir -Force | Out-Null }
                Copy-Item -Path $StaticFfSrc -Destination $LocalFfmpegExe -Force
                Write-Host "  [OK] Provisioned static ffmpeg -> $LocalFfmpegExe"
            }
        }
    }
} else {
    Write-Host "  [WARN] uv not found; Blender MCP will fall back to 'uvx'"
}

$BlenderMcpExe = Join-Path $env:USERPROFILE ".local\bin\blender-mcp.exe"
$UvToolDir = if ($UvExe) { (& $UvExe tool dir 2>$null | Out-String).Trim() } else { Join-Path $env:APPDATA "uv\tools" }
$BlenderMcpPython = if ($UvToolDir) { Join-Path $UvToolDir "blender-mcp\Scripts\python.exe" } else { $null }

function Test-OfficialBlenderMcpExe {
    param([string]$ExePath)
    if (-not (Test-Path $ExePath)) { return $false }
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Stop"
    try {
        $helpText = (& $ExePath --help 2>&1 | Out-String)
        return ($helpText -match "MCP server for Blender" -and $helpText -notmatch "mcp-for-blender")
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $prevEap
    }
}

function Test-OfficialBlenderMcpPython {
    param([string]$PythonPath)
    if (-not $PythonPath -or -not (Test-Path $PythonPath)) { return $false }
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Stop"
    try {
        $helpText = (& $PythonPath -m blmcp --help 2>&1 | Out-String)
        return ($helpText -match "MCP server for Blender" -and $helpText -notmatch "mcp-for-blender")
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $prevEap
    }
}

$IsOfficialBlenderMcp = Test-OfficialBlenderMcpExe -ExePath $BlenderMcpExe
$IsOfficialBlenderMcpPython = if (-not $IsOfficialBlenderMcp) { Test-OfficialBlenderMcpPython -PythonPath $BlenderMcpPython } else { $false }

if (-not $IsOfficialBlenderMcp -and -not $IsOfficialBlenderMcpPython -and $UvExe) {
    Write-Host "  Installing official Blender Lab blender-mcp via uv tool (--force)..."
    $ErrorActionPreference = "Continue"
    & $UvExe tool install --force --python 3.12 --from "git+https://projects.blender.org/lab/blender_mcp.git#subdirectory=mcp" blender-mcp 2>&1 | Out-Host
    $ErrorActionPreference = "Stop"
    $IsOfficialBlenderMcp = Test-OfficialBlenderMcpExe -ExePath $BlenderMcpExe
    if (-not $IsOfficialBlenderMcp) {
        $IsOfficialBlenderMcpPython = Test-OfficialBlenderMcpPython -PythonPath $BlenderMcpPython
    }
}
if ($IsOfficialBlenderMcp) {
    Write-Host "  [OK] Official Blender Lab blender-mcp ready: $BlenderMcpExe"
} elseif ($IsOfficialBlenderMcpPython) {
    Write-Host "  [OK] Official Blender Lab blender-mcp ready via Python (-m blmcp): $BlenderMcpPython"
} else {
    Write-Host "  [INFO] Will use uvx for official Blender Lab blender-mcp: $UvxPath"
}

Write-Host "`n=== [5/6] Updating Global MCP Configs (obsidian, blender, notebooklm-research, gemini-notebook, ga4, adsense, google-ads, illustrator, photoshop, premiere, aftereffects, ptgui & moho) ==="
$NodeCmd = Get-Command node -ErrorAction SilentlyContinue
$NodeExe = if ($NodeCmd) { $NodeCmd.Source } else { "node" }
$GeminiNotebookMcpScript = Join-Path $WorkspaceRoot ".agents\mcp\gemini-notebook-mcp\server.js"
$Ga4McpScript = Join-Path $WorkspaceRoot ".agents\mcp\ga4-mcp\server.js"
$AdsenseMcpScript = Join-Path $WorkspaceRoot ".agents\mcp\adsense-mcp\server.js"
$GoogleAdsMcpScript = Join-Path $WorkspaceRoot ".agents\mcp\google-ads-mcp\server.js"
$IllustratorMcpScript = Join-Path $WorkspaceRoot ".agents\mcp\illustrator-mcp\server.js"
$PhotoshopMcpScript = Join-Path $WorkspaceRoot ".agents\mcp\photoshop-mcp\server.js"
$PremiereMcpScript = Join-Path $WorkspaceRoot ".agents\mcp\premiere-mcp\server.js"
$AfterEffectsMcpScript = Join-Path $WorkspaceRoot ".agents\mcp\aftereffects-mcp\server.js"
$AdobeExpressMcpScript = Join-Path $WorkspaceRoot ".agents\mcp\adobe-express-mcp\server.js"
$PtguiMcpScript = Join-Path $WorkspaceRoot ".agents\mcp\ptgui-mcp\server.js"
$MohoMcpScript = Join-Path $WorkspaceRoot ".agents\mcp\moho-mcp\server.js"
$MohoInstallBridgeScript = Join-Path $WorkspaceRoot ".agents\mcp\moho-mcp\install-bridge.js"

$DetectedBlenderExe = @("C:\Program Files\Blender Foundation", "$env:LOCALAPPDATA\Programs\Blender Foundation") |
    Where-Object { Test-Path $_ } |
    ForEach-Object { Get-ChildItem $_ -Recurse -Filter "blender.exe" -ErrorAction SilentlyContinue } |
    Sort-Object FullName -Descending |
    Select-Object -First 1 -ExpandProperty FullName
if (-not $DetectedBlenderExe) {
    $BlenderInPath = Get-Command blender -ErrorAction SilentlyContinue
    if ($BlenderInPath) { $DetectedBlenderExe = $BlenderInPath.Source }
}
if (-not $DetectedBlenderExe) {
    $DetectedBlenderExe = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
}

$PreMcpCfg = Join-Path $env:USERPROFILE ".gemini\config\mcp_config.json"
$PreMcpHash = if (Test-Path $PreMcpCfg) { (Get-FileHash -Path $PreMcpCfg -Algorithm SHA256 -ErrorAction SilentlyContinue).Hash } else { "" }

$McpConfigPaths = @(
    (Join-Path $env:USERPROFILE ".gemini\config\mcp_config.json"),
    (Join-Path $env:USERPROFILE ".gemini\antigravity\mcp_config.json"),
    (Join-Path $env:USERPROFILE ".gemini\antigravity-obsidian\mcp_config.json")
)

$NotebookLmDisabledTools = @(
    "add_notebook",
    "add_source",
    "cleanup_data",
    "close_session",
    "download_audio",
    "get_audio_status",
    "get_library_stats",
    "list_sessions",
    "re_auth",
    "remove_notebook",
    "reset_session",
    "search_notebooks",
    "setup_auth",
    "update_notebook"
)

if ($IsOfficialBlenderMcp) {
    $blenderEntry = [PSCustomObject]@{
        command = $BlenderMcpExe
        args    = @()
        env     = [PSCustomObject]@{
            BLENDER_PATH     = $DetectedBlenderExe
            BLENDER_MCP_HOST = "localhost"
            BLENDER_MCP_PORT = "9876"
        }
    }
} elseif ($IsOfficialBlenderMcpPython) {
    $blenderEntry = [PSCustomObject]@{
        command = $BlenderMcpPython
        args    = @("-m", "blmcp")
        env     = [PSCustomObject]@{
            BLENDER_PATH     = $DetectedBlenderExe
            BLENDER_MCP_HOST = "localhost"
            BLENDER_MCP_PORT = "9876"
        }
    }
} else {
    $blenderEntry = [PSCustomObject]@{
        command = $UvxPath
        args    = @("--python", "3.12", "--from", "git+https://projects.blender.org/lab/blender_mcp.git#subdirectory=mcp", "blender-mcp")
        env     = [PSCustomObject]@{
            BLENDER_PATH     = $DetectedBlenderExe
            BLENDER_MCP_HOST = "localhost"
            BLENDER_MCP_PORT = "9876"
        }
    }
}

$BlenderLivePluginCfg = Join-Path $GlobalPluginsDir "blender-live-plugin\mcp_config.json"
if (Test-Path (Split-Path -Parent $BlenderLivePluginCfg)) {
    $blenderPluginJson = [PSCustomObject]@{
        mcpServers = [PSCustomObject]@{
            blender = $blenderEntry
        }
    }
    $utf8NoBomPlugin = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($BlenderLivePluginCfg, ($blenderPluginJson | ConvertTo-Json -Depth 10), $utf8NoBomPlugin)
    Write-Host "  [OK] Updated on-demand blender-live-plugin MCP config"
}

foreach ($cfgPath in $McpConfigPaths) {
    $cfgDir = Split-Path -Parent $cfgPath
    if (-not (Test-Path $cfgDir)) {
        New-Item -ItemType Directory -Path $cfgDir -Force | Out-Null
    }
    if ($McpProfile -eq "core") {
        # Declarative JIT core profile: notebooklm-research only (6 core tools via disabledTools).
        # ElevenLabs runs via zero-idle-token elevenlabs_cli.py (remote OAuth MCP available via -McpProfile full).
        # Local 11 tool suites run on-demand via cli.js; heavy MCPs live in disabled-by-default plugins.
        $json = [PSCustomObject]@{
            mcpServers = [PSCustomObject]@{
                "notebooklm-research" = [PSCustomObject]@{
                    command       = $NodeExe
                    args          = @($NotebookLmMcpScript)
                    disabledTools = $NotebookLmDisabledTools
                }
            }
        }
    } else {
        $json = [PSCustomObject]@{ mcpServers = [PSCustomObject]@{} }
        $obsidianEntry = [PSCustomObject]@{
            command = $NodeExe
            args    = @($McpVaultScript, $ObsidianVaultPath)
        }
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "obsidian" -Value $obsidianEntry -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "blender" -Value $blenderEntry -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "notebooklm-research" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($NotebookLmMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "gemini-notebook" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($GeminiNotebookMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "illustrator" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($IllustratorMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "photoshop" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($PhotoshopMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "premiere" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($PremiereMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "aftereffects" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($AfterEffectsMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "adobe-express" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($AdobeExpressMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "ptgui" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($PtguiMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "moho" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($MohoMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "ga4" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($Ga4McpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "adsense" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($AdsenseMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "google-ads" -Value ([PSCustomObject]@{ command = $NodeExe; args = @($GoogleAdsMcpScript) }) -Force
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name "elevenlabs" -Value ([PSCustomObject]@{ url = "https://api.elevenlabs.io/v1/mcp" }) -Force
    }

    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($cfgPath, ($json | ConvertTo-Json -Depth 10), $utf8NoBom)
    Write-Host "  [OK] Updated MCP config ($McpProfile): $cfgPath"
}

if ($McpProfile -eq "core" -and (Test-Path $AntigravityMcpCacheDir)) {
    $StaleMcpCaches = @(
        "GitKraken",
        "mcp-server-neon",
        "chrome_devtools",
        "cloudflare_cloudflare",
        "data-agent-kit-plugin_dak-notebook",
        "data-agent-kit-plugin_dak-data-agent-kit",
        "obsidian",
        "blender",
        "m365-personal",
        "gemini-notebook",
        "illustrator",
        "photoshop",
        "premiere",
        "aftereffects",
        "adobe-express",
        "ptgui",
        "moho",
        "ga4",
        "adsense",
        "google-ads",
        "elevenlabs",
        "kling-ai_kling-ai"
    )
    $purgedCount = 0
    foreach ($cacheName in $StaleMcpCaches) {
        $cachePath = Join-Path $AntigravityMcpCacheDir $cacheName
        if (Test-Path $cachePath) {
            Remove-Item -Path $cachePath -Recurse -Force -ErrorAction SilentlyContinue
            $purgedCount++
        }
    }
    if ($purgedCount -gt 0) {
        Write-Host "  [OK] Purged $purgedCount stale/migrated MCP schema cache directories"
    }
}

if (Test-Path $MohoInstallBridgeScript) {
    $ErrorActionPreference = "Continue"
    $mohoBridgeOut = (& $NodeExe $MohoInstallBridgeScript --no-mcp --if-installed 2>&1 | Out-String)
    $mohoBridgeExit = $LASTEXITCODE
    $ErrorActionPreference = "Stop"
    if ($mohoBridgeExit -eq 0) {
        if ($mohoBridgeOut -match '"skipped":\s*true') {
            Write-Host "  [INFO] Moho Pro not detected on this PC; skipped Lua 5.4 Bridge deployment"
        } else {
            Write-Host "  [OK] Synced Moho Pro Live Lua 5.4 Bridge scripts into EditableFilesDir/Scripts"
        }
    } else {
        Write-Warning "Moho Lua Bridge sync warning: $mohoBridgeOut"
    }
}

# Ensure antigravity-obsidian profile has trustedWorkspaces and OAuth marker for Obsidian plugin v1.0.15+ compatibility on Windows
$ObsidianProfileDir = Join-Path $env:USERPROFILE ".gemini\antigravity-obsidian"
if (-not (Test-Path $ObsidianProfileDir)) {
    New-Item -ItemType Directory -Path $ObsidianProfileDir -Force | Out-Null
}
$ObsidianOAuthMarker = Join-Path $ObsidianProfileDir "antigravity-oauth-token"
if (-not (Test-Path $ObsidianOAuthMarker)) {
    $utf8NoBomEmpty = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($ObsidianOAuthMarker, "", $utf8NoBomEmpty)
    Write-Host "  [OK] Created Windows OAuth marker for Obsidian plugin: $ObsidianOAuthMarker"
}
$ObsidianProfileSettings = Join-Path $ObsidianProfileDir "settings.json"
$profileSettingsJson = $null
if (Test-Path $ObsidianProfileSettings) {
    try {
        $rawProf = Get-Content -Path $ObsidianProfileSettings -Raw -Encoding UTF8
        if ($rawProf -and $rawProf.Trim()) {
            $profileSettingsJson = $rawProf | ConvertFrom-Json
        }
    } catch {
        $profileSettingsJson = $null
    }
}
if (-not $profileSettingsJson) {
    $profileSettingsJson = [PSCustomObject]@{}
}
$existingTrusted = @()
if ($profileSettingsJson.PSObject.Properties.Name -contains "trustedWorkspaces" -and $profileSettingsJson.trustedWorkspaces) {
    $existingTrusted = @($profileSettingsJson.trustedWorkspaces)
}
$cleanedTrusted = @()
foreach ($tw in $existingTrusted) {
    if ($tw -and ($tw -notmatch '[\\/]obsidian[\\/]nobuyukitakahashi([\\/]|$)' -or (Test-Path -LiteralPath $tw))) {
        if ($cleanedTrusted -notcontains $tw) { $cleanedTrusted += $tw }
    }
}
if ($ObsidianVaultPath -and ($cleanedTrusted -notcontains $ObsidianVaultPath)) {
    $cleanedTrusted += $ObsidianVaultPath
}
$profileSettingsJson | Add-Member -MemberType NoteProperty -Name "trustedWorkspaces" -Value @($cleanedTrusted) -Force
$utf8NoBomProf = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($ObsidianProfileSettings, ($profileSettingsJson | ConvertTo-Json -Depth 10), $utf8NoBomProf)
Write-Host "  [OK] Updated Obsidian plugin trustedWorkspaces: $ObsidianProfileSettings"

# Ensure Obsidian Antigravity plugin (v1.0.17+) works across Mac/Win Google Drive sync and agy v1.6+ models
$ObsidianPluginDir = Join-Path $ObsidianVaultPath ".obsidian\plugins\antigravity"
$ObsidianPluginDataJson = Join-Path $ObsidianPluginDir "data.json"
if (Test-Path $ObsidianPluginDataJson) {
    try {
        $dataRaw = [System.IO.File]::ReadAllText($ObsidianPluginDataJson, [System.Text.UTF8Encoding]::new($false))
        $dataObj = $dataRaw | ConvertFrom-Json
        $dataChanged = $false
        if ($dataObj.PSObject.Properties.Name -contains "cliPath" -and $dataObj.cliPath) {
            $cp = ([string]$dataObj.cliPath).Trim()
            if ($cp.StartsWith("/") -or ($cp -match '[\\/]\.gemini[\\/]bin[\\/]agy(\.exe)?$') -or (-not (Test-Path -LiteralPath $cp))) {
                $dataObj.cliPath = ""
                $dataChanged = $true
            }
        }
        if ($dataObj.PSObject.Properties.Name -contains "model" -and $dataObj.model) {
            if (([string]$dataObj.model).Trim() -notmatch '^gemini-' -or ([string]$dataObj.model).Trim() -match '^gemini-3\.[0-9]+') {
                $dataObj.model = "gemini-helium-high"
                $dataChanged = $true
            }
        }
        if ($dataChanged) {
            [System.IO.File]::WriteAllText($ObsidianPluginDataJson, (($dataObj | ConvertTo-Json -Depth 10) + "`n"), [System.Text.UTF8Encoding]::new($false))
            Write-Host "  [OK] Normalized Obsidian Antigravity plugin data.json (cross-OS cliPath + v1.6 model)"
        }
    } catch {
        Write-Warning "Could not normalize Obsidian Antigravity data.json: $_"
    }
}

$ObsidianPluginMainJs = Join-Path $ObsidianPluginDir "main.js"
if (Test-Path $ObsidianPluginMainJs) {
    $pluginJsRaw = [System.IO.File]::ReadAllText($ObsidianPluginMainJs, [System.Text.UTF8Encoding]::new($false))
    $patchedJs = $pluginJsRaw
    $patchPairs = @(
        @{
            Target = 'let k=["--hub",`--hub-port=${x}`,`--app_data_dir=${u}`,`--project=${C}`,`--add-dir=${t}`];o&&k.push("--dangerously-skip-permissions"),d&&k.push(`--agent=${d}`);'
            Repl   = 'let k=["--hub",`--hub-port=${x}`,`--app_data_dir=${u}`,`--add-dir=${t}`];'
        },
        @{
            Target = 'resolve(e){if(e&&e.trim().length>0){let o=e.trim();return this.isExecutable(o)?(this.cachedPath=o,this.notFoundUntil=0,o):(this.cachedPath=null,null)}if(this.cachedPath&&this.isExecutable(this.cachedPath))return this.cachedPath;if(Date.now()<this.notFoundUntil)return null;let t=Qt.homedir(),i=process.platform==="win32",s=i?"agy.exe":"agy",r=[U.join(t,".local","bin",s),U.join(t,".local","share","mise","shims",s),U.join(t,".local","share","mise","installs","agy","latest",s),U.join(t,".asdf","shims",s),U.join("/usr","local","bin",s),U.join("/usr","bin",s),U.join("/opt","homebrew","bin",s)];if(i){let o=process.env.LOCALAPPDATA;o&&r.push(U.join(o,"Programs","antigravity",s))}'
            Repl   = 'resolve(e){if(e&&e.trim().length>0){let o=e.trim();if(this.isExecutable(o))return this.cachedPath=o,this.notFoundUntil=0,o}if(this.cachedPath&&this.isExecutable(this.cachedPath))return this.cachedPath;if(Date.now()<this.notFoundUntil)return null;let t=Qt.homedir(),i=process.platform==="win32",s=i?"agy.exe":"agy",r=[U.join(t,".gemini","bin",s),U.join(t,".local","bin",s),U.join(t,".local","share","mise","shims",s),U.join(t,".local","share","mise","installs","agy","latest",s),U.join(t,".asdf","shims",s),U.join("/usr","local","bin",s),U.join("/usr","bin",s),U.join("/opt","homebrew","bin",s)];if(i){let o=process.env.LOCALAPPDATA;o&&(r.push(U.join(o,"agy","bin",s)),r.push(U.join(o,"Programs","antigravity",s)))}'
        },
        @{
            Target = 'l=t.model||r.model||"gemini-3.8-flash-high",u=M(r.hubProfile||"antigravity-obsidian")'
            Repl   = 'l=t.model||r.model||"gemini-helium-high",u=M(r.hubProfile||"antigravity-obsidian")'
        },
        @{
            Target = 'var W={cliPath:"",proxyUrl:"",model:"gemini-3.8-flash-high",hubPort:0,autoStartHub:!1,hubProfile:"antigravity-obsidian",defaultAgent:"",enableVaultRules:!0,customRulesPath:"AGENTS.md",allowUnrestrictedTasks:!1,unrestrictedConfirmed:!1,hubUnrestrictedConfirmed:!1,language:"auto"};function Q(a){let e={...W};if(!a||typeof a!="object")return e;let t=a;if(typeof t.cliPath=="string"&&(e.cliPath=t.cliPath.trim()),typeof t.proxyUrl=="string"&&(e.proxyUrl=t.proxyUrl.trim()),typeof t.model=="string"&&t.model.trim().length>0){let i=t.model.trim();/^gemini-(3\.[167])(-flash|-pro)?(-high|-medium|-low)?$/.test(i)?e.model=W.model:e.model=i}'
            Repl   = 'var W={cliPath:"",proxyUrl:"",model:"gemini-helium-high",hubPort:0,autoStartHub:!1,hubProfile:"antigravity-obsidian",defaultAgent:"",enableVaultRules:!0,customRulesPath:"AGENTS.md",allowUnrestrictedTasks:!1,unrestrictedConfirmed:!1,hubUnrestrictedConfirmed:!1,language:"auto"};function Q(a){let e={...W};if(!a||typeof a!="object")return e;let t=a;if(typeof t.cliPath=="string"&&(e.cliPath=t.cliPath.trim()),typeof t.proxyUrl=="string"&&(e.proxyUrl=t.proxyUrl.trim()),typeof t.model=="string"&&t.model.trim().length>0){let i=t.model.trim();(!/^gemini-/.test(i)||/^gemini-3\.[0-9]+/.test(i))?e.model=W.model:e.model=i}'
        },
        @{
            Target = '/^(gemini-3\.[0-9]+|claude-(sonnet|opus)-4-6|gpt-oss-120b)/.test(i)?e.model=W.model:e.model=i'
            Repl   = '(!/^gemini-/.test(i)||/^gemini-3\.[0-9]+/.test(i))?e.model=W.model:e.model=i'
        },
        @{
            Target = 'control:{type:"dropdown",key:"model",options:{"gemini-3.8-flash-high":n("settings.modelFlash38High"),"gemini-3.8-flash-medium":n("settings.modelFlash38Med"),"gemini-3.8-flash-low":n("settings.modelFlash38Low"),"claude-sonnet-4-6":n("settings.modelClaudeSonnet"),"claude-opus-4-6-thinking":n("settings.modelClaudeOpus"),"gpt-oss-120b-medium":n("settings.modelGptOss")}}}'
            Repl   = 'control:{type:"dropdown",key:"model",options:{"gemini-helium-high":"Gemini Helium (High)","gemini-helium-medium":"Gemini Helium (Medium)","gemini-helium-low":"Gemini Helium (Low)","gemini-4-neon-high":"Gemini Neon (High)","gemini-4-carbon-high":"Gemini Carbon (High)"}}}'
        },
        @{
            Target = ',"claude-sonnet-5-5-high":"Claude Sonnet 5.5 (High)","claude-opus-5-5-high":"Claude Opus 5.5 (High)"'
            Repl   = ''
        }
    )
    foreach ($pair in $patchPairs) {
        if ($patchedJs.Contains($pair.Target)) {
            $patchedJs = $patchedJs.Replace($pair.Target, $pair.Repl)
        }
    }
    if ($patchedJs -ne $pluginJsRaw) {
        [System.IO.File]::WriteAllText($ObsidianPluginMainJs, $patchedJs, [System.Text.UTF8Encoding]::new($false))
        $ErrorActionPreference = "Continue"
        & node --check $ObsidianPluginMainJs 2>&1 | Out-Null
        $chkExit = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
        if ($chkExit -eq 0) {
            Write-Host "  [OK] Patched Obsidian Antigravity plugin (cross-OS cliPath + agy v1.6 compatibility)"
        } else {
            [System.IO.File]::WriteAllText($ObsidianPluginMainJs, $pluginJsRaw, [System.Text.UTF8Encoding]::new($false))
            Write-Warning "Reverted Obsidian Antigravity plugin patch because node --check failed"
        }
    } elseif ($pluginJsRaw.Contains('U.join(t,".gemini","bin",s)') -and $pluginJsRaw.Contains('"gemini-helium-high"')) {
        Write-Host "  [OK] Obsidian Antigravity plugin already patched (cross-OS cliPath + agy v1.6 compatibility)"
    }
}

# Migrate Obsidian desktop obsidian.json if pointing to removed nested obsidian\nobuyukitakahashi path
$ObsidianAppJson = Join-Path $env:APPDATA "obsidian\obsidian.json"
if ((Test-Path $ObsidianAppJson) -and $ObsidianVaultPath -and (Test-Path (Join-Path $ObsidianVaultPath ".obsidian"))) {
    try {
        $obsRaw = Get-Content -Path $ObsidianAppJson -Raw -Encoding UTF8
        $obsObj = $obsRaw | ConvertFrom-Json
        $obsChanged = $false
        if ($obsObj -and $obsObj.vaults) {
            foreach ($prop in $obsObj.vaults.PSObject.Properties) {
                $vp = $prop.Value.path
                if ($vp -and ($vp -match '[\\/]obsidian[\\/]nobuyukitakahashi([\\/]|$)') -and (-not (Test-Path -LiteralPath $vp))) {
                    $prop.Value.path = $ObsidianVaultPath
                    $obsChanged = $true
                }
            }
        }
        if ($obsChanged) {
            $utf8NoBomObs = New-Object System.Text.UTF8Encoding($false)
            [System.IO.File]::WriteAllText($ObsidianAppJson, ($obsObj | ConvertTo-Json -Depth 10 -Compress), $utf8NoBomObs)
            Write-Host "  [OK] Migrated Obsidian desktop vault path in $ObsidianAppJson -> $ObsidianVaultPath"
        }
    } catch {
        Write-Warning "Could not parse $ObsidianAppJson : $_"
    }
}

Write-Host "`n=== [5.5/6] Verifying Official Blender Lab Add-on (bl_ext.user_default.mcp) ==="
if ($DetectedBlenderExe -and (Test-Path $DetectedBlenderExe)) {
    $ErrorActionPreference = "Continue"
    $checkPy = "import bpy, addon_utils; d, s = addon_utils.check('bl_ext.user_default.mcp'); ext_dir = bpy.utils.user_resource('EXTENSIONS'); print('BLENDER_MCP_EXT_STATUS:' + str(d) + '|' + str(s) + '|' + str(bpy.context.preferences.system.use_online_access) + '|' + ext_dir)"
    $checkOut = (& $DetectedBlenderExe --background --online-mode --python-expr $checkPy 2>&1 | Out-String)
    $ErrorActionPreference = "Stop"

    $extInstalled = $false
    $extEnabled = $false
    $onlineEnabled = $false
    $extBaseDir = ""
    if ($checkOut -match 'BLENDER_MCP_EXT_STATUS:(True|False)\|(True|False)\|(True|False)\|([^\r\n]+)') {
        $extEnabled = ($Matches[1] -eq "True")
        $onlineEnabled = ($Matches[3] -eq "True")
        $extBaseDir = $Matches[4].Trim()
        $manifestPath = Join-Path $extBaseDir "user_default\mcp\blender_manifest.toml"
        if (Test-Path $manifestPath) {
            $manifestRaw = Get-Content -Path $manifestPath -Raw -Encoding UTF8
            if ($manifestRaw -match 'maintainer\s*=\s*"Blender Lab"') {
                $extInstalled = $true
            }
        }
    }

    if (-not $extInstalled) {
        Write-Host "  Installing official Blender Lab MCP add-on into Blender..."
        $AddonSrc = $null
        $uvCacheCheckouts = Join-Path $env:LOCALAPPDATA "uv\cache\git-v1\checkouts"
        if (Test-Path $uvCacheCheckouts) {
            $AddonSrc = Get-ChildItem -Path $uvCacheCheckouts -Directory -ErrorAction SilentlyContinue |
                ForEach-Object { Get-ChildItem -Path $_.FullName -Directory -ErrorAction SilentlyContinue } |
                ForEach-Object { Join-Path $_.FullName "addon\blender_mcp_addon" } |
                Where-Object { Test-Path (Join-Path $_ "blender_manifest.toml") } |
                Sort-Object { (Get-Item $_).LastWriteTime } -Descending |
                Select-Object -First 1
        }
        $TempRepoDir = Join-Path $env:TEMP ("blender_mcp_src_" + [System.Guid]::NewGuid().ToString("N"))
        $TempZipPath = Join-Path $env:TEMP ("blender_mcp_ext_" + [System.Guid]::NewGuid().ToString("N") + ".zip")
        try {
            if (-not $AddonSrc) {
                $ErrorActionPreference = "Continue"
                git clone --depth 1 https://projects.blender.org/lab/blender_mcp.git $TempRepoDir 2>&1 | Out-Host
                $ErrorActionPreference = "Stop"
                $candAddon = Join-Path $TempRepoDir "addon\blender_mcp_addon"
                if (Test-Path (Join-Path $candAddon "blender_manifest.toml")) {
                    $AddonSrc = $candAddon
                }
            }
            if ($AddonSrc) {
                $ErrorActionPreference = "Continue"
                & $DetectedBlenderExe --command extension build --source-dir $AddonSrc --output-filepath $TempZipPath 2>&1 | Out-Host
                if (Test-Path $TempZipPath) {
                    & $DetectedBlenderExe --command extension install-file -r user_default -e $TempZipPath 2>&1 | Out-Host
                    $extInstalled = $true
                }
                $ErrorActionPreference = "Stop"
            } else {
                Write-Warning "Could not locate blender_mcp_addon source for extension install."
            }
        } finally {
            if (Test-Path $TempRepoDir) { Remove-Item -Path $TempRepoDir -Recurse -Force -ErrorAction SilentlyContinue }
            if (Test-Path $TempZipPath) { Remove-Item -Path $TempZipPath -Force -ErrorAction SilentlyContinue }
        }
    }

    if ($extInstalled -and (-not $extEnabled -or -not $onlineEnabled)) {
        Write-Host "  Enabling Blender Online Access and bl_ext.user_default.mcp auto-start..."
        $enablePy = "import bpy; bpy.context.preferences.system.use_online_access = True; bpy.ops.preferences.addon_enable(module='bl_ext.user_default.mcp'); p = bpy.context.preferences.addons['bl_ext.user_default.mcp'].preferences; p.host = 'localhost'; p.port = 9876; p.use_autostart = True; bpy.ops.wm.save_userpref(); print('BLENDER_MCP_ENABLED_OK')"
        $ErrorActionPreference = "Continue"
        & $DetectedBlenderExe --background --online-mode --python-expr $enablePy 2>&1 | Out-Host
        $ErrorActionPreference = "Stop"
    } elseif ($extInstalled -and $extEnabled -and $onlineEnabled) {
        Write-Host "  [OK] Official Blender Lab MCP add-on enabled with Online Access ($DetectedBlenderExe)"
    }
} else {
    Write-Host "  [INFO] Blender executable not found on this PC yet; install Blender 5.1+ then re-run sync."
}

Write-Host "`n=== [6/6] Checking NotebookLM & Gemini Notebook Official API Auth Directories ==="
$NotebookLmStateDir = Join-Path $env:LOCALAPPDATA "notebooklm-mcp\Data\browser_state"
if (-not (Test-Path $NotebookLmStateDir)) {
    New-Item -ItemType Directory -Path $NotebookLmStateDir -Force | Out-Null
}
$NotebookLmStateFile = Join-Path $NotebookLmStateDir "state.json"
if (Test-Path $NotebookLmStateFile) {
    Write-Host "  [OK] NotebookLM state.json exists ($NotebookLmStateFile)"
} else {
    Write-Host "  [INFO] NotebookLM state.json not found on this PC yet (run setup_auth when needed)"
}

$GeminiNotebookAuthDir = Join-Path $env:LOCALAPPDATA "gemini-notebook-mcp"
if (-not (Test-Path $GeminiNotebookAuthDir)) {
    New-Item -ItemType Directory -Path $GeminiNotebookAuthDir -Force | Out-Null
}
$GeminiNotebookDriveDir = Join-Path $DriveRoot "_private_backup\gemini-notebook-mcp"
if (-not (Test-Path $GeminiNotebookDriveDir)) {
    New-Item -ItemType Directory -Path $GeminiNotebookDriveDir -Force | Out-Null
}
foreach ($authFileName in @("config.json", "tokens.json")) {
    $localAuthPath = Join-Path $GeminiNotebookAuthDir $authFileName
    $driveAuthPath = Join-Path $GeminiNotebookDriveDir $authFileName
    $hasLocal = Test-Path $localAuthPath
    $hasDrive = Test-Path $driveAuthPath

    if ($hasLocal -and -not $hasDrive) {
        Copy-Item -Path $localAuthPath -Destination $driveAuthPath -Force
        Write-Host "  [OK] Backed up Gemini Notebook $authFileName -> Google Drive (_private_backup)"
    } elseif ($hasDrive -and -not $hasLocal) {
        Copy-Item -Path $driveAuthPath -Destination $localAuthPath -Force
        Write-Host "  [OK] Restored Gemini Notebook $authFileName <- Google Drive (_private_backup)"
    } elseif ($hasLocal -and $hasDrive) {
        $localMtime = (Get-Item $localAuthPath).LastWriteTimeUtc
        $driveMtime = (Get-Item $driveAuthPath).LastWriteTimeUtc
        if ($localMtime -gt $driveMtime.AddSeconds(2)) {
            Copy-Item -Path $localAuthPath -Destination $driveAuthPath -Force
            Write-Host "  [OK] Synced newer local Gemini Notebook $authFileName -> Google Drive"
        } elseif ($driveMtime -gt $localMtime.AddSeconds(2)) {
            Copy-Item -Path $driveAuthPath -Destination $localAuthPath -Force
            Write-Host "  [OK] Synced newer Drive Gemini Notebook $authFileName -> local PC"
        } else {
            Write-Host "  [OK] Gemini Notebook $authFileName in sync ($localAuthPath)"
        }
    }
}
$GeminiNotebookTokensFile = Join-Path $GeminiNotebookAuthDir "tokens.json"
if (-not (Test-Path $GeminiNotebookTokensFile)) {
    Write-Host "  [INFO] Gemini Notebook Official API not authenticated on this PC yet (run: node .agents/mcp/gemini-notebook-mcp/cli.js auth-setup ... && login)"
}

$Ga4AuthDir = Join-Path $env:LOCALAPPDATA "ga4-mcp"
if (-not (Test-Path $Ga4AuthDir)) {
    New-Item -ItemType Directory -Path $Ga4AuthDir -Force | Out-Null
}
$Ga4DriveDir = Join-Path $DriveRoot "_private_backup\ga4-mcp"
if (-not (Test-Path $Ga4DriveDir)) {
    New-Item -ItemType Directory -Path $Ga4DriveDir -Force | Out-Null
}
foreach ($ga4File in @("service-account.json", "config.json")) {
    $localGa4Path = Join-Path $Ga4AuthDir $ga4File
    $driveGa4Path = Join-Path $Ga4DriveDir $ga4File
    $hasLocal = Test-Path $localGa4Path
    $hasDrive = Test-Path $driveGa4Path
    if ($hasLocal -and -not $hasDrive) {
        Copy-Item -Path $localGa4Path -Destination $driveGa4Path -Force
        Write-Host "  [OK] Backed up GA4 $ga4File -> Google Drive (_private_backup)"
    } elseif ($hasDrive -and -not $hasLocal) {
        Copy-Item -Path $driveGa4Path -Destination $localGa4Path -Force
        Write-Host "  [OK] Restored GA4 $ga4File <- Google Drive (_private_backup)"
    } elseif ($hasLocal -and $hasDrive) {
        $localMtime = (Get-Item $localGa4Path).LastWriteTimeUtc
        $driveMtime = (Get-Item $driveGa4Path).LastWriteTimeUtc
        if ($localMtime -gt $driveMtime.AddSeconds(2)) {
            Copy-Item -Path $localGa4Path -Destination $driveGa4Path -Force
            Write-Host "  [OK] Synced newer local GA4 $ga4File -> Google Drive"
        } elseif ($driveMtime -gt $localMtime.AddSeconds(2)) {
            Copy-Item -Path $driveGa4Path -Destination $localGa4Path -Force
            Write-Host "  [OK] Synced newer Drive GA4 $ga4File -> local PC"
        } else {
            Write-Host "  [OK] GA4 $ga4File in sync ($localGa4Path)"
        }
    }
}
if (-not (Test-Path (Join-Path $Ga4AuthDir "service-account.json"))) {
    Write-Host "  [INFO] GA4 service-account.json not configured yet (run: node .agents/mcp/ga4-mcp/cli.js auth-setup --key <path>)"
}

$AdsenseAuthDir = Join-Path $env:LOCALAPPDATA "adsense-mcp"
if (-not (Test-Path $AdsenseAuthDir)) {
    New-Item -ItemType Directory -Path $AdsenseAuthDir -Force | Out-Null
}
$AdsenseDriveDir = Join-Path $DriveRoot "_private_backup\adsense-mcp"
if (-not (Test-Path $AdsenseDriveDir)) {
    New-Item -ItemType Directory -Path $AdsenseDriveDir -Force | Out-Null
}
foreach ($adsFile in @("config.json", "tokens.json")) {
    $localAdsPath = Join-Path $AdsenseAuthDir $adsFile
    $driveAdsPath = Join-Path $AdsenseDriveDir $adsFile
    $hasLocal = Test-Path $localAdsPath
    $hasDrive = Test-Path $driveAdsPath
    if ($hasLocal -and -not $hasDrive) {
        Copy-Item -Path $localAdsPath -Destination $driveAdsPath -Force
        Write-Host "  [OK] Backed up AdSense $adsFile -> Google Drive (_private_backup)"
    } elseif ($hasDrive -and -not $hasLocal) {
        Copy-Item -Path $driveAdsPath -Destination $localAdsPath -Force
        Write-Host "  [OK] Restored AdSense $adsFile <- Google Drive (_private_backup)"
    } elseif ($hasLocal -and $hasDrive) {
        $localMtime = (Get-Item $localAdsPath).LastWriteTimeUtc
        $driveMtime = (Get-Item $driveAdsPath).LastWriteTimeUtc
        if ($localMtime -gt $driveMtime.AddSeconds(2)) {
            Copy-Item -Path $localAdsPath -Destination $driveAdsPath -Force
            Write-Host "  [OK] Synced newer local AdSense $adsFile -> Google Drive"
        } elseif ($driveMtime -gt $localMtime.AddSeconds(2)) {
            Copy-Item -Path $driveAdsPath -Destination $localAdsPath -Force
            Write-Host "  [OK] Synced newer Drive AdSense $adsFile -> local PC"
        } else {
            Write-Host "  [OK] AdSense $adsFile in sync ($localAdsPath)"
        }
    }
}
if (-not (Test-Path (Join-Path $AdsenseAuthDir "tokens.json"))) {
    Write-Host "  [INFO] AdSense API not authenticated yet (run: node .agents/mcp/adsense-mcp/cli.js auth-setup --reuse-gemini-notebook && login)"
}

$GoogleAdsAuthDir = Join-Path $env:LOCALAPPDATA "google-ads-mcp"
if (-not (Test-Path $GoogleAdsAuthDir)) {
    New-Item -ItemType Directory -Path $GoogleAdsAuthDir -Force | Out-Null
}
$GoogleAdsDriveDir = Join-Path $DriveRoot "_private_backup\google-ads-mcp"
if (-not (Test-Path $GoogleAdsDriveDir)) {
    New-Item -ItemType Directory -Path $GoogleAdsDriveDir -Force | Out-Null
}
foreach ($gadsFile in @("config.json", "tokens.json")) {
    $localGadsPath = Join-Path $GoogleAdsAuthDir $gadsFile
    $driveGadsPath = Join-Path $GoogleAdsDriveDir $gadsFile
    $hasLocal = Test-Path $localGadsPath
    $hasDrive = Test-Path $driveGadsPath
    if ($hasLocal -and -not $hasDrive) {
        Copy-Item -Path $localGadsPath -Destination $driveGadsPath -Force
        Write-Host "  [OK] Backed up Google Ads $gadsFile -> Google Drive (_private_backup)"
    } elseif ($hasDrive -and -not $hasLocal) {
        Copy-Item -Path $driveGadsPath -Destination $localGadsPath -Force
        Write-Host "  [OK] Restored Google Ads $gadsFile <- Google Drive (_private_backup)"
    } elseif ($hasLocal -and $hasDrive) {
        $localMtime = (Get-Item $localGadsPath).LastWriteTimeUtc
        $driveMtime = (Get-Item $driveGadsPath).LastWriteTimeUtc
        if ($localMtime -gt $driveMtime.AddSeconds(2)) {
            Copy-Item -Path $localGadsPath -Destination $driveGadsPath -Force
            Write-Host "  [OK] Synced newer local Google Ads $gadsFile -> Google Drive"
        } elseif ($driveMtime -gt $localMtime.AddSeconds(2)) {
            Copy-Item -Path $driveGadsPath -Destination $localGadsPath -Force
            Write-Host "  [OK] Synced newer Drive Google Ads $gadsFile -> local PC"
        } else {
            Write-Host "  [OK] Google Ads $gadsFile in sync ($localGadsPath)"
        }
    }
}
if (-not (Test-Path (Join-Path $GoogleAdsAuthDir "tokens.json"))) {
    Write-Host "  [INFO] Google Ads API not authenticated yet (run: node .agents/mcp/google-ads-mcp/cli.js auth-setup --reuse-gemini-notebook --customer-id <ID> && login)"
}

$DreaminaMcpAuthDir = Join-Path $env:USERPROFILE ".mcp-auth\mcp-remote-v1"
$DreaminaMcpDriveDir = Join-Path $DriveRoot "_private_backup\dreamina-mcp"
if (-not (Test-Path $DreaminaMcpAuthDir)) {
    New-Item -ItemType Directory -Path $DreaminaMcpAuthDir -Force | Out-Null
}
if (-not (Test-Path $DreaminaMcpDriveDir)) {
    New-Item -ItemType Directory -Path $DreaminaMcpDriveDir -Force | Out-Null
}
foreach ($drmFile in @("a5ba835851857da83c08c180d3d5a8ab_client_info.json", "a5ba835851857da83c08c180d3d5a8ab_tokens.json")) {
    $localDrmPath = Join-Path $DreaminaMcpAuthDir $drmFile
    $driveDrmPath = Join-Path $DreaminaMcpDriveDir $drmFile
    $hasLocal = Test-Path $localDrmPath
    $hasDrive = Test-Path $driveDrmPath
    if ($hasLocal -and -not $hasDrive) {
        Copy-Item -Path $localDrmPath -Destination $driveDrmPath -Force
        Write-Host "  [OK] Backed up Dreamina MCP $drmFile -> Google Drive (_private_backup)"
    } elseif ($hasDrive -and -not $hasLocal) {
        Copy-Item -Path $driveDrmPath -Destination $localDrmPath -Force
        Write-Host "  [OK] Restored Dreamina MCP $drmFile <- Google Drive (_private_backup)"
    } elseif ($hasLocal -and $hasDrive) {
        $localMtime = (Get-Item $localDrmPath).LastWriteTimeUtc
        $driveMtime = (Get-Item $driveDrmPath).LastWriteTimeUtc
        if ($localMtime -gt $driveMtime.AddSeconds(2)) {
            Copy-Item -Path $localDrmPath -Destination $driveDrmPath -Force
            Write-Host "  [OK] Synced newer local Dreamina MCP $drmFile -> Google Drive"
        } elseif ($driveMtime -gt $localMtime.AddSeconds(2)) {
            Copy-Item -Path $driveDrmPath -Destination $localDrmPath -Force
            Write-Host "  [OK] Synced newer Drive Dreamina MCP $drmFile -> local PC"
        } else {
            Write-Host "  [OK] Dreamina MCP $drmFile in sync ($localDrmPath)"
        }
    }
}
if (-not (Test-Path (Join-Path $DreaminaMcpAuthDir "a5ba835851857da83c08c180d3d5a8ab_tokens.json"))) {
    Write-Host "  [INFO] Dreamina Official MCP OAuth not completed yet (run: agy plugin enable dreamina-plugin -> approve https://dreamina.capcut.com/ai-tool/mcp-auth)"
}

Write-Host "`n=== [6.5/6] Configuring SessionStart Hook & Auto-Sync Launch Shortcuts ==="
$HooksJsonPath = Join-Path $env:USERPROFILE ".gemini\config\hooks.json"
$SessionHookScript = Join-Path $env:USERPROFILE ".gemini\config\skills\pc-env-sync\scripts\session_start_sync.ps1"
$HooksObj = $null
if (Test-Path $HooksJsonPath) {
    try {
        $rawHooks = Get-Content -Path $HooksJsonPath -Raw -Encoding UTF8
        if ($rawHooks -and $rawHooks.Trim()) {
            $HooksObj = $rawHooks | ConvertFrom-Json
        }
    } catch {
        $HooksObj = $null
    }
}
if (-not $HooksObj) {
    $HooksObj = [PSCustomObject]@{}
}
# Defense #2: Back up and remove high-frequency GitKraken hooks that contend with Google Drive .git/index sync
if ($HooksObj.PSObject.Properties.Name -contains "gitkraken") {
    $HooksBakPath = "$HooksJsonPath.bak_gitkraken"
    if (-not (Test-Path $HooksBakPath) -and (Test-Path $HooksJsonPath)) {
        Copy-Item -Path $HooksJsonPath -Destination $HooksBakPath -Force
    }
    $HooksObj.PSObject.Properties.Remove("gitkraken")
    Write-Host "  [OK] Disabled high-frequency gitkraken hooks to prevent Google Drive .git/index lock contention (backup: $HooksBakPath)"
}
$StopHookScript = Join-Path $env:USERPROFILE ".gemini\config\skills\pc-env-sync\scripts\stop_auth_backup.ps1"
$SessionHookEntry = [PSCustomObject]@{
    SessionStart = @(
        [PSCustomObject]@{
            type    = "command"
            command = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$SessionHookScript`""
            timeout = 15
        }
    )
    Stop = @(
        [PSCustomObject]@{
            type    = "command"
            command = "powershell -NoProfile -ExecutionPolicy Bypass -File `"$StopHookScript`""
            timeout = 15
        }
    )
}
$HooksObj | Add-Member -MemberType NoteProperty -Name "pc-env-sync" -Value $SessionHookEntry -Force
$utf8NoBomHooks = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($HooksJsonPath, ($HooksObj | ConvertTo-Json -Depth 10), $utf8NoBomHooks)
Write-Host "  [OK] Registered SessionStart & Stop hooks in: $HooksJsonPath"

$LaunchScriptGlobal = Join-Path $env:USERPROFILE ".gemini\config\skills\pc-env-sync\scripts\launch_antigravity.ps1"
$FinishScriptGlobal = Join-Path $env:USERPROFILE ".gemini\config\skills\pc-env-sync\scripts\finish_sync.ps1"
$DesktopDir = [Environment]::GetFolderPath("Desktop")
$WshShell = New-Object -ComObject WScript.Shell
$IdeExePath = Join-Path $env:LOCALAPPDATA "Programs\Antigravity IDE\Antigravity IDE.exe"
$AppExePath = Join-Path $env:LOCALAPPDATA "Programs\antigravity\Antigravity.exe"
if (Test-Path $IdeExePath) {
    $lnkPath = Join-Path $DesktopDir "Antigravity IDE (Auto Sync).lnk"
    $sc = $WshShell.CreateShortcut($lnkPath)
    $sc.TargetPath = "powershell.exe"
    $sc.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$LaunchScriptGlobal`" -Target ide"
    $sc.IconLocation = "$IdeExePath,0"
    $sc.Description = "Update agy CLI, run pc-env-sync, and launch Antigravity IDE"
    $sc.Save()
    Write-Host "  [OK] Created launcher shortcut: $lnkPath"
}
if (Test-Path $AppExePath) {
    $lnkPathApp = Join-Path $DesktopDir "Antigravity (Auto Sync).lnk"
    $scApp = $WshShell.CreateShortcut($lnkPathApp)
    $scApp.TargetPath = "powershell.exe"
    $scApp.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$LaunchScriptGlobal`" -Target app"
    $scApp.IconLocation = "$AppExePath,0"
    $scApp.Description = "Update agy CLI, run pc-env-sync, and launch Antigravity"
    $scApp.Save()
    Write-Host "  [OK] Created launcher shortcut: $lnkPathApp"
}
if (Test-Path $FinishScriptGlobal) {
    $lnkFinish = Join-Path $DesktopDir "Antigravity (Finish Sync).lnk"
    $scFin = $WshShell.CreateShortcut($lnkFinish)
    $scFin.TargetPath = "powershell.exe"
    $scFin.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$FinishScriptGlobal`" -PauseOnExit"
    if (Test-Path $IdeExePath) { $scFin.IconLocation = "$IdeExePath,0" } elseif (Test-Path $AppExePath) { $scFin.IconLocation = "$AppExePath,0" }
    $scFin.Description = "Run Git safety check, auto-commit/push, and auth token backup"
    $scFin.Save()
    Write-Host "  [OK] Created finish-sync shortcut: $lnkFinish"
}

# Register OS logon auto-sync (Task Scheduler preferred; falls back to Startup folder shortcut without UAC)
$LogonRegistered = $false
$LogonTaskName = "Antigravity-Startup-EnvSync"
$StartupDir = [Environment]::GetFolderPath("Startup")
$LogonLnkPath = Join-Path $StartupDir "Antigravity-Logon-EnvSync.lnk"
try {
    $ErrorActionPreference = "Continue"
    $taskAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$SessionHookScript`" -LogonMode"
    $taskTrigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
    $taskSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
    Register-ScheduledTask -TaskName $LogonTaskName -Action $taskAction -Trigger $taskTrigger -Settings $taskSettings -Description "Antigravity 4-PC smart env check and sync at user logon" -Force -ErrorAction Stop | Out-Null
    $ErrorActionPreference = "Stop"
    $LogonRegistered = $true
    if (Test-Path $LogonLnkPath) { Remove-Item -Path $LogonLnkPath -Force -ErrorAction SilentlyContinue }
    Write-Host "  [OK] Registered Windows logon Scheduled Task: $LogonTaskName"
} catch {
    $ErrorActionPreference = "Stop"
    if ($StartupDir -and (Test-Path $StartupDir)) {
        $scLogon = $WshShell.CreateShortcut($LogonLnkPath)
        $scLogon.TargetPath = "powershell.exe"
        $scLogon.Arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$SessionHookScript`" -LogonMode"
        $scLogon.WindowStyle = 7
        $scLogon.Description = "Antigravity 4-PC smart env check and sync at user logon"
        $scLogon.Save()
        $LogonRegistered = $true
        Write-Host "  [OK] Registered Windows Startup folder auto-sync shortcut: $LogonLnkPath"
    }
}
if (-not $LogonRegistered) {
    Write-Warning "Could not register Windows logon auto-sync."
}

Write-Host "`n=== [6.8/6] Checking agy CLI, settings.json & Remote Agents / Remote Control Status ==="
$AgyCliSettingsDir = Join-Path $env:USERPROFILE ".gemini\antigravity-cli"
if (-not (Test-Path $AgyCliSettingsDir)) {
    New-Item -ItemType Directory -Path $AgyCliSettingsDir -Force | Out-Null
}
$AgyCliSettingsPath = Join-Path $AgyCliSettingsDir "settings.json"
$cliSettingsObj = [ordered]@{}
$hasSchema = $false
if (Test-Path $AgyCliSettingsPath) {
    try {
        $rawCli = Get-Content -Path $AgyCliSettingsPath -Raw -Encoding UTF8
        if ($rawCli -and $rawCli.Trim()) {
            $parsedCli = $rawCli | ConvertFrom-Json
            if ($parsedCli) {
                foreach ($prop in $parsedCli.PSObject.Properties) {
                    if ($prop.Name -eq '$schema') { $hasSchema = $true }
                    $cliSettingsObj[$prop.Name] = $prop.Value
                }
            }
        }
    } catch {
        $cliSettingsObj = [ordered]@{}
    }
}
if (-not $hasSchema) {
    $orderedCli = [ordered]@{ '$schema' = "https://antigravity.google/schemas/v1/settings.json" }
    foreach ($k in $cliSettingsObj.Keys) {
        $orderedCli[$k] = $cliSettingsObj[$k]
    }
    $utf8NoBomCli = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($AgyCliSettingsPath, ($orderedCli | ConvertTo-Json -Depth 10), $utf8NoBomCli)
    Write-Host "  [OK] Added `$schema to $AgyCliSettingsPath"
} else {
    Write-Host "  [OK] agy CLI settings.json schema configured: $AgyCliSettingsPath"
}

$AgyCandidates = @(
    (Join-Path $env:LOCALAPPDATA "agy\bin\agy.exe"),
    (Join-Path $env:USERPROFILE ".gemini\bin\agy.exe")
) | Where-Object { Test-Path $_ }
$AgyExe = $AgyCandidates | Select-Object -First 1
if (-not $AgyExe) {
    $agyCmd = Get-Command agy -ErrorAction SilentlyContinue
    if ($agyCmd) { $AgyExe = $agyCmd.Source }
}
if ($AgyExe) {
    $ErrorActionPreference = "Continue"
    $agyVerRaw = (& $AgyExe --version 2>&1 | Out-String).Trim()
    $rcStatusRaw = (& $AgyExe remote-control status 2>&1 | Out-String).Trim()
    $ErrorActionPreference = "Stop"
    if ($agyVerRaw -match '(\d+\.\d+\.\d+)') {
        $verObj = [Version]$Matches[1]
        if ($verObj -ge [Version]"1.4.12") {
            Write-Host "  [OK] agy CLI v$($Matches[1]) (--remote-agent ready): $AgyExe"
        } else {
            Write-Host "  [WARN] agy CLI v$($Matches[1]) < 1.4.12; run 'agy update' for --remote-agent support"
        }
    } else {
        Write-Host "  [INFO] agy CLI detected ($AgyExe): $agyVerRaw"
    }
    $rcFirstLine = ($rcStatusRaw -split "`r?`n" | Select-Object -First 2) -join " | "
    if ($rcFirstLine) {
        Write-Host "  [INFO] Remote Control daemon: $rcFirstLine"
    }
} else {
    Write-Host "  [INFO] agy CLI not installed on this PC yet (see https://antigravity.google/docs/getting-started)"
}

Write-Host "`n=== [6.9/6] Syncing Helper Scripts (colab_api.py / nb.py), Auto-Installing clasp/colab/gwscli & Setting Colab Project ==="
$LocalBinDir3Kit = Join-Path $env:USERPROFILE ".local\bin"
if (-not (Test-Path $LocalBinDir3Kit)) {
    New-Item -ItemType Directory -Path $LocalBinDir3Kit -Force | Out-Null
}
$currentUserPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not (($currentUserPath -split ";") | Where-Object { $_.TrimEnd("\") -ieq $LocalBinDir3Kit.TrimEnd("\") })) {
    $newUserPath = if ($currentUserPath) { "$currentUserPath;$LocalBinDir3Kit" } else { $LocalBinDir3Kit }
    [Environment]::SetEnvironmentVariable("Path", $newUserPath, "User")
    $env:Path = "$env:Path;$LocalBinDir3Kit"
    Write-Host "  [OK] Added $LocalBinDir3Kit to User PATH"
}
foreach ($helperName in @("colab_api.py", "nb.py", "banana_image.py", "memory_ctl.py", "web_guidance.py", "ai_capability_radar.py", "design_radar.py", "cascadeur_cli.py")) {
    $helperSrc = Join-Path $WorkspaceRoot ".agents\scripts\$helperName"
    if (Test-Path $helperSrc) {
        Copy-Item -Path $helperSrc -Destination (Join-Path $LocalBinDir3Kit $helperName) -Force
        Write-Host "  [OK] Synced helper script -> $LocalBinDir3Kit\$helperName"
    }
}
$SidecarSrcRoot = Join-Path $WorkspaceRoot ".agents\sidecars"
$SidecarDstRoot = Join-Path $env:USERPROFILE ".gemini\config\sidecars"
if (Test-Path $SidecarSrcRoot) {
    $wsPosix = ($WorkspaceRoot -replace "\\", "/").TrimEnd('/')
    $wsParent = Split-Path -Parent $WorkspaceRoot
    $wsGrandParent = if ($wsParent) { Split-Path -Parent $wsParent } else { "" }
    $gdrivePosix = if ($wsGrandParent) { ($wsGrandParent -replace "\\", "/").TrimEnd('/') } else { "" }
    Get-ChildItem -Path $SidecarSrcRoot -Directory | ForEach-Object {
        $srcJson = Join-Path $_.FullName "sidecar.json"
        if (Test-Path $srcJson) {
            $dstDir = Join-Path $SidecarDstRoot $_.Name
            if (-not (Test-Path $dstDir)) { New-Item -ItemType Directory -Path $dstDir -Force | Out-Null }
            $rawSidecar = [System.IO.File]::ReadAllText($srcJson, [System.Text.UTF8Encoding]::new($false))
            $rawSidecar = [regex]::Replace($rawSidecar, 'G:/[^"/]+(/git/nobuyukitakahashi|/)', {
                param($m)
                if ($m.Groups[1].Value -eq '/git/nobuyukitakahashi') {
                    return $wsPosix
                }
                if ($gdrivePosix) {
                    return ($gdrivePosix + '/')
                }
                return $m.Value
            })
            [System.IO.File]::WriteAllText((Join-Path $dstDir "sidecar.json"), $rawSidecar, [System.Text.UTF8Encoding]::new($false))
            Write-Host "  [OK] Synced scheduled automation template -> $dstDir\sidecar.json (enable in Automations Dashboard)"
        }
    }
}
$claspCmdObj = Get-Command clasp.cmd -ErrorAction SilentlyContinue
if (-not $claspCmdObj) {
    $npmCmdObj = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if ($npmCmdObj) {
        Write-Host "  Installing @google/clasp@3..."
        $ErrorActionPreference = "Continue"
        & $npmCmdObj.Source install -g @google/clasp@3 2>&1 | Out-Null
        $ErrorActionPreference = "Stop"
        $claspCmdObj = Get-Command clasp.cmd -ErrorAction SilentlyContinue
    }
}
if ($claspCmdObj) {
    Write-Host "  [OK] clasp CLI ready: $($claspCmdObj.Source)"
} else {
    Write-Host "  [INFO] clasp CLI not installed (run: npm.cmd install -g @google/clasp@3)"
}
$colabExePath = Join-Path $LocalBinDir3Kit "colab.exe"
if (-not (Test-Path $colabExePath)) {
    $uvCmdObj = Get-Command uv -ErrorAction SilentlyContinue
    if ($uvCmdObj) {
        Write-Host "  Installing google-colab-cli (with keyrings.alt)..."
        $ErrorActionPreference = "Continue"
        & $uvCmdObj.Source tool install --with keyrings.alt google-colab-cli 2>&1 | Out-Null
        $ErrorActionPreference = "Stop"
    }
}
if (Test-Path $colabExePath) {
    Write-Host "  [OK] Google Colab CLI ready: $colabExePath"
} else {
    Write-Host "  [INFO] Google Colab CLI not installed (run: uv tool install --with keyrings.alt google-colab-cli)"
}
$colabCfgPath = Join-Path $env:USERPROFILE ".config\colab-api\config.json"
$colabApiPyPath = Join-Path $LocalBinDir3Kit "colab_api.py"
if ((-not (Test-Path $colabCfgPath)) -and (Test-Path $colabApiPyPath)) {
    $defaultColabProj = "gemini-notebook-mcp-515611"
    $nbCfgLocal = Join-Path $env:LOCALAPPDATA "gemini-notebook-mcp\config.json"
    if (Test-Path $nbCfgLocal) {
        try {
            $nbCfgObj = Get-Content -Path $nbCfgLocal -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($nbCfgObj.project_id) { $defaultColabProj = [string]$nbCfgObj.project_id }
        } catch {}
    }
    $pyCmdObj = Get-Command python -ErrorAction SilentlyContinue
    if ($pyCmdObj) {
        $ErrorActionPreference = "Continue"
        & $pyCmdObj.Source $colabApiPyPath config --project $defaultColabProj 2>&1 | Out-Null
        $ErrorActionPreference = "Stop"
        if (Test-Path $colabCfgPath) {
            Write-Host "  [OK] Configured Colab quota project ($defaultColabProj) -> $colabCfgPath"
        }
    }
} elseif (Test-Path $colabCfgPath) {
    Write-Host "  [OK] Colab quota project config exists: $colabCfgPath"
}
$gwsExePath = Join-Path $LocalBinDir3Kit "gwscli.exe"
$gwsEtagFile = Join-Path $env:USERPROFILE ".gwscli\upstream_etag.txt"
$needGwsInstall = (-not (Test-Path $gwsExePath))
$remoteGwsEtag = ""
$ErrorActionPreference = "Continue"
try {
    $gwsArch = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
    $gwsPlat = if ($gwsArch -eq "ARM64") { "windows_arm64" } else { "windows" }
    $headReq = [System.Net.HttpWebRequest]::Create("https://dl.google.com/workspace-cli/$gwsPlat/gwscli.exe")
    $headReq.Method = "HEAD"
    $headReq.Timeout = 5000
    $headResp = $headReq.GetResponse()
    $remoteGwsEtag = [string]$headResp.Headers["ETag"]
    if ($remoteGwsEtag) { $remoteGwsEtag = $remoteGwsEtag.Trim('"') }
    $headResp.Close()
} catch {}
$ErrorActionPreference = "Stop"
if ((-not $needGwsInstall) -and $remoteGwsEtag) {
    $savedGwsEtag = if (Test-Path $gwsEtagFile) { (Get-Content -Path $gwsEtagFile -Raw -Encoding UTF8).Trim() } else { "" }
    if ($savedGwsEtag -and ($savedGwsEtag -ne $remoteGwsEtag)) {
        Write-Host "  New official gwscli release detected upstream (ETag $savedGwsEtag -> $remoteGwsEtag). Updating..."
        $needGwsInstall = $true
    } elseif (-not $savedGwsEtag) {
        $gwsDirMeta = Split-Path -Parent $gwsEtagFile
        if (-not (Test-Path $gwsDirMeta)) { New-Item -ItemType Directory -Path $gwsDirMeta -Force | Out-Null }
        [System.IO.File]::WriteAllText($gwsEtagFile, $remoteGwsEtag, [System.Text.UTF8Encoding]::new($false))
    }
}
if ($needGwsInstall) {
    Write-Host "  Installing/Updating official Google Workspace CLI (gwscli)..."
    $ErrorActionPreference = "Continue"
    try {
        $env:GWSCLI_INSTALL_DIR = $LocalBinDir3Kit
        $gwsInstallScript = (New-Object Net.WebClient).DownloadString("https://dl.google.com/workspace-cli/install.ps1")
        if ($gwsInstallScript) {
            Invoke-Expression $gwsInstallScript | Out-Null
        }
        if ($remoteGwsEtag -and (Test-Path $gwsExePath)) {
            $gwsDirMeta = Split-Path -Parent $gwsEtagFile
            if (-not (Test-Path $gwsDirMeta)) { New-Item -ItemType Directory -Path $gwsDirMeta -Force | Out-Null }
            [System.IO.File]::WriteAllText($gwsEtagFile, $remoteGwsEtag, [System.Text.UTF8Encoding]::new($false))
        }
    } catch {
        Write-Warning "Could not auto-install/update gwscli: $_"
    }
    $ErrorActionPreference = "Stop"
}
if (Test-Path $gwsExePath) {
    $ErrorActionPreference = "Continue"
    $gwsVerOut = (& $gwsExePath version 2>&1 | Out-String).Trim()
    $gwsAuthOut = (& $gwsExePath auth status 2>&1 | Out-String).Trim()
    $ErrorActionPreference = "Stop"
    Write-Host "  [OK] Google Workspace CLI ready: $gwsExePath ($gwsVerOut)"
    if ($gwsAuthOut -match "No logged in user") {
        Write-Host "  [INFO] gwscli not authenticated on this PC yet (run: gwscli auth setup --oauth_client_file=<json>; gwscli auth login)"
    } elseif ($gwsAuthOut) {
        $gwsAuthFirst = ($gwsAuthOut -split "`r?`n" | Select-Object -First 1)
        Write-Host "  [OK] gwscli auth status: $gwsAuthFirst"
    }
} else {
    Write-Host "  [INFO] gwscli not installed (see .agents/skills/gwscli/SKILL.md)"
}

Write-Host "`n=== [7/7] Reconciling Official Plugins & Running 4-Machine Env Doctor ==="
$DoctorGlobal = Join-Path $env:USERPROFILE ".gemini\config\skills\pc-env-sync\scripts\env_doctor.js"
if (-not (Test-Path $DoctorGlobal)) {
    $DoctorGlobal = Join-Path $WorkspaceRoot ".agents\skills\pc-env-sync\scripts\env_doctor.js"
}
if ($NodeExe -and (Test-Path $DoctorGlobal)) {
    $ErrorActionPreference = "Continue"
    if ($PluginProfile) {
        & $NodeExe $DoctorGlobal plugin-profile $PluginProfile
    } else {
        & $NodeExe $DoctorGlobal reconcile-plugins
    }
    $PostMcpHash = if (Test-Path $PreMcpCfg) { (Get-FileHash -Path $PreMcpCfg -Algorithm SHA256 -ErrorAction SilentlyContinue).Hash } else { "" }
    $recordArgs = @($DoctorGlobal, "record", "--event", "sync", "--workspace", $WorkspaceRoot)
    if ($PreMcpHash -and $PostMcpHash -and ($PreMcpHash -ne $PostMcpHash)) {
        $recordArgs += "--mcp-changed"
        Write-Host "  [INFO] mcp_config.json changed during sync; reload Antigravity to apply."
    }
    & $NodeExe @recordArgs 2>$null | Out-Null
    & $NodeExe $DoctorGlobal check --workspace $WorkspaceRoot
    $ErrorActionPreference = "Stop"
}

Write-Host "`n=== PC Environment Sync Complete (Reload Antigravity if MCP config was updated) ==="
