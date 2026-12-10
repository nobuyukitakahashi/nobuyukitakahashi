#!/usr/bin/env node
/**
 * Adobe Express Hybrid Local MCP Server & Bridge Controller (stdio JSON-RPC 2.0)
 * Zero external npm dependencies (Node.js built-in modules only).
 * Supports both Content-Length header framing and newline-delimited JSON-RPC.
 *
 * Layer 1: AGY `browser` subagent brief generation & Chrome DevToolsActivePort preflight
 * Layer 2: Adobe Express Add-on SDK + Local HTTPS/WSS Bridge (:5241 Add-on / :5242 WSS / :5243 Control)
 * Layer 3: Local file I/O (Nano Banana image placement & createRenditions PNG/JPG/PDF/MP4 export)
 */

const fs = require("fs");
const path = require("path");
const os = require("os");
const http = require("http");
const https = require("https");
const crypto = require("crypto");
const { spawn, spawnSync } = require("child_process");

const {
  getRuntimeRoot,
  getAdobePreferencesPath,
  findOpenSslBinary,
  discoverExistingSsl,
  checkCaTrustedInStore,
  ensureLocalhostSsl
} = require("./lib/ssl-manager.js");

const NPM_BIN = process.platform === "win32" ? "npm.cmd" : "npm";
const TEMPLATE_DIR = path.join(__dirname, "addon-template");
const DAEMON_SCRIPT = path.join(__dirname, "lib", "bridge-daemon.js");
const DUAL_STACK_PRELOAD = path.join(__dirname, "lib", "dual-stack-preload.js");

const MIME_BY_EXT = {
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".gif": "image/gif",
  ".svg": "image/svg+xml",
  ".webp": "image/webp",
  ".psd": "image/vnd.adobe.photoshop",
  ".ai": "application/postscript",
  ".mp4": "video/mp4",
  ".mov": "video/quicktime",
  ".mp3": "audio/mpeg",
  ".wav": "audio/wav",
  ".m4a": "audio/mp4"
};

function getSessionPath(runtimeDir = getRuntimeRoot()) {
  return path.join(runtimeDir, "session.json");
}

function readJsonSafe(filePath) {
  try {
    if (!fs.existsSync(filePath)) return null;
    return JSON.parse(fs.readFileSync(filePath, "utf8"));
  } catch (_) {
    return null;
  }
}

function copyDirRecursive(srcDir, dstDir) {
  fs.mkdirSync(dstDir, { recursive: true });
  for (const entry of fs.readdirSync(srcDir, { withFileTypes: true })) {
    const srcPath = path.join(srcDir, entry.name);
    const dstPath = path.join(dstDir, entry.name);
    if (entry.isDirectory()) {
      copyDirRecursive(srcPath, dstPath);
    } else {
      fs.copyFileSync(srcPath, dstPath);
    }
  }
}

function getChromeDevToolsPortInfo() {
  const candidates =
    process.platform === "win32"
      ? [
          path.join(
            process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local"),
            "Google",
            "Chrome",
            "User Data",
            "DevToolsActivePort"
          )
        ]
      : process.platform === "darwin"
      ? [
          path.join(
            os.homedir(),
            "Library",
            "Application Support",
            "Google",
            "Chrome",
            "DevToolsActivePort"
          )
        ]
      : [path.join(os.homedir(), ".config", "google-chrome", "DevToolsActivePort")];

  for (const p of candidates) {
    if (fs.existsSync(p)) {
      try {
        const lines = fs.readFileSync(p, "utf8").trim().split(/\r?\n/);
        return {
          configured: true,
          filePath: p,
          port: Number(lines[0]) || null,
          wsPath: lines[1] || null
        };
      } catch (_) {}
    }
  }
  return {
    configured: false,
    hint: "Enable remote debugging at chrome://inspect/#remote-debugging in your logged-in Chrome for AGY browser subagent coordination."
  };
}

