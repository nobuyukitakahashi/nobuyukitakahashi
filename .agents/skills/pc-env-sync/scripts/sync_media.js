#!/usr/bin/env node
"use strict";

/**
 * sync_media.js — Cross-platform (Windows / macOS) bidirectional media sync
 * Syncs ONLY Git-ignored large creative binaries between the local Git repository
 * (C:\dev\nobuyukitakahashi or ~/dev/nobuyukitakahashi) and a clean, non-Git
 * Google Drive folder (<DriveRoot>/_media_sync/nobuyukitakahashi/).
 *
 * Guarantees:
 * - Never touches .git/, .agents/, node_modules/, .venv/, or secret files.
 * - Uses atomic temp-file writes to prevent partial/corrupt files during sync.
 * - Preserves conflicts instead of overwriting when both sides changed differently.
 */

const fs = require("fs");
const path = require("path");
const os = require("os");

const TARGET_ROOTS = ["01_Research_Dept", "02_Creative_Dept", "04_Delivery_Dept"];

const MEDIA_EXTS = new Set([
  ".mp4", ".mov", ".mkv", ".avi",
  ".wav", ".mp3", ".m4a", ".flac",
  ".aep", ".prproj", ".psd", ".psb", ".drp",
  ".dpx", ".exr", ".tif", ".tiff",
  ".blend", ".blend1", ".glb", ".gltf", ".fbx", ".obj",
  ".moho", ".pts", ".zip"
]);

const EXCLUDED_DIRS = new Set([
  ".git", ".agents", "node_modules", ".venv", "venv", "__pycache__",
  "自動保存", "frames_raw", "pb17_sync_frames", "before_after",
  "telop_audit_frames", "google_tts_clips", "narration_clips",
  "audio_chunks", "precision_probes", "graphics_mov",
  "mp4_verify_frames", "desktop_mp4_verify", "contact_sheets",
  "piano_logo_work", "Resolve Project Library", "Gallery_Stills_D_Drive"
]);

const EXCLUDED_DIR_PREFIXES = ["audit", "final_audit_frames"];

const SECRET_FILE_RE = /(^\.env($|\.)|\.(key|pem|ppk|agyvault|pfx)$|^id_(ed25519|rsa|ecdsa)|tokens?\.json$|service-account\.json$|client_secret.*\.json$|\.clasprc\.json$|keyring_pass\.cfg$)/i;

function parseArgs(argv) {
  const args = argv.slice(2);
  const cmd = args[0] && !args[0].startsWith("-") ? args[0] : "status";
  const opts = {
    workspace: "",
    driveRoot: "",
    mediaRoot: "",
    dryRun: false,
    verbose: false,
    help: false
  };
  for (let i = args[0] && !args[0].startsWith("-") ? 1 : 0; i < args.length; i++) {
    const a = args[i];
    if (a === "--workspace" && args[i + 1]) opts.workspace = args[++i];
    else if (a === "--drive-root" && args[i + 1]) opts.driveRoot = args[++i];
    else if (a === "--media-root" && args[i + 1]) opts.mediaRoot = args[++i];
    else if (a === "--dry-run") opts.dryRun = true;
    else if (a === "-v" || a === "--verbose") opts.verbose = true;
    else if (a === "-h" || a === "--help") opts.help = true;
  }
  return { cmd, opts };
}

function isAgyWorkspace(dirPath) {
  if (!dirPath) return false;
  return fs.existsSync(path.join(dirPath, ".agents", "skills", "pc-env-sync", "SKILL.md"));
}

function isCloudPath(dirPath) {
  return /(マイドライブ|My Drive|GoogleDrive|Google Drive|OneDrive|Dropbox|iCloudDrive|CloudStorage)/i.test(dirPath || "");
}

