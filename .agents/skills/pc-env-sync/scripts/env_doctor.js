#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");
const os = require("os");
const crypto = require("crypto");
const { spawnSync } = require("child_process");

const IS_WIN = process.platform === "win32";
const IS_MAC = process.platform === "darwin";
const HOME = os.homedir();
const HOSTNAME = os.hostname();

// ---------- Utilities ----------

function sha256File(filePath) {
  try {
    if (!fs.existsSync(filePath)) return null;
    return crypto.createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
  } catch (_) {
    return null;
  }
}

function readJsonSafe(filePath) {
  try {
    if (!fs.existsSync(filePath)) return null;
    const raw = fs.readFileSync(filePath, "utf8").trim();
    if (!raw) return null;
    return JSON.parse(raw);
  } catch (_) {
    return null;
  }
}

function writeJsonAtomic(filePath, obj) {
  const dir = path.dirname(filePath);
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
  const tmp = `${filePath}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(obj, null, 2) + "\n", "utf8");
  fs.renameSync(tmp, filePath);
}

function runCmd(cmd, args, opts = {}) {
  const res = spawnSync(cmd, args, {
    encoding: "utf8",
    timeout: opts.timeout || 5000,
    windowsHide: true,
    cwd: opts.cwd || undefined,
    env: opts.env || process.env,
  });
  return {
    ok: res.status === 0 && !res.error,
    status: res.status,
    stdout: (res.stdout || "").trim(),
    stderr: (res.stderr || "").trim(),
    error: res.error ? String(res.error.message || res.error) : null,
  };
}

function getEnrichedEnv() {
  const sep = IS_WIN ? ";" : ":";
  const extras = IS_WIN
    ? [
        path.join(HOME, ".gemini", "bin"),
        path.join(HOME, ".local", "bin"),
        path.join(process.env.LOCALAPPDATA || "", "agy", "bin"),
        path.join(process.env.LOCALAPPDATA || "", "Programs", "Git", "cmd"),
        path.join(process.env.ProgramFiles || "C:\\Program Files", "Git", "cmd"),
        path.join(process.env.LOCALAPPDATA || "", "Programs", "nodejs"),
        path.join(process.env.ProgramFiles || "C:\\Program Files", "nodejs"),
        path.join(process.env.APPDATA || "", "npm"),
        path.join(process.env.LOCALAPPDATA || "", "Python", "bin"),
      ]
    : [
        path.join(HOME, ".gemini", "bin"),
        path.join(HOME, ".local", "bin"),
        "/opt/homebrew/bin",
        "/usr/local/bin",
      ];
  const existing = (process.env.PATH || "").split(sep);
  const merged = [...extras.filter((p) => p && fs.existsSync(p) && !existing.includes(p)), ...existing];
  return { ...process.env, PATH: merged.join(sep) };
}

const ENV = getEnrichedEnv();

function whichBin(names) {
  const list = Array.isArray(names) ? names : [names];
  const checker = IS_WIN ? "where.exe" : "which";
  for (const name of list) {
    const r = runCmd(checker, [name], { env: ENV, timeout: 2500 });
    if (r.ok && r.stdout) {
      for (const line of r.stdout.split(/\r?\n/)) {
        const cand = line.trim();
        if (cand && fs.existsSync(cand)) return cand;
      }
    }
  }
  return null;
}

function getLocalStateDir() {
  if (IS_WIN) {
    return path.join(process.env.LOCALAPPDATA || path.join(HOME, "AppData", "Local"), "agy");
  }
  if (IS_MAC) {
    return path.join(HOME, "Library", "Application Support", "agy");
  }
  return path.join(HOME, ".local", "state", "agy");
}

function getAppAuthBaseDir() {
  if (IS_WIN) {
    return process.env.LOCALAPPDATA || path.join(HOME, "AppData", "Local");
  }
  if (IS_MAC) {
    return path.join(HOME, "Library", "Application Support");
  }
  return path.join(HOME, ".config");
}

function isAgyWorkspace(dir) {
  if (!dir) return false;
  try {
    return (
      fs.existsSync(path.join(dir, ".agents", "skills", "pc-env-sync", "SKILL.md")) &&
      fs.existsSync(path.join(dir, ".git"))
    );
  } catch (_) {
    return false;
  }
}

function resolveWorkspaceRoot(explicitPath) {
  const candidates = [];
  if (explicitPath) candidates.push(explicitPath);
  if (process.env.AGY_WORKSPACE_ROOT) candidates.push(process.env.AGY_WORKSPACE_ROOT);

  // Relative to this script: .agents/skills/pc-env-sync/scripts/env_doctor.js
  candidates.push(path.resolve(__dirname, "..", "..", "..", ".."));

  // Walk up from cwd
  let cur = process.cwd();
  for (let i = 0; i < 8; i++) {
    candidates.push(cur);
    const parent = path.dirname(cur);
    if (!parent || parent === cur) break;
    cur = parent;
  }

  // Extract from mcp_config.json
  for (const cfg of [
    path.join(HOME, ".gemini", "antigravity", "mcp_config.json"),
    path.join(HOME, ".gemini", "config", "mcp_config.json"),
  ]) {
    const j = readJsonSafe(cfg);
    if (j && j.mcpServers) {
      for (const srv of Object.values(j.mcpServers)) {
        for (const a of srv.args || []) {
          if (typeof a === "string") {
            const m = a.match(/^(.+?)[\\/]\.agents[\\/]mcp[\\/]/);
            if (m) candidates.push(m[1]);
          }
        }
      }
    }
  }

  // Common Drive paths on Win & Mac
  if (IS_WIN) {
    for (const letter of ["G", "H", "I", "D", "E", "F"]) {
      candidates.push(`${letter}:\\マイドライブ\\git\\nobuyukitakahashi`);
      candidates.push(`${letter}:\\My Drive\\git\\nobuyukitakahashi`);
    }
  } else if (IS_MAC) {
    const cs = path.join(HOME, "Library", "CloudStorage");
    if (fs.existsSync(cs)) {
      try {
        for (const ent of fs.readdirSync(cs)) {
          if (ent.startsWith("GoogleDrive-")) {
            candidates.push(path.join(cs, ent, "マイドライブ", "git", "nobuyukitakahashi"));
            candidates.push(path.join(cs, ent, "My Drive", "git", "nobuyukitakahashi"));
          }
        }
      } catch (_) {}
    }
  }

  for (const cand of candidates) {
    if (isAgyWorkspace(cand)) return path.resolve(cand);
  }
  return null;
}

function resolveDriveRoot(workspaceRoot) {
  if (!workspaceRoot) return null;
  const parent2 = path.resolve(workspaceRoot, "..", "..");
  if (fs.existsSync(path.join(parent2, "_private_backup")) || fs.existsSync(path.join(parent2, "git"))) {
    return parent2;
  }
  return null;
}

function getAuthTargets(driveRoot) {
  const localBase = getAppAuthBaseDir();
  const driveBase = driveRoot ? path.join(driveRoot, "_private_backup") : null;
  const specs = [
    { app: "gemini-notebook-mcp", file: "config.json", keys: [], label: "Gemini Notebook config" },
    { app: "gemini-notebook-mcp", file: "tokens.json", keys: ["refresh_token", "access_token"], label: "Gemini Notebook auth" },
    { app: "ga4-mcp", file: "service-account.json", keys: ["private_key", "client_email"], label: "GA4 service account" },
    { app: "ga4-mcp", file: "config.json", keys: [], label: "GA4 config" },
    { app: "adsense-mcp", file: "config.json", keys: [], label: "AdSense config" },
    { app: "adsense-mcp", file: "tokens.json", keys: ["refresh_token", "access_token"], label: "AdSense auth" },
    { app: "google-ads-mcp", file: "config.json", keys: [], label: "Google Ads config" },
    { app: "google-ads-mcp", file: "tokens.json", keys: ["refresh_token", "access_token"], label: "Google Ads auth" },
  ];
  return specs.map((s) => ({
    ...s,
    localPath: path.join(localBase, s.app, s.file),
    drivePath: driveBase ? path.join(driveBase, s.app, s.file) : null,
  }));
}

function isValidAuthJson(filePath, anyKeys) {
  const obj = readJsonSafe(filePath);
  if (!obj || typeof obj !== "object") return false;
  if (!anyKeys || anyKeys.length === 0) return true;
  return anyKeys.some((k) => Boolean(obj[k]));
}

function getAgyVersion() {
  const agyBin = whichBin(IS_WIN ? ["agy.exe", "agy"] : ["agy"]);
  if (!agyBin) return { installed: false, path: null, version: null };
  const r = runCmd(agyBin, ["--version"], { env: ENV, timeout: 4000 });
  const m = (r.stdout || r.stderr || "").match(/(\d+\.\d+\.\d+)/);
  return { installed: true, path: agyBin, version: m ? m[1] : (r.stdout.split(/\r?\n/)[0] || "unknown") };
}

function listWorkspaceSkills(workspaceRoot) {
  const dir = path.join(workspaceRoot, ".agents", "skills");
  if (!fs.existsSync(dir)) return [];
  try {
    return fs
      .readdirSync(dir, { withFileTypes: true })
      .filter((d) => d.isDirectory() && fs.existsSync(path.join(dir, d.name, "SKILL.md")))
      .map((d) => d.name)
      .sort();
  } catch (_) {
    return [];
  }
}

// ---------- Core Preflight Check ----------

function runDoctor(opts = {}) {
  const nowIso = new Date().toISOString();
  const workspaceRoot = resolveWorkspaceRoot(opts.workspace);
  const driveRoot = resolveDriveRoot(workspaceRoot);
  const localStateDir = getLocalStateDir();
  const localStatePath = path.join(localStateDir, "fleet_local_state.json");
  const localState = readJsonSafe(localStatePath) || {};

  const checks = [];
  const syncReasons = [];
  const warnings = [];
  const errors = [];

  function addCheck(id, status, detail) {
    checks.push({ id, status, detail });
    if (status === "WARN") warnings.push(`${id}: ${detail}`);
    if (status === "FAIL") errors.push(`${id}: ${detail}`);
  }

  // 1. Workspace & Drive
  if (workspaceRoot) {
    addCheck("workspace", "OK", workspaceRoot);
  } else {
    addCheck("workspace", "FAIL", "nobuyukitakahashi workspace not detected (Google Drive unmounted?)");
  }

  const driveBackupDir = driveRoot ? path.join(driveRoot, "_private_backup") : null;
  const hasDriveBackup = Boolean(driveBackupDir && fs.existsSync(driveBackupDir));
  if (hasDriveBackup) {
    addCheck("drive_backup", "OK", driveBackupDir);
  } else {
    addCheck("drive_backup", "WARN", "Google Drive _private_backup not found (offline or unmounted)");
  }

  // 2. Core AGY CLI & Toolchain
  const agy = getAgyVersion();
  if (agy.installed) {
    addCheck("agy_cli", "OK", `v${agy.version} (${agy.path})`);
  } else {
    addCheck("agy_cli", "FAIL", "agy CLI not found in PATH");
  }

  const gitBin = whichBin(IS_WIN ? ["git.exe", "git"] : ["git"]);
  if (gitBin) {
    const gv = runCmd(gitBin, ["--version"], { env: ENV, timeout: 3000 });
    addCheck("git", "OK", gv.stdout || gitBin);
  } else {
    addCheck("git", "FAIL", "git not found");
  }

  addCheck("node", "OK", `${process.version} (${process.execPath})`);

  const pyBin = whichBin(IS_WIN ? ["python.exe", "python", "py.exe"] : ["python3", "python"]);
  addCheck("python", pyBin ? "OK" : "WARN", pyBin || "python not found");

  const gwsBin = whichBin(IS_WIN ? ["gwscli.exe", "gwscli"] : ["gwscli"]);
  if (gwsBin) {
    addCheck("gwscli", "OK", gwsBin);
  } else {
    addCheck("gwscli", "WARN", "gwscli not installed (will auto-install on sync)");
    syncReasons.push("gwscli_missing");
  }

  const hasGeminiKey = Boolean(process.env.GEMINI_API_KEY && process.env.GEMINI_API_KEY.trim().length > 10);
  addCheck("gemini_api_key", hasGeminiKey ? "OK" : "WARN", hasGeminiKey ? "set in env" : "GEMINI_API_KEY env var not set on this PC");

  const sshKeys = ["id_ed25519", "id_rsa", "id_ecdsa"].filter((k) => fs.existsSync(path.join(HOME, ".ssh", k)));
  if (sshKeys.length > 0) {
    addCheck("ssh_key", "OK", sshKeys.join(", "));
  } else {
    addCheck("ssh_key", "WARN", "No SSH private key in ~/.ssh (restore via ssh_vault.js restore)");
  }

  // 3. Global Config, Master Rules, Skills, Agents, Plugins, Hooks, MCP Config
  const globalCfgDir = path.join(HOME, ".gemini", "config");
  const wsRule = workspaceRoot ? path.join(workspaceRoot, ".agents", "plugins", "global-master-rules", "rules", "AGENTS.md") : null;
  const glRule = path.join(globalCfgDir, "plugins", "global-master-rules", "rules", "AGENTS.md");
  const wsRuleHash = wsRule ? sha256File(wsRule) : null;
  const glRuleHash = sha256File(glRule);
  if (wsRuleHash && glRuleHash && wsRuleHash === glRuleHash) {
    addCheck("master_rules", "OK", "global-master-rules in sync with workspace");
  } else if (wsRuleHash) {
    addCheck("master_rules", "WARN", glRuleHash ? "global-master-rules drifted from workspace" : "global-master-rules not synced locally");
    syncReasons.push("master_rules_drift");
  }

  if (workspaceRoot) {
    const wsSkills = listWorkspaceSkills(workspaceRoot);
    const missingSkills = wsSkills.filter((s) => !fs.existsSync(path.join(globalCfgDir, "skills", s, "SKILL.md")));
    if (missingSkills.length === 0) {
      addCheck("skills_sync", "OK", `${wsSkills.length}/${wsSkills.length} workspace skills synced`);
    } else {
      addCheck("skills_sync", "WARN", `${missingSkills.length} skill(s) missing in ~/.gemini/config/skills (${missingSkills.slice(0, 4).join(", ")})`);
      syncReasons.push("skills_missing");
    }

    const wsAgentsDir = path.join(workspaceRoot, ".agents", "agents");
    if (fs.existsSync(wsAgentsDir)) {
      const wsAgents = fs.readdirSync(wsAgentsDir).filter((f) => f.endsWith(".md"));
      const driftedAgents = wsAgents.filter((f) => sha256File(path.join(wsAgentsDir, f)) !== sha256File(path.join(globalCfgDir, "agents", f)));
      if (driftedAgents.length === 0) {
        addCheck("agents_sync", "OK", `${wsAgents.length}/${wsAgents.length} custom agents synced`);
      } else {
        addCheck("agents_sync", "WARN", `${driftedAgents.length} agent(s) missing/drifted (${driftedAgents.join(", ")})`);
        syncReasons.push("agents_drift");
      }
    }
  }

  // Official plugin governance check (read-only on ~/.gemini/config/config.json; never prints secrets)
  const agyConfig = readJsonSafe(path.join(globalCfgDir, "config.json")) || {};
  const installedPlugins = agyConfig.plugins && typeof agyConfig.plugins === "object" ? agyConfig.plugins : {};
  const requiredOnPlugins = [
    "global-master-rules",
    "gdocs",
    "gsheets",
  ];
  const recommendedOffPlugins = [
    "canva",
    "figma",
    "neon-db-plugin",
    "blender-live-plugin",
    "meshy",
    "chrome-devtools-plugin",
    "gemini-api",
    "google-antigravity-sdk",
    "google-developer-knowledge",
    "robotics",
    "cloudflare",
    "data-agent-kit-plugin",
    "gcalendar",
    "gdrive",
    "gmail",
    "gslides",
    "flutter",
    "firebase",
    "chemistry",
    "genomics",
    "scientific-literature",
    "structural-biology",
    "science-overview",
    "android-cli-plugin",
    "google-health-developer",
    "google-home-developer",
    "google_maps_platform",
    "modern-web-guidance-plugin",
  ];
  const missingCorePlugins = requiredOnPlugins.filter((p) => {
    const entry = installedPlugins[p];
    const dirExists = fs.existsSync(path.join(globalCfgDir, "plugins", p));
    if (!entry && !dirExists) return true;
    return entry && entry.enabled === false;
  });
  const enabledHeavyPlugins = recommendedOffPlugins.filter((p) => {
    const entry = installedPlugins[p];
    const dirExists = fs.existsSync(path.join(globalCfgDir, "plugins", p));
    if (entry) return entry.enabled !== false;
    return dirExists;
  });
  if (missingCorePlugins.length === 0 && enabledHeavyPlugins.length === 0) {
    addCheck("plugins_gov", "OK", `${requiredOnPlugins.length} core plugins active, budget-heavy plugins disabled`);
  } else {
    const parts = [];
    if (missingCorePlugins.length) parts.push(`missing/disabled=${missingCorePlugins.join(",")}`);
    if (enabledHeavyPlugins.length) parts.push(`should_disable=${enabledHeavyPlugins.join(",")}`);
    addCheck("plugins_gov", "WARN", parts.join("; "));
    syncReasons.push("plugins_drift");
  }

  const hooksPath = path.join(globalCfgDir, "hooks.json");
  const hooksObj = readJsonSafe(hooksPath);
  const hasPcSyncHook = Boolean(hooksObj && hooksObj["pc-env-sync"] && hooksObj["pc-env-sync"].SessionStart && hooksObj["pc-env-sync"].Stop);
  const hasGitKrakenHook = Boolean(hooksObj && Object.prototype.hasOwnProperty.call(hooksObj, "gitkraken"));
  if (hasPcSyncHook && !hasGitKrakenHook) {
    addCheck("hooks_json", "OK", "SessionStart/Stop registered, gitkraken hook disabled");
  } else {
    const issue = !hasPcSyncHook ? "pc-env-sync hooks missing" : "conflicting gitkraken hook active";
    addCheck("hooks_json", "WARN", issue);
    syncReasons.push("hooks_drift");
  }

  const mcpCfgPath = path.join(globalCfgDir, "mcp_config.json");
  const mcpObj = readJsonSafe(mcpCfgPath);
  const mcpHash = sha256File(mcpCfgPath);
  if (mcpObj && mcpObj.mcpServers) {
    const coreServers = ["notebooklm-research"];
    const srvNames = Object.keys(mcpObj.mcpServers);
    const missingSrvs = coreServers.filter((s) => !mcpObj.mcpServers[s]);
    const bloatedSrvs = srvNames.filter((s) => !coreServers.includes(s));
    const brokenScripts = [];
    for (const [name, def] of Object.entries(mcpObj.mcpServers)) {
      const firstArg = Array.isArray(def.args) ? def.args[0] : null;
      if (typeof firstArg === "string" && /[\\/]\.agents[\\/]mcp[\\/]/.test(firstArg) && !fs.existsSync(firstArg)) {
        brokenScripts.push(name);
      }
    }
    if (missingSrvs.length === 0 && brokenScripts.length === 0 && bloatedSrvs.length === 0) {
      addCheck("mcp_config", "OK", `JIT core MCP active (${srvNames.join(",")}); zero idle MCP bloat`);
    } else {
      const parts = [];
      if (missingSrvs.length) parts.push(`missing=${missingSrvs.join(",")}`);
      if (bloatedSrvs.length) parts.push(`non_core_bloat=${bloatedSrvs.join(",")}`);
      if (brokenScripts.length) parts.push(`broken_path=${brokenScripts.join(",")}`);
      addCheck("mcp_config", "WARN", parts.join("; "));
      syncReasons.push("mcp_config_drift");
    }
  } else {
    addCheck("mcp_config", "WARN", "mcp_config.json missing or invalid");
    syncReasons.push("mcp_config_missing");
  }

  // Check if MCP config changed since last AGY startup recorded on this PC
  const mcpReloadNeeded = Boolean(localState.mcpReloadNeeded);
  if (mcpReloadNeeded) {
    addCheck("mcp_reload", "WARN", "mcp_config.json was updated during/after startup; reload Antigravity to activate");
  }

  // 4. OS Logon Auto-Sync registration check
  let logonRegistered = false;
  if (IS_WIN) {
    const startupLnk = path.join(
      process.env.APPDATA || path.join(HOME, "AppData", "Roaming"),
      "Microsoft",
      "Windows",
      "Start Menu",
      "Programs",
      "Startup",
      "Antigravity-Logon-EnvSync.lnk"
    );
    const taskCheck = runCmd("schtasks.exe", ["/Query", "/TN", "Antigravity-Startup-EnvSync"], { env: ENV, timeout: 2500 });
    logonRegistered = taskCheck.ok || fs.existsSync(startupLnk);
  } else if (IS_MAC) {
    const plist = path.join(HOME, "Library", "LaunchAgents", "com.antigravity.pc-env-sync.plist");
    logonRegistered = fs.existsSync(plist);
  }
  if (logonRegistered) {
    addCheck("logon_autosync", "OK", IS_WIN ? "Windows logon auto-sync registered" : "macOS LaunchAgent registered");
  } else {
    addCheck("logon_autosync", "WARN", "OS logon auto-sync not registered yet (will register on sync)");
    syncReasons.push("logon_autosync_missing");
  }

  // 5. Auth tokens sync status (local vs Drive _private_backup)
  const authTargets = getAuthTargets(driveRoot);
  let driveAuthNewerCount = 0;
  let missingLocalAuth = [];
  for (const t of authTargets) {
    const localOk = isValidAuthJson(t.localPath, t.keys);
    const driveOk = t.drivePath ? isValidAuthJson(t.drivePath, t.keys) : false;
    if (driveOk && !localOk) {
      driveAuthNewerCount++;
    } else if (driveOk && localOk) {
      try {
        const lm = fs.statSync(t.localPath).mtimeMs;
        const dm = fs.statSync(t.drivePath).mtimeMs;
        if (dm - lm > 2000) driveAuthNewerCount++;
      } catch (_) {}
    } else if (!localOk && !driveOk && t.keys.length > 0) {
      missingLocalAuth.push(t.label);
    }
  }
  if (driveAuthNewerCount > 0) {
    addCheck("auth_sync", "WARN", `${driveAuthNewerCount} newer auth file(s) available in Google Drive _private_backup`);
    syncReasons.push("drive_auth_newer");
  } else if (missingLocalAuth.length > 0) {
    addCheck("auth_sync", "WARN", `unauthenticated: ${missingLocalAuth.join(", ")}`);
  } else {
    addCheck("auth_sync", "OK", "all backed-up API auth tokens in sync");
  }

  // 6. Git health + optional fetch + remote behind check
  let gitHead = null;
  let dirtyCount = 0;
  let behindCount = 0;
  let aheadCount = 0;
  let hasIndexLock = false;

  if (workspaceRoot && gitBin) {
    hasIndexLock = fs.existsSync(path.join(workspaceRoot, ".git", "index.lock"));
    if (hasIndexLock) {
      addCheck("git_health", "FAIL", ".git/index.lock detected! Do NOT commit; recover via git reset");
    } else {
      const h = runCmd(gitBin, ["-C", workspaceRoot, "rev-parse", "--short", "HEAD"], { env: ENV, timeout: 3000 });
      gitHead = h.ok ? h.stdout : null;
      const st = runCmd(gitBin, ["-C", workspaceRoot, "status", "--porcelain"], { env: ENV, timeout: 4000 });
      dirtyCount = st.ok && st.stdout ? st.stdout.split(/\r?\n/).filter(Boolean).length : 0;

      if (opts.fetch) {
        runCmd(gitBin, ["-C", workspaceRoot, "fetch", "--quiet", "origin", "main"], { env: ENV, timeout: 8000 });
      }
      const beh = runCmd(gitBin, ["-C", workspaceRoot, "rev-list", "--count", "HEAD..origin/main"], { env: ENV, timeout: 3000 });
      const ahd = runCmd(gitBin, ["-C", workspaceRoot, "rev-list", "--count", "origin/main..HEAD"], { env: ENV, timeout: 3000 });
      behindCount = beh.ok && /^\d+$/.test(beh.stdout) ? parseInt(beh.stdout, 10) : 0;
      aheadCount = ahd.ok && /^\d+$/.test(ahd.stdout) ? parseInt(ahd.stdout, 10) : 0;

      if (behindCount > 0) {
        addCheck("git_sync", "WARN", `behind origin/main by ${behindCount} commit(s) (HEAD=${gitHead})`);
        syncReasons.push("git_behind_origin");
      } else {
        const extra = [];
        if (dirtyCount > 0) extra.push(`dirty=${dirtyCount}`);
        if (aheadCount > 0) extra.push(`ahead=${aheadCount}`);
        addCheck("git_sync", "OK", `HEAD=${gitHead || "unknown"}${extra.length ? " (" + extra.join(", ") + ")" : " (up to date)"}`);
      }
    }
  }

  // 7. 4-Machine Fleet Status & Active Conflict Guard
  const fleetDir = hasDriveBackup ? path.join(driveBackupDir, "fleet") : null;
  const activePath = fleetDir ? path.join(fleetDir, "active_machine.json") : null;
  const fleetPath = fleetDir ? path.join(fleetDir, "fleet_status.json") : null;
  const activeInfo = activePath ? readJsonSafe(activePath) : null;
  const fleetInfo = fleetPath ? readJsonSafe(fleetPath) : null;

  let conflictWarning = null;
  if (activeInfo && activeInfo.hostname && activeInfo.hostname !== HOSTNAME) {
    const updatedMs = Date.parse(activeInfo.updatedAt || "");
    const ageHours = Number.isFinite(updatedMs) ? (Date.now() - updatedMs) / 3600000 : 999;
    if (activeInfo.event === "active" && ageHours < 18) {
      conflictWarning = `Another PC (${activeInfo.hostname}, ${activeInfo.platform}) was active ${ageHours.toFixed(1)}h ago without finish_sync (HEAD=${activeInfo.gitHead || "?"})`;
      addCheck("fleet_conflict", "WARN", conflictWarning);
    } else {
      addCheck("fleet_conflict", "OK", `Last PC ${activeInfo.hostname} finished cleanly (${activeInfo.gitHead || "?"})`);
    }
    if (activeInfo.gitHead && gitHead && activeInfo.gitHead !== gitHead && localState.lastSyncedHead !== activeInfo.gitHead) {
      syncReasons.push("other_machine_updated");
    }
  } else {
    addCheck("fleet_conflict", "OK", "No competing active PC detected");
  }

  if (!localState.lastSyncedAt) {
    syncReasons.push("never_synced_on_this_pc");
  } else if (fleetInfo && fleetInfo.machines) {
    const mySyncMs = Date.parse(localState.lastSyncedAt || "") || 0;
    for (const [host, m] of Object.entries(fleetInfo.machines)) {
      if (host === HOSTNAME) continue;
      const otherMs = Date.parse(m.lastSyncedAt || "") || 0;
      if (otherMs > mySyncMs + 5000 && m.gitHead && m.gitHead !== localState.lastSyncedHead) {
        if (!syncReasons.includes("other_machine_updated")) {
          syncReasons.push("other_machine_updated");
        }
      }
    }
  }

  // Deduplicate syncReasons
  const uniqueReasons = [...new Set(syncReasons)];
  const summary = {
    ok: checks.filter((c) => c.status === "OK").length,
    warn: checks.filter((c) => c.status === "WARN").length,
    fail: checks.filter((c) => c.status === "FAIL").length,
  };

  return {
    timestamp: nowIso,
    hostname: HOSTNAME,
    platform: process.platform,
    osRelease: os.release(),
    workspaceRoot,
    driveRoot,
    agyVersion: agy.version,
    gitHead,
    dirtyCount,
    behindCount,
    aheadCount,
    hasIndexLock,
    mcpHash,
    mcpReloadNeeded,
    conflictWarning,
    needsSync: uniqueReasons.length > 0 && !hasIndexLock,
    syncReasons: uniqueReasons,
    summary,
    checks,
    fleetMachines: fleetInfo && fleetInfo.machines ? fleetInfo.machines : {},
    localState,
  };
}

function recordFleetEvent(event, opts = {}) {
  const report = runDoctor({ workspace: opts.workspace, fetch: false });
  const nowIso = new Date().toISOString();
  const localStateDir = getLocalStateDir();
  const localStatePath = path.join(localStateDir, "fleet_local_state.json");
  const prevLocal = readJsonSafe(localStatePath) || {};

  const nextLocal = {
    ...prevLocal,
    hostname: HOSTNAME,
    platform: process.platform,
    lastEvent: event,
    lastEventAt: nowIso,
    gitHead: report.gitHead,
  };

  if (event === "sync") {
    const prevHash = prevLocal.mcpHash || null;
    const mcpChanged = Boolean(opts.mcpChanged || (prevHash && report.mcpHash && prevHash !== report.mcpHash));
    nextLocal.lastSyncedAt = nowIso;
    nextLocal.lastSyncedHead = report.gitHead;
    nextLocal.mcpHash = report.mcpHash;
    nextLocal.mcpReloadNeeded = opts.fromLauncher ? false : mcpChanged;
  } else if (event === "launcher_start") {
    nextLocal.mcpHash = report.mcpHash;
    nextLocal.mcpReloadNeeded = false;
  } else if (event === "start") {
    // Keep mcpReloadNeeded flag if a background sync just set it
    if (!nextLocal.mcpHash && report.mcpHash) nextLocal.mcpHash = report.mcpHash;
  } else if (event === "finish") {
    nextLocal.lastFinishedAt = nowIso;
    nextLocal.lastSyncedHead = report.gitHead;
    nextLocal.mcpReloadNeeded = false;
  }

  try {
    writeJsonAtomic(localStatePath, nextLocal);
  } catch (_) {}

  if (report.driveRoot) {
    const fleetDir = path.join(report.driveRoot, "_private_backup", "fleet");
    if (fs.existsSync(path.join(report.driveRoot, "_private_backup"))) {
      try {
        const fleetPath = path.join(fleetDir, "fleet_status.json");
        const fleetObj = readJsonSafe(fleetPath) || { version: 1, machines: {} };
        if (!fleetObj.machines || typeof fleetObj.machines !== "object") fleetObj.machines = {};
        const prevMachine = fleetObj.machines[HOSTNAME] || {};
        fleetObj.machines[HOSTNAME] = {
          hostname: HOSTNAME,
          platform: process.platform,
          osRelease: os.release(),
          agyVersion: report.agyVersion || prevMachine.agyVersion || null,
          gitHead: report.gitHead || prevMachine.gitHead || null,
          dirtyCount: report.dirtyCount,
          lastEvent: event,
          lastSeenAt: nowIso,
          lastSyncedAt: event === "sync" ? nowIso : (prevMachine.lastSyncedAt || null),
          lastFinishedAt: event === "finish" ? nowIso : (prevMachine.lastFinishedAt || null),
          doctorSummary: report.summary,
        };
        fleetObj.updatedAt = nowIso;
        writeJsonAtomic(fleetPath, fleetObj);

        const activePath = path.join(fleetDir, "active_machine.json");
        const activeEvent = event === "finish" ? "finished" : "active";
        writeJsonAtomic(activePath, {
          hostname: HOSTNAME,
          platform: process.platform,
          event: activeEvent,
          gitHead: report.gitHead,
          dirtyCount: report.dirtyCount,
          updatedAt: nowIso,
        });
      } catch (_) {}
    }
  }

  return { ok: true, event, hostname: HOSTNAME, gitHead: report.gitHead, localState: nextLocal };
}

function printHumanReport(report) {
  console.log("============================================================");
  console.log(`  Antigravity Env Doctor (${report.hostname} / ${report.platform})`);
  console.log("============================================================");
  for (const c of report.checks) {
    const tag = c.status === "OK" ? "[OK]  " : c.status === "WARN" ? "[WARN]" : "[FAIL]";
    console.log(`  ${tag} ${c.id.padEnd(16)} ${c.detail}`);
  }
  console.log("------------------------------------------------------------");
  console.log(
    `  Summary : OK=${report.summary.ok}  WARN=${report.summary.warn}  FAIL=${report.summary.fail}  needsSync=${report.needsSync}`
  );
  if (report.syncReasons.length > 0) {
    console.log(`  Reasons : ${report.syncReasons.join(", ")}`);
  }
  const hosts = Object.keys(report.fleetMachines || {});
  if (hosts.length > 0) {
    console.log("  Fleet   :");
    for (const h of hosts.sort()) {
      const m = report.fleetMachines[h];
      const mark = h === report.hostname ? "*" : " ";
      console.log(
        `    ${mark} ${h.padEnd(20)} (${m.platform}) HEAD=${(m.gitHead || "?").padEnd(8)} event=${(m.lastEvent || "?").padEnd(8)} seen=${(m.lastSeenAt || "").slice(0, 19)}`
      );
    }
  }
  console.log("============================================================");
}

function buildHookOutput(report, bgSyncTriggered) {
  const notices = [];
  if (report.hasIndexLock) {
    notices.push("CRITICAL: `.git/index.lock` が残留しています。コミットせず復旧してください。");
  }
  if (report.conflictWarning) {
    notices.push(`WARN: ${report.conflictWarning}（Google Drive同期衝突に注意）`);
  }
  if (bgSyncTriggered) {
    const reasonText = report.syncReasons.length > 0 ? report.syncReasons.join(", ") : "remote/local update";
    notices.push(`AUTO-SYNC: 環境差分（${reasonText}）を検知し、バックグラウンドで pc-env-sync を起動しました。`);
  }
  if (report.mcpReloadNeeded) {
    notices.push("RELOAD: `mcp_config.json` が更新されています。反映するには Antigravity をリロードしてください。");
  }
  const criticalFails = report.checks.filter((c) => c.status === "FAIL" && c.id !== "git_health");
  for (const f of criticalFails) {
    notices.push(`FAIL (${f.id}): ${f.detail}`);
  }
  const keyWarn = report.checks.find((c) => c.id === "gemini_api_key" && c.status === "WARN");
  if (keyWarn) {
    notices.push("WARN: `GEMINI_API_KEY` 環境変数がこのPCに未設定です。");
  }
  const sshWarn = report.checks.find((c) => c.id === "ssh_key" && c.status === "WARN");
  if (sshWarn) {
    notices.push("WARN: `~/.ssh` に秘密鍵がありません（`ssh_vault.js restore` で復元可能）。");
  }

  if (notices.length === 0) {
    return {};
  }

  const md = [
    `**[AGY Startup Env Check — ${report.hostname}]**`,
    ...notices.map((n) => `- ${n}`),
  ].join("\n");

  return {
    injectSteps: [
      {
        systemMessage: {
          systemMessage: `[AGY Startup Env Check on ${report.hostname}]\n` + notices.join("\n"),
          metadata: {
            user_markdown: md,
          },
        },
      },
    ],
  };
}

// ---------- CLI Entry ----------

function parseArgs(argv) {
  const cmd = argv[2] || "check";
  const opts = {
    json: false,
    quiet: false,
    fetch: false,
    workspace: "",
    event: "sync",
    mcpChanged: false,
    fromLauncher: false,
    bgSyncTriggered: false,
  };
  for (let i = 3; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--json") opts.json = true;
    else if (a === "--quiet") opts.quiet = true;
    else if (a === "--fetch") opts.fetch = true;
    else if (a === "--mcp-changed") opts.mcpChanged = true;
    else if (a === "--from-launcher") opts.fromLauncher = true;
    else if (a === "--bg-sync-triggered") opts.bgSyncTriggered = true;
    else if (a === "--workspace" && argv[i + 1]) opts.workspace = argv[++i];
    else if (a === "--event" && argv[i + 1]) opts.event = argv[++i];
  }
  return { cmd, opts };
}

function reconcilePlugins() {
  const agy = getAgyVersion();
  if (!agy.installed) {
    console.log("  [INFO] agy CLI not found; skipped plugin governance reconciliation");
    return { ok: false, actions: [] };
  }
  const globalCfgDir = path.join(HOME, ".gemini", "config");
  const agyConfig = readJsonSafe(path.join(globalCfgDir, "config.json")) || {};
  const installedPlugins = agyConfig.plugins && typeof agyConfig.plugins === "object" ? agyConfig.plugins : {};

  const coreCatalog = [
    { name: "gdocs", id: "antigravity-plugins-official/plugin/gdocs" },
    { name: "gsheets", id: "antigravity-plugins-official/plugin/gsheets" },
  ];
  const disableList = [
    "canva",
    "figma",
    "neon-db-plugin",
    "blender-live-plugin",
    "meshy",
    "chrome-devtools-plugin",
    "gemini-api",
    "google-antigravity-sdk",
    "google-developer-knowledge",
    "robotics",
    "cloudflare",
    "data-agent-kit-plugin",
    "gcalendar",
    "gdrive",
    "gmail",
    "gslides",
    "flutter",
    "firebase",
    "chemistry",
    "genomics",
    "scientific-literature",
    "structural-biology",
    "science-overview",
    "android-cli-plugin",
    "google-health-developer",
    "google-home-developer",
    "google_maps_platform",
    "modern-web-guidance-plugin",
  ];
  const actions = [];

  for (const item of coreCatalog) {
    const entry = installedPlugins[item.name];
    const dirExists = fs.existsSync(path.join(globalCfgDir, "plugins", item.name));
    if (!entry && !dirExists) {
      const r = runCmd(agy.path, ["plugin", "install", item.id], { env: ENV, timeout: 45000 });
      actions.push(`install ${item.name}: ${r.ok ? "OK" : "WARN"}`);
      console.log(`  [${r.ok ? "OK" : "WARN"}] agy plugin install ${item.name}`);
    } else if (entry && entry.enabled === false) {
      const r = runCmd(agy.path, ["plugin", "enable", item.name], { env: ENV, timeout: 15000 });
      actions.push(`enable ${item.name}: ${r.ok ? "OK" : "WARN"}`);
      console.log(`  [${r.ok ? "OK" : "WARN"}] agy plugin enable ${item.name}`);
    }
  }

  for (const name of disableList) {
    const entry = installedPlugins[name];
    const dirExists = fs.existsSync(path.join(globalCfgDir, "plugins", name));
    if ((entry && entry.enabled !== false) || (!entry && dirExists)) {
      const r = runCmd(agy.path, ["plugin", "disable", name], { env: ENV, timeout: 15000 });
      actions.push(`disable ${name}: ${r.ok ? "OK" : "WARN"}`);
      console.log(`  [${r.ok ? "OK" : "WARN"}] agy plugin disable ${name}`);
    }
  }

  if (actions.length === 0) {
    console.log("  [OK] Official plugin governance already aligned (core active, heavy/legacy disabled)");
  }
  return { ok: true, actions };
}

function main() {
  const { cmd, opts } = parseArgs(process.argv);
  if (cmd === "check") {
    const report = runDoctor(opts);
    if (opts.json) {
      process.stdout.write(JSON.stringify(report, null, 2) + "\n");
    } else if (!opts.quiet) {
      printHumanReport(report);
    }
    process.exit(report.summary.fail > 0 ? 1 : 0);
  } else if (cmd === "record") {
    const res = recordFleetEvent(opts.event, opts);
    if (opts.json) {
      process.stdout.write(JSON.stringify(res, null, 2) + "\n");
    }
    process.exit(0);
  } else if (cmd === "reconcile-plugins") {
    const res = reconcilePlugins();
    if (opts.json) {
      process.stdout.write(JSON.stringify(res, null, 2) + "\n");
    }
    process.exit(0);
  } else if (cmd === "hook-json") {
    const report = runDoctor(opts);
    const out = buildHookOutput(report, opts.bgSyncTriggered);
    process.stdout.write(JSON.stringify(out) + "\n");
    process.exit(0);
  } else {
    console.error(`Unknown subcommand: ${cmd} (expected: check | record | reconcile-plugins | hook-json)`);
    process.exit(2);
  }
}

main();