function controlRequest(session, method, pathname, bodyObj, timeoutMs = 35000) {
  return new Promise((resolve) => {
    if (!session || !session.controlPort || !session.controlToken) {
      resolve({ ok: false, error: "Bridge session is not initialized." });
      return;
    }
    const payload = bodyObj ? Buffer.from(JSON.stringify(bodyObj), "utf8") : null;
    const req = http.request(
      {
        hostname: "127.0.0.1",
        port: session.controlPort,
        path: pathname,
        method,
        timeout: timeoutMs,
        headers: {
          "X-AGY-Control-Token": session.controlToken,
          ...(payload
            ? {
                "Content-Type": "application/json; charset=utf-8",
                "Content-Length": payload.length
              }
            : {})
        }
      },
      (res) => {
        const chunks = [];
        res.on("data", (c) => chunks.push(c));
        res.on("end", () => {
          try {
            const parsed = JSON.parse(Buffer.concat(chunks).toString("utf8"));
            resolve(parsed);
          } catch (err) {
            resolve({ ok: false, error: `Invalid control response: ${err.message}` });
          }
        });
      }
    );
    req.on("timeout", () => {
      req.destroy();
      resolve({ ok: false, error: `Control plane request timed out (${timeoutMs}ms)` });
    });
    req.on("error", (err) => {
      resolve({ ok: false, error: err.message, code: err.code || null });
    });
    if (payload) req.write(payload);
    req.end();
  });
}

function checkHttpsPortAlive(port, timeoutMs = 1500) {
  return new Promise((resolve) => {
    const req = https.request(
      {
        hostname: "localhost",
        port,
        path: "/manifest.json",
        method: "GET",
        rejectUnauthorized: false,
        timeout: timeoutMs
      },
      (res) => {
        res.resume();
        resolve({ alive: true, statusCode: res.statusCode });
      }
    );
    req.on("timeout", () => {
      req.destroy();
      resolve({ alive: false });
    });
    req.on("error", () => resolve({ alive: false }));
    req.end();
  });
}

function getCcwebScriptsBin(runtimeDir) {
  return path.join(runtimeDir, "node_modules", "@adobe", "ccweb-add-on-scripts", "bin", "run.js");
}

function runNpmInstall(runtimeDir) {
  if (process.platform === "win32") {
    const cmdExe = process.env.ComSpec || "C:\\Windows\\System32\\cmd.exe";
    return spawnSync(cmdExe, ["/d", "/s", "/c", "npm.cmd install --no-audit --no-fund"], {
      cwd: runtimeDir,
      encoding: "utf8",
      timeout: 180000
    });
  }
  return spawnSync(NPM_BIN, ["install", "--no-audit", "--no-fund"], {
    cwd: runtimeDir,
    encoding: "utf8",
    timeout: 180000
  });
}

function stageAddonFiles(runtimeDir, session) {
  copyDirRecursive(TEMPLATE_DIR, runtimeDir);
  if (session && session.workerToken && session.workerPort) {
    const cfgJs = [
      "// Auto-generated by AGY Adobe Express Hybrid Bridge. Do not commit.",
      "export const BRIDGE_CONFIG = " +
        JSON.stringify(
          {
            host: "localhost",
            workerPort: session.workerPort,
            token: session.workerToken,
            clientId: "adobe-express-panel"
          },
          null,
          2
        ) +
        ";",
      ""
    ].join("\n");
    const cfgPath = path.join(runtimeDir, "src", "ui", "bridge-config.js");
    fs.mkdirSync(path.dirname(cfgPath), { recursive: true });
    fs.writeFileSync(cfgPath, cfgJs, "utf8");
  }
}

function ensureSessionConfig(options = {}) {
  const runtimeDir = options.runtimeDir || getRuntimeRoot();
  fs.mkdirSync(runtimeDir, { recursive: true });
  const sessionPath = getSessionPath(runtimeDir);
  const existing = readJsonSafe(sessionPath) || {};

  const ssl = ensureLocalhostSsl({
    certDir: path.join(runtimeDir, "certs"),
    registerPreferences: options.registerPreferences !== false,
    installTrustStore: Boolean(options.installTrustStore)
  });

  const addonPort = Number(options.addonPort || existing.addonPort || 5241);
  const workerPort = Number(options.workerPort || existing.workerPort || 5242);
  const controlPort = Number(options.controlPort || existing.controlPort || 5243);

  const session = {
    ...existing,
    runtimeDir,
    addonPort,
    workerPort,
    controlPort,
    addonUrl: `https://localhost:${addonPort}`,
    workerUrl: `wss://localhost:${workerPort}/ws`,
    workerToken: existing.workerToken || crypto.randomBytes(24).toString("hex"),
    controlToken: existing.controlToken || crypto.randomBytes(24).toString("hex"),
    certPath: ssl.certificatePath,
    keyPath: ssl.keyPath,
    updatedAt: new Date().toISOString()
  };

  fs.writeFileSync(sessionPath, JSON.stringify(session, null, 2) + "\n", "utf8");
  stageAddonFiles(runtimeDir, session);
  return { session, sessionPath, ssl };
}