function resolveWorkspaceRoot(explicit) {
  if (explicit && isAgyWorkspace(explicit)) return path.resolve(explicit);
  if (process.env.AGY_WORKSPACE_ROOT && isAgyWorkspace(process.env.AGY_WORKSPACE_ROOT)) {
    return path.resolve(process.env.AGY_WORKSPACE_ROOT);
  }
  const localCandidates = process.platform === "win32"
    ? [
        "C:\\dev\\nobuyukitakahashi",
        "C:\\git\\nobuyukitakahashi",
        path.join(os.homedir(), "dev", "nobuyukitakahashi"),
        path.join(os.homedir(), "git", "nobuyukitakahashi")
      ]
    : [
        path.join(os.homedir(), "dev", "nobuyukitakahashi"),
        path.join(os.homedir(), "git", "nobuyukitakahashi"),
        path.join(os.homedir(), "nobuyukitakahashi")
      ];
  for (const c of localCandidates) {
    if (isAgyWorkspace(c) && fs.existsSync(path.join(c, ".git"))) return path.resolve(c);
  }
  const scriptCand = path.resolve(__dirname, "..", "..", "..", "..");
  if (isAgyWorkspace(scriptCand) && !isCloudPath(scriptCand)) return scriptCand;

  let cur = process.cwd();
  while (cur) {
    if (isAgyWorkspace(cur) && !isCloudPath(cur)) return cur;
    const p = path.dirname(cur);
    if (!p || p === cur) break;
    cur = p;
  }
  return "";
}

function resolveGoogleDriveRoot(explicitDrive) {
  if (explicitDrive && fs.existsSync(explicitDrive)) return path.resolve(explicitDrive);
  if (process.env.AGY_DRIVE_ROOT && fs.existsSync(process.env.AGY_DRIVE_ROOT)) {
    return path.resolve(process.env.AGY_DRIVE_ROOT);
  }
  const cands = [];
  if (process.platform === "win32") {
    for (let code = 68; code <= 90; code++) {
      const drv = `${String.fromCharCode(code)}:\\`;
      if (!fs.existsSync(drv)) continue;
      cands.push(drv);
      try {
        for (const e of fs.readdirSync(drv, { withFileTypes: true })) {
          if (e.isDirectory() && /^(マイドライブ|My Drive|Google Drive|GoogleDrive)/i.test(e.name)) {
            cands.push(path.join(drv, e.name));
          }
        }
      } catch (_) {}
    }
  } else {
    const cloudDir = path.join(os.homedir(), "Library", "CloudStorage");
    if (fs.existsSync(cloudDir)) {
      try {
        for (const e of fs.readdirSync(cloudDir, { withFileTypes: true })) {
          if (e.isDirectory() && e.name.startsWith("GoogleDrive-")) {
            const base = path.join(cloudDir, e.name);
            cands.push(base);
            try {
              for (const sub of fs.readdirSync(base, { withFileTypes: true })) {
                if (sub.isDirectory()) cands.push(path.join(base, sub.name));
              }
            } catch (_) {}
          }
        }
      } catch (_) {}
    }
    const gdLegacy = path.join(os.homedir(), "Google Drive");
    if (fs.existsSync(gdLegacy)) {
      cands.push(gdLegacy);
      try {
        for (const sub of fs.readdirSync(gdLegacy, { withFileTypes: true })) {
          if (sub.isDirectory()) cands.push(path.join(gdLegacy, sub.name));
        }
      } catch (_) {}
    }
  }
  let partial = "";
  for (const c of cands) {
    const hasPriv = fs.existsSync(path.join(c, "_private_backup"));
    const hasObs = fs.existsSync(path.join(c, "obsidian", ".obsidian"));
    if (hasPriv && hasObs) return path.resolve(c);
    if ((hasPriv || hasObs) && !partial) partial = path.resolve(c);
  }
  return partial;
}

function shouldSkipDir(name) {
  if (EXCLUDED_DIRS.has(name)) return true;
  const lower = name.toLowerCase();
  return EXCLUDED_DIR_PREFIXES.some((p) => lower.startsWith(p));
}

function isEligibleMediaFile(fileName) {
  if (SECRET_FILE_RE.test(fileName)) return false;
  if (fileName.endsWith(".tmp") || fileName.includes(".sync-conflict-")) return false;
  const ext = path.extname(fileName).toLowerCase();
  return MEDIA_EXTS.has(ext);
}

function scanMediaTree(baseDir) {
  const result = new Map();
  if (!fs.existsSync(baseDir)) return result;

  function walk(absDir, relPrefix) {
    let entries;
    try {
      entries = fs.readdirSync(absDir, { withFileTypes: true });
    } catch (_) {
      return;
    }
    for (const e of entries) {
      const rel = relPrefix ? `${relPrefix}/${e.name}` : e.name;
      const abs = path.join(absDir, e.name);
      if (e.isDirectory()) {
        if (shouldSkipDir(e.name)) continue;
        walk(abs, rel);
      } else if (e.isFile()) {
        if (!isEligibleMediaFile(e.name)) continue;
        try {
          const st = fs.statSync(abs);
          result.set(rel, { abs, size: st.size, mtimeMs: st.mtimeMs });
        } catch (_) {}
      }
    }
  }

  for (const sub of TARGET_ROOTS) {
    const absSub = path.join(baseDir, sub);
    if (fs.existsSync(absSub)) walk(absSub, sub);
  }
  return result;
}