function setupRuntime(options = {}) {
  const runtimeDir = options.runtimeDir || getRuntimeRoot();
  const { session, sessionPath, ssl } = ensureSessionConfig({
    ...options,
    runtimeDir
  });

  // Migrate pre-scaffolded node_modules if present to avoid redundant download
  const scriptsBin = getCcwebScriptsBin(runtimeDir);
  const legacyProbeDir = path.join(os.homedir(), ".gemini", "runtime", "agy-express-bridge");
  const legacyNodeModules = path.join(legacyProbeDir, "node_modules");
  const targetNodeModules = path.join(runtimeDir, "node_modules");

  if (!fs.existsSync(scriptsBin) && fs.existsSync(legacyNodeModules) && !fs.existsSync(targetNodeModules)) {
    try {
      fs.renameSync(legacyNodeModules, targetNodeModules);
      fs.rmSync(legacyProbeDir, { recursive: true, force: true });
    } catch (_) {}
  }

  let npmInstalled = fs.existsSync(getCcwebScriptsBin(runtimeDir));
  let installOutput = null;

  if ((!npmInstalled || options.forceInstall) && options.skipNpmInstall !== true) {
    const res = runNpmInstall(runtimeDir);
    installOutput = ((res.stdout || "") + "\n" + (res.stderr || "")).trim().slice(-800);
    if (res.status !== 0) {
      return {
        ok: false,
        error: `npm install in ${runtimeDir} failed (exit ${res.status})`,
        installOutput
      };
    }
    npmInstalled = fs.existsSync(getCcwebScriptsBin(runtimeDir));
  }

  let buildVerified = false;
  let buildOutput = null;
  if (npmInstalled && options.verifyBuild !== false) {
    const bRes = spawnSync(process.execPath, [getCcwebScriptsBin(runtimeDir), "build", "-a", "off"], {
      cwd: runtimeDir,
      encoding: "utf8",
      timeout: 90000
    });
    buildOutput = ((bRes.stdout || "") + "\n" + (bRes.stderr || "")).trim().slice(-800);
    buildVerified = bRes.status === 0 && fs.existsSync(path.join(runtimeDir, "dist", "manifest.json"));
    if (!buildVerified) {
      return {
        ok: false,
        error: `ccweb-add-on-scripts build failed (exit ${bRes.status})`,
        buildOutput
      };
    }
  }

  return {
    ok: true,
    runtimeDir,
    sessionPath,
    addonUrl: session.addonUrl,
    workerUrl: session.workerUrl,
    npmInstalled,
    buildVerified,
    ssl
  };
}

async function getBridgeStatus(options = {}) {
  const runtimeDir = options.runtimeDir || getRuntimeRoot();
  const session = readJsonSafe(getSessionPath(runtimeDir));
  const addonPort = session ? session.addonPort : 5241;
  const addonAlive = await checkHttpsPortAlive(addonPort);

  if (!session) {
    return {
      ok: true,
      daemonRunning: false,
      addonServerRunning: addonAlive.alive,
      workerConnected: false,
      runtimeStaged: fs.existsSync(path.join(runtimeDir, "src", "manifest.json")),
      runtimeDir
    };
  }

  const ctrlStatus = await controlRequest(session, "GET", "/status", null, 3000);
  if (!ctrlStatus || !ctrlStatus.ok) {
    return {
      ok: true,
      daemonRunning: false,
      addonServerRunning: addonAlive.alive,
      workerConnected: false,
      addonUrl: session.addonUrl,
      runtimeDir
    };
  }

  return {
    ...ctrlStatus,
    daemonRunning: true,
    addonServerRunning: addonAlive.alive,
    runtimeDir
  };
}

async function doctor(options = {}) {
  const runtimeDir = options.runtimeDir || getRuntimeRoot();
  const opensslBin = findOpenSslBinary();
  const existingSsl = discoverExistingSsl();
  const caTrusted = checkCaTrustedInStore();
  const chromeDevTools = getChromeDevToolsPortInfo();
  const status = await getBridgeStatus({ runtimeDir });
  const scriptsInstalled = fs.existsSync(getCcwebScriptsBin(runtimeDir));

  return {
    ok: true,
    platform: process.platform,
    nodeVersion: process.version,
    opensslBin,
    ssl: existingSsl
      ? {
          configured: true,
          source: existingSsl.source,
          certificatePath: existingSsl.certificatePath,
          daysLeft: existingSsl.daysLeft ?? null,
          caTrustedInUserStore: existingSsl.source === "devcert" ? true : caTrusted
        }
      : {
          configured: false,
          caTrustedInUserStore: caTrusted,
          hint: "Run `node .agents/mcp/adobe-express-mcp/cli.js ssl-setup --trust` once to generate & trust localhost SSL."
        },
    adobePreferencesPath: getAdobePreferencesPath(),
    chromeDevTools,
    runtime: {
      runtimeDir,
      scriptsInstalled,
      distBuilt: fs.existsSync(path.join(runtimeDir, "dist", "manifest.json"))
    },
    bridge: status
  };
}

async function startBridge(options = {}) {
  const runtimeDir = options.runtimeDir || getRuntimeRoot();
  const { session, sessionPath, ssl } = ensureSessionConfig({
    ...options,
    runtimeDir
  });

  // Ensure dependencies if Add-on dev server requested
  const startAddonServer = options.startAddonServer !== false;
  if (startAddonServer && !fs.existsSync(getCcwebScriptsBin(runtimeDir))) {
    const setupRes = setupRuntime({ runtimeDir, verifyBuild: false });
    if (!setupRes.ok) return setupRes;
  }

  let status = await getBridgeStatus({ runtimeDir });

  // 1) Start Bridge Daemon (:5242 WSS + :5243 Control) if not running
  if (!status.daemonRunning) {
    const daemonLogPath = path.join(runtimeDir, "bridge-daemon.log");
    const logFd = fs.openSync(daemonLogPath, "a");
    const child = spawn(process.execPath, [DAEMON_SCRIPT, sessionPath], {
      cwd: runtimeDir,
      detached: true,
      windowsHide: true,
      stdio: ["ignore", logFd, logFd]
    });
    child.unref();
    try {
      fs.closeSync(logFd);
    } catch (_) {}

    for (let i = 0; i < 25; i++) {
      await new Promise((r) => setTimeout(r, 200));
      const latestSession = readJsonSafe(sessionPath) || session;
      const probe = await controlRequest(latestSession, "GET", "/status", null, 1500);
      if (probe && probe.ok) {
        status = { ...probe, daemonRunning: true };
        break;
      }
    }
  }

  // 2) Start Adobe Express Add-on HTTPS dev server (:5241) if requested & not already alive
  let addonAlive = await checkHttpsPortAlive(session.addonPort);
  if (startAddonServer && !addonAlive.alive) {
    const addonLogPath = path.join(runtimeDir, "addon-server.log");
    const addonLogFd = fs.openSync(addonLogPath, "a");
    const addonChild = spawn(
      process.execPath,
      ["-r", DUAL_STACK_PRELOAD, getCcwebScriptsBin(runtimeDir), "start", "-a", "off", "--port", String(session.addonPort)],
      {
        cwd: runtimeDir,
        detached: true,
        windowsHide: true,
        stdio: ["ignore", addonLogFd, addonLogFd]
      }
    );
    addonChild.unref();
    try {
      fs.closeSync(addonLogFd);
    } catch (_) {}

    const latest = readJsonSafe(sessionPath) || session;
    latest.addonServerPid = addonChild.pid;
    fs.writeFileSync(sessionPath, JSON.stringify(latest, null, 2) + "\n", "utf8");

    for (let i = 0; i < 40; i++) {
      await new Promise((r) => setTimeout(r, 300));
      addonAlive = await checkHttpsPortAlive(session.addonPort);
      if (addonAlive.alive) break;
    }
  }

  const finalStatus = await getBridgeStatus({ runtimeDir });
  return {
    ok: Boolean(finalStatus.daemonRunning && (!startAddonServer || finalStatus.addonServerRunning)),
    addonUrl: session.addonUrl,
    workerUrl: session.workerUrl,
    sslTrusted: ssl.caTrustedInUserStore,
    status: finalStatus
  };
}