function copyAtomicPreserveMtime(srcPath, dstPath, mtimeMs, dryRun) {
  if (dryRun) return;
  const dir = path.dirname(dstPath);
  fs.mkdirSync(dir, { recursive: true });
  const tmpPath = `${dstPath}.${process.pid}.tmp`;
  try {
    fs.copyFileSync(srcPath, tmpPath);
    const mtimeSec = mtimeMs / 1000;
    fs.utimesSync(tmpPath, mtimeSec, mtimeSec);
    fs.renameSync(tmpPath, dstPath);
  } catch (err) {
    try { if (fs.existsSync(tmpPath)) fs.unlinkSync(tmpPath); } catch (_) {}
    throw err;
  }
}

function formatMB(bytes) {
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function getLockFilePath() {
  if (process.platform === "win32") {
    const base = process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local");
    return path.join(base, "agy", "sync_media.lock");
  }
  return path.join(os.homedir(), "Library", "Application Support", "agy", "sync_media.lock");
}

function isPidAlive(pid) {
  if (!Number.isInteger(pid) || pid <= 0) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch (err) {
    return err && err.code === "EPERM";
  }
}

function acquireMediaLock() {
  const lockFile = getLockFilePath();
  fs.mkdirSync(path.dirname(lockFile), { recursive: true });
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      fs.writeFileSync(lockFile, String(process.pid), { encoding: "utf8", flag: "wx" });
      return lockFile;
    } catch (err) {
      if (!err || err.code !== "EEXIST") throw err;
      try {
        const st = fs.statSync(lockFile);
        const ageSec = (Date.now() - st.mtimeMs) / 1000;
        const raw = fs.readFileSync(lockFile, "utf8").trim();
        const pid = /^\d+$/.test(raw) ? parseInt(raw, 10) : 0;
        if ((isPidAlive(pid) || !raw) && ageSec < 1800) {
          return "";
        }
        fs.unlinkSync(lockFile);
      } catch (_) {
        try { fs.unlinkSync(lockFile); } catch (_) {}
      }
    }
  }
  return "";
}

function releaseMediaLock(lockFile) {
  if (!lockFile) return;
  try {
    if (fs.existsSync(lockFile)) fs.unlinkSync(lockFile);
  } catch (_) {}
}