function killPidTree(pid) {
  if (!pid || !Number.isInteger(Number(pid))) return;
  try {
    if (process.platform === "win32") {
      const taskkill = process.env.SystemRoot
        ? path.join(process.env.SystemRoot, "System32", "taskkill.exe")
        : "taskkill.exe";
      spawnSync(taskkill, ["/PID", String(pid), "/T", "/F"], {
        stdio: "ignore",
        timeout: 5000
      });
    } else {
      process.kill(Number(pid), "SIGTERM");
    }
  } catch (_) {}
}

async function stopBridge(options = {}) {
  const runtimeDir = options.runtimeDir || getRuntimeRoot();
  const sessionPath = getSessionPath(runtimeDir);
  const session = readJsonSafe(sessionPath);
  if (!session) {
    return { ok: true, stopped: false, message: "No active session found." };
  }

  await controlRequest(session, "POST", "/shutdown", {}, 3000);
  if (session.addonServerPid) {
    killPidTree(session.addonServerPid);
  }
  if (session.daemonPid) {
    killPidTree(session.daemonPid);
  }
  return { ok: true, stopped: true };
}

async function sendBridgeCommand(action, params = {}, options = {}) {
  const runtimeDir = options.runtimeDir || getRuntimeRoot();
  const session = readJsonSafe(getSessionPath(runtimeDir));
  if (!session) {
    return {
      ok: false,
      error: "Bridge daemon is not started. Run `node .agents/mcp/adobe-express-mcp/cli.js start` first."
    };
  }
  const timeoutMs = Number(options.timeoutMs || 35000);
  return await controlRequest(
    session,
    "POST",
    "/command",
    { action, params, timeoutMs },
    timeoutMs + 3000
  );
}

async function inspectScene(params = {}, options = {}) {
  return await sendBridgeCommand(
    "inspect_scene",
    {
      maxDepth: params.maxDepth !== undefined ? Number(params.maxDepth) : 8,
      includeTextStyles: params.includeTextStyles !== false
    },
    options
  );
}

async function setText(params = {}, options = {}) {
  const payload = Array.isArray(params.updates) ? { updates: params.updates } : { updates: [params] };
  return await sendBridgeCommand("update_text", payload, options);
}

async function addText(params = {}, options = {}) {
  return await sendBridgeCommand("create_text", params, options);
}

async function addShape(params = {}, options = {}) {
  return await sendBridgeCommand("create_shape", params, options);
}

async function modifyNodes(params = {}, options = {}) {
  const payload = Array.isArray(params.operations)
    ? { operations: params.operations }
    : { operations: [params] };
  return await sendBridgeCommand("modify_nodes", payload, options);
}

async function placeMedia(params = {}, options = {}) {
  const filePath = params.filePath || params.file_path;
  if (!filePath || !fs.existsSync(filePath)) {
    return { ok: false, error: `Media file does not exist: ${filePath}` };
  }
  const ext = path.extname(filePath).toLowerCase();
  const mimeType = params.mimeType || MIME_BY_EXT[ext] || "image/png";
  const raw = fs.readFileSync(filePath);
  const base64Data = raw.toString("base64");

  return await sendBridgeCommand(
    "place_media",
    {
      mimeType,
      base64Data,
      mode: params.mode || "auto",
      x: params.x !== undefined ? Number(params.x) : undefined,
      y: params.y !== undefined ? Number(params.y) : undefined,
      width: params.width !== undefined ? Number(params.width) : undefined,
      height: params.height !== undefined ? Number(params.height) : undefined,
      title: params.title || path.basename(filePath),
      tag: params.tag || null
    },
    { ...options, timeoutMs: options.timeoutMs || 60000 }
  );
}

async function exportRendition(params = {}, options = {}) {
  const outputPath = params.outputPath || params.output_path;
  if (!outputPath) {
    return { ok: false, error: "outputPath is required for exportRendition." };
  }
  const format = String(params.format || path.extname(outputPath).replace(/^\./, "") || "png").toLowerCase();
  const range = params.range || "currentPage";
  const intent = params.intent || "export";

  const resp = await sendBridgeCommand(
    "export_rendition",
    {
      format,
      range,
      intent,
      allowPreviewFallback: params.allowPreviewFallback !== false
    },
    { ...options, timeoutMs: options.timeoutMs || 120000 }
  );

  if (!resp || !resp.ok || !resp.result || !Array.isArray(resp.result.files)) {
    return resp || { ok: false, error: "Export rendition failed." };
  }

  const files = resp.result.files;
  if (files.length === 0) {
    return { ok: false, error: "Adobe Express returned 0 rendition blobs." };
  }

  const absOut = path.resolve(outputPath);
  fs.mkdirSync(path.dirname(absOut), { recursive: true });
  const ext = path.extname(absOut) || `.${format}`;
  const stem = absOut.slice(0, absOut.length - path.extname(absOut).length);

  const savedFiles = [];
  for (let i = 0; i < files.length; i++) {
    const item = files[i];
    const targetPath =
      files.length === 1
        ? absOut
        : `${stem}_p${String(i + 1).padStart(2, "0")}${ext}`;
    const buf = Buffer.from(item.base64, "base64");
    const tmpPath = `${targetPath}.tmp`;
    fs.writeFileSync(tmpPath, buf);
    fs.renameSync(tmpPath, targetPath);
    savedFiles.push({
      path: targetPath,
      sizeBytes: buf.length,
      mimeType: item.mimeType
    });
  }

  return {
    ok: true,
    format,
    range,
    savedCount: savedFiles.length,
    savedFiles
  };
}

function generateBrowserBrief(params = {}) {
  const addonUrl = params.addonUrl || "https://localhost:5241";
  const templateQuery = params.templateQuery || "";
  const resizeTarget = params.resizeTarget || "";
  const aiActions = Array.isArray(params.aiActions)
    ? params.aiActions
    : params.aiActions
    ? [String(params.aiActions)]
    : [];
  const outputPath = params.outputPath || null;

  const lines = [
    "# Adobe Express × AGY Browser Subagent Brief (Layer 1 Handshake)",
    "",
    "## Safety & Access Gates (Mandatory)",
    "- Navigate to `https://new.express.adobe.com/` in the user's logged-in Chrome tab.",
    "- **STOP IMMEDIATELY** if an Adobe sign-in screen, 2FA prompt, or CAPTCHA / anti-bot challenge appears, and ask the user to complete it manually.",
    "- If Chrome shows a Local Network Access prompt (`new.express.adobe.com wants to Look for and connect to any device on your local network`), click **Allow**.",
    "",
    "## Step 1: Connect Local AGY Hybrid Bridge Add-on",
    "1. Open or create the target project in Adobe Express.",
    "2. Ensure **Add-on Development** is enabled in Account Settings (one-time).",
    `3. Open **Add-ons > Your add-ons > Add-on testing**, enter \`${addonUrl}\`, accept the development terms checkbox, and open **AGY Express Hybrid Bridge** so the status dot turns green (\`Connected\`).`,
    ""
  ];

  if (templateQuery || resizeTarget) {
    lines.push("## Step 2: Template Selection & Canvas Setup");
    if (templateQuery) {
      lines.push(`- Search paid/premium Adobe Express templates for: **\`${templateQuery}\`** and apply a clean layout with editable text slots.`);
    }
    if (resizeTarget) {
      lines.push(`- Use Adobe Express **Resize** to set canvas format to: **\`${resizeTarget}\`**.`);
    }
    lines.push("");
  }

  if (aiActions.length > 0) {
    lines.push("## Step 3: Adobe Express Built-in Firefly AI Operations");
    for (const act of aiActions) {
      lines.push(`- Execute built-in AI action: **${act}**`);
    }
    lines.push("");
  }

  lines.push("## Step 4: Return Control to AGY Layer 2 Bridge");
  lines.push(
    "- Leave the Adobe Express editor tab open with the **AGY Express Hybrid Bridge** panel active, and report completion so AGY can execute precision `inspect`, `set-text`, `place-media`, and `export` via Document API."
  );

  const markdown = lines.join("\n") + "\n";
  if (outputPath) {
    const abs = path.resolve(outputPath);
    fs.mkdirSync(path.dirname(abs), { recursive: true });
    fs.writeFileSync(abs, markdown, "utf8");
  }

  return {
    ok: true,
    addonUrl,
    outputPath: outputPath ? path.resolve(outputPath) : null,
    briefMarkdown: markdown
  };
}