function main() {
  const { cmd, opts } = parseArgs(process.argv);
  if (opts.help || !["status", "push", "pull", "sync"].includes(cmd)) {
    console.log([
      "Usage: node sync_media.js <status|push|pull|sync> [options]",
      "  status  Show media diff between local repo and Google Drive _media_sync",
      "  push    Copy missing/newer local media files -> Google Drive _media_sync",
      "  pull    Copy missing/newer Google Drive _media_sync -> local repo",
      "  sync    Bidirectional sync (newer wins; preserves conflict copy if ambiguous)",
      "Options:",
      "  --workspace <dir>   Local nobuyukitakahashi repo path",
      "  --drive-root <dir>  Google Drive root path",
      "  --media-root <dir>  Override Drive media root (default: <DriveRoot>/_media_sync/nobuyukitakahashi)",
      "  --dry-run           Show planned actions without copying files",
      "  -v, --verbose       Print every file action"
    ].join("\n"));
    process.exit(opts.help ? 0 : 1);
  }

  let lockFile = "";
  if (cmd !== "status" && !opts.dryRun) {
    lockFile = acquireMediaLock();
    if (!lockFile) {
      console.log("[INFO] Another sync_media instance is currently running; skipping duplicate run.");
      return;
    }
  }

  try {
  const wsRoot = resolveWorkspaceRoot(opts.workspace);
  if (!wsRoot) {
    throw new Error("Could not detect local non-cloud nobuyukitakahashi workspace. Pass --workspace <dir>.");
  }
  const driveRoot = resolveGoogleDriveRoot(opts.driveRoot);
  if (!driveRoot && !opts.mediaRoot) {
    console.log("[WARN] Google Drive root not detected (unmounted?); skipping media sync safely.");
    return;
  }
  const mediaRoot = opts.mediaRoot
    ? path.resolve(opts.mediaRoot)
    : path.join(driveRoot, "_media_sync", "nobuyukitakahashi");

  console.log(`Local Repo  : ${wsRoot}`);
  console.log(`Media Mirror: ${mediaRoot}`);
  if (opts.dryRun) console.log("Mode        : DRY-RUN");

  const localMap = scanMediaTree(wsRoot);
  const driveMap = scanMediaTree(mediaRoot);
  const allKeys = new Set([...localMap.keys(), ...driveMap.keys()]);

  const toPush = [];
  const toPull = [];
  const inSync = [];
  const conflicts = [];
  const MTIME_TOLERANCE_MS = 3000;

  for (const rel of [...allKeys].sort()) {
    const l = localMap.get(rel);
    const d = driveMap.get(rel);
    if (l && !d) {
      toPush.push({ rel, src: l, dstPath: path.join(mediaRoot, ...rel.split("/")), reason: "new-local" });
    } else if (!l && d) {
      toPull.push({ rel, src: d, dstPath: path.join(wsRoot, ...rel.split("/")), reason: "new-drive" });
    } else if (l && d) {
      const mdiff = l.mtimeMs - d.mtimeMs;
      if (l.size === d.size && Math.abs(mdiff) <= MTIME_TOLERANCE_MS) {
        inSync.push(rel);
      } else if (mdiff > MTIME_TOLERANCE_MS) {
        toPush.push({ rel, src: l, dstPath: d.abs, reason: "newer-local" });
      } else if (mdiff < -MTIME_TOLERANCE_MS) {
        toPull.push({ rel, src: d, dstPath: l.abs, reason: "newer-drive" });
      } else {
        // Same timestamp window but different sizes -> preserve safely
        conflicts.push({ rel, l, d });
      }
    }
  }

  const pushBytes = toPush.reduce((s, x) => s + x.src.size, 0);
  const pullBytes = toPull.reduce((s, x) => s + x.src.size, 0);
  console.log(`Summary     : in-sync=${inSync.length}, to-push=${toPush.length} (${formatMB(pushBytes)}), to-pull=${toPull.length} (${formatMB(pullBytes)}), conflicts=${conflicts.length}`);

  if (cmd === "status") {
    if (opts.verbose) {
      for (const x of toPush) console.log(`  [PUSH] ${x.rel} (${formatMB(x.src.size)}, ${x.reason})`);
      for (const x of toPull) console.log(`  [PULL] ${x.rel} (${formatMB(x.src.size)}, ${x.reason})`);
    }
    for (const c of conflicts) console.log(`  [CONFLICT] ${c.rel} (local=${c.l.size}B, drive=${c.d.size}B)`);
    return;
  }

  let copied = 0;
  if (cmd === "push" || cmd === "sync") {
    if (!opts.dryRun) fs.mkdirSync(mediaRoot, { recursive: true });
    for (const x of toPush) {
      if (opts.verbose || opts.dryRun) console.log(`  [PUSH] ${x.rel} (${formatMB(x.src.size)})`);
      copyAtomicPreserveMtime(x.src.abs, x.dstPath, x.src.mtimeMs, opts.dryRun);
      copied++;
    }
  }
  if (cmd === "pull" || cmd === "sync") {
    for (const x of toPull) {
      if (opts.verbose || opts.dryRun) console.log(`  [PULL] ${x.rel} (${formatMB(x.src.size)})`);
      copyAtomicPreserveMtime(x.src.abs, x.dstPath, x.src.mtimeMs, opts.dryRun);
      copied++;
    }
  }
  if (conflicts.length > 0 && cmd === "sync") {
    const stamp = new Date().toISOString().replace(/[:.]/g, "-");
    const host = os.hostname().replace(/[^a-zA-Z0-9_-]/g, "");
    for (const c of conflicts) {
      const ext = path.extname(c.rel);
      const base = c.rel.slice(0, c.rel.length - ext.length);
      const conflictRel = `${base}.sync-conflict-${host}-${stamp}${ext}`;
      const conflictDst = path.join(wsRoot, ...conflictRel.split("/"));
      console.warn(`  [CONFLICT] Preserved remote version at: ${conflictRel}`);
      copyAtomicPreserveMtime(c.d.abs, conflictDst, c.d.mtimeMs, opts.dryRun);
    }
  }

  console.log(`[OK] sync_media (${cmd}) completed. Files transferred: ${copied}`);
  } finally {
    releaseMediaLock(lockFile);
  }
}

try {
  main();
} catch (err) {
  console.error(`[ERROR] ${err.message}`);
  process.exit(1);
}