// ============================================================================
// MCP JSON-RPC 2.0 Server (stdio)
// ============================================================================

const MCP_TOOLS = [
  {
    name: "express_doctor",
    description: "Diagnose Adobe Express Hybrid Bridge SSL, runtime, Chrome DevToolsActivePort, and live Add-on connection.",
    inputSchema: { type: "object", properties: {} }
  },
  {
    name: "express_start_bridge",
    description: "Start local HTTPS/WSS Bridge Daemon (:5242/:5243) and Adobe Express Add-on server (:5241).",
    inputSchema: {
      type: "object",
      properties: {
        startAddonServer: { type: "boolean", description: "Whether to also launch ccweb-add-on-scripts (:5241). Default true." }
      }
    }
  },
  {
    name: "express_stop_bridge",
    description: "Stop the local Adobe Express Bridge Daemon and Add-on server.",
    inputSchema: { type: "object", properties: {} }
  },
  {
    name: "express_inspect_scene",
    description: "Inspect the active Adobe Express page scene graph and list all editable TextNodes in reading order.",
    inputSchema: {
      type: "object",
      properties: {
        maxDepth: { type: "number" },
        includeTextStyles: { type: "boolean" }
      }
    }
  },
  {
    name: "express_update_text",
    description: "Batch-update text content, typography, color, and position on Adobe Express TextNodes with unavailable-font auto-recovery.",
    inputSchema: {
      type: "object",
      properties: {
        updates: {
          type: "array",
          items: {
            type: "object",
            properties: {
              id: { type: "string" },
              textIndex: { type: "number" },
              matchText: { type: "string" },
              text: { type: "string" },
              fontSize: { type: "number" },
              colorHex: { type: "string" },
              fontPostscriptName: { type: "string" },
              x: { type: "number" },
              y: { type: "number" }
            }
          }
        }
      },
      required: ["updates"]
    }
  },
  {
    name: "express_add_text",
    description: "Create a new standalone TextNode on the active Adobe Express page.",
    inputSchema: {
      type: "object",
      properties: {
        text: { type: "string" },
        x: { type: "number" },
        y: { type: "number" },
        fontSize: { type: "number" },
        colorHex: { type: "string" },
        fontPostscriptName: { type: "string" }
      },
      required: ["text"]
    }
  },
  {
    name: "express_place_media",
    description: "Place a local image/SVG/GIF/video/audio onto the active Adobe Express page with exact coordinates.",
    inputSchema: {
      type: "object",
      properties: {
        filePath: { type: "string" },
        mode: { type: "string", enum: ["auto", "sandbox", "ui"] },
        x: { type: "number" },
        y: { type: "number" },
        width: { type: "number" },
        height: { type: "number" }
      },
      required: ["filePath"]
    }
  },
  {
    name: "express_export_rendition",
    description: "Export active page or entire document via addOnUISdk.app.document.createRenditions (png/jpg/pdf/mp4) directly to local disk.",
    inputSchema: {
      type: "object",
      properties: {
        outputPath: { type: "string" },
        format: { type: "string", enum: ["png", "jpg", "pdf", "mp4"] },
        range: { type: "string", enum: ["currentPage", "entireDocument"] },
        intent: { type: "string", enum: ["export", "preview"] }
      },
      required: ["outputPath"]
    }
  },
  {
    name: "express_browser_brief",
    description: "Generate a deterministic Layer 1 AGY browser subagent instruction brief for template selection & Firefly AI operations.",
    inputSchema: {
      type: "object",
      properties: {
        templateQuery: { type: "string" },
        resizeTarget: { type: "string" },
        aiActions: { type: "array", items: { type: "string" } },
        outputPath: { type: "string" }
      }
    }
  }
];

async function dispatchMcpTool(name, args = {}) {
  switch (name) {
    case "express_doctor":
      return await doctor();
    case "express_start_bridge":
      return await startBridge(args);
    case "express_stop_bridge":
      return await stopBridge();
    case "express_inspect_scene":
      return await inspectScene(args);
    case "express_update_text":
      return await setText(args);
    case "express_add_text":
      return await addText(args);
    case "express_place_media":
      return await placeMedia(args);
    case "express_export_rendition":
      return await exportRendition(args);
    case "express_browser_brief":
      return generateBrowserBrief(args);
    default:
      throw new Error(`Unknown MCP tool: ${name}`);
  }
}

function startMcpStdioServer() {
  let framingMode = null; // "lsp" | "ndjson"
  let buffer = Buffer.alloc(0);

  function sendMessage(msgObj) {
    const json = JSON.stringify(msgObj);
    if (framingMode === "lsp") {
      const len = Buffer.byteLength(json, "utf8");
      process.stdout.write(`Content-Length: ${len}\r\n\r\n${json}`);
    } else {
      process.stdout.write(`${json}\n`);
    }
  }

  async function handleRpc(req) {
    if (!req || typeof req !== "object") return;
    const { id, method, params } = req;

    if (method === "notifications/initialized" || id === undefined) {
      return;
    }
    if (method === "initialize") {
      sendMessage({
        jsonrpc: "2.0",
        id,
        result: {
          protocolVersion: "2024-11-05",
          capabilities: { tools: {} },
          serverInfo: { name: "adobe-express-mcp", version: "1.0.0" }
        }
      });
      return;
    }
    if (method === "tools/list") {
      sendMessage({ jsonrpc: "2.0", id, result: { tools: MCP_TOOLS } });
      return;
    }
    if (method === "tools/call") {
      try {
        const toolName = params && params.name;
        const toolArgs = (params && params.arguments) || {};
        const out = await dispatchMcpTool(toolName, toolArgs);
        sendMessage({
          jsonrpc: "2.0",
          id,
          result: {
            content: [{ type: "text", text: JSON.stringify(out, null, 2) }],
            isError: out && out.ok === false
          }
        });
      } catch (err) {
        sendMessage({
          jsonrpc: "2.0",
          id,
          result: {
            content: [{ type: "text", text: JSON.stringify({ ok: false, error: err.message }) }],
            isError: true
          }
        });
      }
      return;
    }
    sendMessage({
      jsonrpc: "2.0",
      id,
      error: { code: -32601, message: `Method not found: ${method}` }
    });
  }

  process.stdin.on("data", (chunk) => {
    buffer = Buffer.concat([buffer, chunk]);
    while (buffer.length > 0) {
      const preview = buffer.toString("utf8", 0, Math.min(buffer.length, 64));
      if (preview.startsWith("Content-Length:")) {
        if (!framingMode) framingMode = "lsp";
        const sepIdx = buffer.indexOf("\r\n\r\n");
        if (sepIdx < 0) return;
        const headerStr = buffer.toString("utf8", 0, sepIdx);
        const match = headerStr.match(/Content-Length:\s*(\d+)/i);
        if (!match) {
          buffer = Buffer.alloc(0);
          return;
        }
        const bodyLen = Number(match[1]);
        const totalLen = sepIdx + 4 + bodyLen;
        if (buffer.length < totalLen) return;
        const jsonStr = buffer.toString("utf8", sepIdx + 4, totalLen);
        buffer = buffer.subarray(totalLen);
        try {
          void handleRpc(JSON.parse(jsonStr));
        } catch (_) {}
      } else {
        if (!framingMode) framingMode = "ndjson";
        const nlIdx = buffer.indexOf("\n");
        if (nlIdx < 0) return;
        const line = buffer.toString("utf8", 0, nlIdx).trim();
        buffer = buffer.subarray(nlIdx + 1);
        if (line) {
          try {
            void handleRpc(JSON.parse(line));
          } catch (_) {}
        }
      }
    }
  });
}

if (require.main === module) {
  startMcpStdioServer();
}

module.exports = {
  ensureSessionConfig,
  setupRuntime,
  doctor,
  getBridgeStatus,
  startBridge,
  stopBridge,
  sendBridgeCommand,
  inspectScene,
  setText,
  addText,
  addShape,
  modifyNodes,
  placeMedia,
  exportRendition,
  generateBrowserBrief
};
