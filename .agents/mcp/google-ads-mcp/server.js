#!/usr/bin/env node
/**
 * Google Ads API (v26 REST) Local MCP Server (stdio JSON-RPC 2.0)
 *
 * Zero external npm dependencies (Node.js 18+ built-in fetch/http/crypto/fs only).
 * Supports both Content-Length framing and newline-delimited JSON-RPC.
 * Supports Windows, macOS, and Linux (including Antigravity Remote Agents VM).
 *
 * Built-in Billing Safety Guardrails:
 * 1. New YouTube Demand Gen campaigns are ALWAYS created as `PAUSED` (never auto-billed).
 * 2. Budget creation/updates enforce a configurable hard cap (`maxDailyBudget`, default 10,000 JPY).
 * 3. All mutating tools support `validate_only: true` (Google Ads API dry-run validation).
 *
 * Post-Sep 2026 Auth Model:
 * - Developer tokens were sunset on Sep 9, 2026; API access tier (Test/Explorer/Basic/Standard)
 *   is managed on the backing Google Cloud project. `developer-token` header is omitted unless
 *   explicitly configured for legacy compatibility.
 */

"use strict";

const fs = require("fs");
const path = require("path");
const os = require("os");
const http = require("http");
const crypto = require("crypto");
const { spawn } = require("child_process");

const IS_WIN = process.platform === "win32";
const IS_MAC = process.platform === "darwin";

const DEFAULT_API_VERSION = "v26";
const OAUTH_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth";
const OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token";
const SCOPE_ADWORDS = "https://www.googleapis.com/auth/adwords";
const TOKEN_REFRESH_MARGIN_MS = 5 * 60 * 1000;
const DEFAULT_MAX_DAILY_BUDGET = 10000; // JPY (currency units, converted to micros * 1_000_000)

let cachedEnvToken = null;

function getConfigDir() {
  if (process.env.GOOGLE_ADS_CONFIG_DIR) {
    return path.resolve(process.env.GOOGLE_ADS_CONFIG_DIR);
  }
  if (IS_WIN) {
    const base = process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local");
    return path.join(base, "google-ads-mcp");
  }
  if (IS_MAC) {
    return path.join(os.homedir(), "Library", "Application Support", "google-ads-mcp");
  }
  const base = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
  return path.join(base, "google-ads-mcp");
}

function getGeminiNotebookConfigFile() {
  if (IS_WIN) {
    const base = process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local");
    return path.join(base, "gemini-notebook-mcp", "config.json");
  }
  if (IS_MAC) {
    return path.join(os.homedir(), "Library", "Application Support", "gemini-notebook-mcp", "config.json");
  }
  const base = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
  return path.join(base, "gemini-notebook-mcp", "config.json");
}

function getConfigPaths() {
  const dir = getConfigDir();
  return {
    dir,
    configFile: path.join(dir, "config.json"),
    tokensFile: path.join(dir, "tokens.json")
  };
}

function ensurePrivateDir(dirPath) {
  if (!fs.existsSync(dirPath)) {
    fs.mkdirSync(dirPath, { recursive: true, mode: 0o700 });
  }
}

function writePrivateJson(filePath, data) {
  ensurePrivateDir(path.dirname(filePath));
  const payload = JSON.stringify(data, null, 2) + "\n";
  const tmpPath = `${filePath}.${process.pid}.tmp`;
  fs.writeFileSync(tmpPath, payload, { encoding: "utf8", mode: 0o600 });
  if (!IS_WIN) {
    try { fs.chmodSync(tmpPath, 0o600); } catch (_) {}
  }
  fs.renameSync(tmpPath, filePath);
}

function readJsonIfExists(filePath) {
  if (!filePath || !fs.existsSync(filePath)) return null;
  try {
    const raw = fs.readFileSync(filePath, "utf8");
    if (!raw || !raw.trim()) return null;
    return JSON.parse(raw);
  } catch (_) {
    return null;
  }
}

function maskSecret(val) {
  if (!val || typeof val !== "string") return null;
  if (val.length <= 10) return "***";
  return `${val.slice(0, 6)}...${val.slice(-4)}`;
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function normalizeCustomerId(raw) {
  const digits = String(raw || "").replace(/[^\d]/g, "");
  if (!digits) return "";
  if (!/^\d{10}$/.test(digits)) {
    throw new Error(`Invalid Google Ads customer ID '${raw}': must be 10 digits (e.g. 4228013006 or 422-801-3006).`);
  }
  return digits;
}

function formatCustomerId(digits) {
  const d = String(digits || "").replace(/[^\d]/g, "");
  if (d.length !== 10) return d;
  return `${d.slice(0, 3)}-${d.slice(3, 6)}-${d.slice(6)}`;
}

function toMicros(amount) {
  const n = Number(amount);
  if (!Number.isFinite(n) || n <= 0) {
    throw new Error(`Invalid positive amount: ${amount}`);
  }
  return String(Math.round(n * 1_000_000));
}

function fromMicros(micros) {
  if (micros === undefined || micros === null || micros === "") return 0;
  return Math.round((Number(micros) / 1_000_000) * 100) / 100;
}

function getUploadDirs() {
  const dirs = [];
  if (process.env.ANTIGRAVITY_UPLOAD_DIR) {
    dirs.push(path.resolve(process.env.ANTIGRAVITY_UPLOAD_DIR));
  }
  if (!IS_WIN) {
    dirs.push("/home/antigravity/upload");
  }
  return dirs.filter((d, idx) => d && dirs.indexOf(d) === idx && fs.existsSync(d));
}

function seedFromUploadDirIfNeeded(paths) {
  let cfg = readJsonIfExists(paths.configFile);
  let tokens = readJsonIfExists(paths.tokensFile);
  if (cfg && cfg.clientId && tokens && (tokens.refresh_token || tokens.access_token)) {
    return { cfg, tokens };
  }

  for (const dir of getUploadDirs()) {
    if (!cfg || !cfg.clientId) {
      const parsed = readJsonIfExists(path.join(dir, "google-ads-config.json"));
      if (parsed && typeof parsed.clientId === "string" && parsed.clientId) {
        cfg = parsed;
        try { writePrivateJson(paths.configFile, cfg); } catch (_) {}
      }
    }
    if (!tokens || (!tokens.refresh_token && !tokens.access_token)) {
      const parsed = readJsonIfExists(path.join(dir, "google-ads-tokens.json"));
      if (parsed && (typeof parsed.refresh_token === "string" || typeof parsed.access_token === "string")) {
        tokens = parsed;
        try { writePrivateJson(paths.tokensFile, tokens); } catch (_) {}
      }
    }
  }
  return { cfg, tokens };
}

function saveOAuthClientConfig({
  client_secret_path,
  client_id,
  client_secret,
  project_id,
  customer_id,
  login_customer_id,
  max_daily_budget,
  api_version,
  reuse_gemini_notebook = false
} = {}) {
  const paths = getConfigPaths();
  const existing = readJsonIfExists(paths.configFile) || {};

  let resolvedClientId = client_id || existing.clientId || null;
  let resolvedClientSecret = client_secret !== undefined ? client_secret : (existing.clientSecret || "");
  let resolvedProjectId = project_id || existing.projectId || null;
  const resolvedCustomerId = customer_id
    ? normalizeCustomerId(customer_id)
    : (existing.defaultCustomerId || null);
  const resolvedLoginCustomerId = login_customer_id === ""
    ? null
    : (login_customer_id ? normalizeCustomerId(login_customer_id) : (existing.loginCustomerId || null));
  const resolvedMaxBudget = max_daily_budget !== undefined
    ? Number(max_daily_budget)
    : (existing.maxDailyBudget !== undefined ? Number(existing.maxDailyBudget) : DEFAULT_MAX_DAILY_BUDGET);
  if (!Number.isFinite(resolvedMaxBudget) || resolvedMaxBudget <= 0) {
    return { ok: false, error: `Invalid max_daily_budget: ${max_daily_budget}` };
  }
  const resolvedApiVersion = String(api_version || existing.apiVersion || DEFAULT_API_VERSION).trim();
  if (!/^v\d+$/.test(resolvedApiVersion)) {
    return { ok: false, error: `Invalid api_version '${resolvedApiVersion}': expected format like 'v26'.` };
  }

  if (reuse_gemini_notebook) {
    const gnbPath = getGeminiNotebookConfigFile();
    const gnb = readJsonIfExists(gnbPath);
    if (!gnb || !gnb.clientId) {
      return { ok: false, error: `gemini-notebook-mcp config not found at: ${gnbPath}` };
    }
    resolvedClientId = gnb.clientId;
    resolvedClientSecret = gnb.clientSecret || "";
    if (!resolvedProjectId && gnb.projectId) resolvedProjectId = gnb.projectId;
  }

  if (client_secret_path) {
    const absPath = path.resolve(client_secret_path);
    if (!fs.existsSync(absPath)) {
      return { ok: false, error: `client_secret file not found: ${absPath}` };
    }
    const parsed = readJsonIfExists(absPath);
    if (!parsed) return { ok: false, error: `Failed to parse JSON from: ${absPath}` };
    const block = parsed.installed || parsed.web || parsed;
    if (!block.client_id) {
      return { ok: false, error: "JSON does not contain 'installed.client_id' or 'client_id'." };
    }
    resolvedClientId = block.client_id;
    resolvedClientSecret = block.client_secret || "";
    if (!resolvedProjectId && block.project_id) resolvedProjectId = block.project_id;
  }

  if (!resolvedClientId) {
    return {
      ok: false,
      error: "client_id is required (pass --reuse-gemini-notebook, --client-secret <json>, or --client-id <id>)."
    };
  }

  const nextConfig = {
    projectId: resolvedProjectId ? String(resolvedProjectId).trim() : null,
    clientId: String(resolvedClientId).trim(),
    clientSecret: String(resolvedClientSecret || "").trim(),
    scope: SCOPE_ADWORDS,
    defaultCustomerId: resolvedCustomerId,
    loginCustomerId: resolvedLoginCustomerId,
    apiVersion: resolvedApiVersion,
    maxDailyBudget: resolvedMaxBudget,
    updatedAt: new Date().toISOString()
  };

  writePrivateJson(paths.configFile, nextConfig);

  return {
    ok: true,
    config_file: paths.configFile,
    project_id: nextConfig.projectId,
    client_id_masked: maskSecret(nextConfig.clientId),
    has_client_secret: Boolean(nextConfig.clientSecret),
    scope: nextConfig.scope,
    default_customer_id: nextConfig.defaultCustomerId ? formatCustomerId(nextConfig.defaultCustomerId) : null,
    login_customer_id: nextConfig.loginCustomerId ? formatCustomerId(nextConfig.loginCustomerId) : null,
    api_version: nextConfig.apiVersion,
    max_daily_budget: nextConfig.maxDailyBudget
  };
}

async function refreshAccessToken({ clientId, clientSecret, refreshToken }) {
  const params = new URLSearchParams({
    client_id: clientId,
    refresh_token: refreshToken,
    grant_type: "refresh_token"
  });
  if (clientSecret) params.set("client_secret", clientSecret);

  const resp = await fetch(OAUTH_TOKEN_URL, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: params.toString()
  });
  const text = await resp.text();
  let data = null;
  try { data = JSON.parse(text); } catch (_) {}

  if (!resp.ok || !data || !data.access_token) {
    const errDesc = (data && (data.error_description || data.error)) || `HTTP ${resp.status}`;
    throw new Error(`Google Ads OAuth token refresh failed: ${errDesc}`);
  }

  const expiresInSec = Number(data.expires_in || 3600);
  return {
    access_token: data.access_token,
    refresh_token: data.refresh_token || refreshToken,
    token_type: data.token_type || "Bearer",
    scope: data.scope || SCOPE_ADWORDS,
    expiry_date: Date.now() + expiresInSec * 1000
  };
}

async function resolveAuthContext({ forceRefresh = false } = {}) {
  const paths = getConfigPaths();
  const seeded = seedFromUploadDirIfNeeded(paths);
  const cfg = seeded.cfg || {};
  const tokens = seeded.tokens;

  const apiVersion = process.env.GOOGLE_ADS_API_VERSION || cfg.apiVersion || DEFAULT_API_VERSION;
  const defaultCustomerId = process.env.GOOGLE_ADS_CUSTOMER_ID
    ? normalizeCustomerId(process.env.GOOGLE_ADS_CUSTOMER_ID)
    : (cfg.defaultCustomerId || null);
  const loginCustomerId = process.env.GOOGLE_ADS_LOGIN_CUSTOMER_ID
    ? normalizeCustomerId(process.env.GOOGLE_ADS_LOGIN_CUSTOMER_ID)
    : (cfg.loginCustomerId || null);
  const maxDailyBudget = process.env.GOOGLE_ADS_MAX_DAILY_BUDGET
    ? Number(process.env.GOOGLE_ADS_MAX_DAILY_BUDGET)
    : (cfg.maxDailyBudget !== undefined ? Number(cfg.maxDailyBudget) : DEFAULT_MAX_DAILY_BUDGET);

  if (process.env.GOOGLE_ADS_ACCESS_TOKEN) {
    return {
      source: "env_access_token",
      accessToken: process.env.GOOGLE_ADS_ACCESS_TOKEN.trim(),
      apiVersion,
      defaultCustomerId,
      loginCustomerId,
      maxDailyBudget,
      expiryDate: null
    };
  }

  if (cfg.clientId && tokens && (tokens.access_token || tokens.refresh_token)) {
    const now = Date.now();
    const expiry = Number(tokens.expiry_date || 0);
    if (!forceRefresh && tokens.access_token && expiry - now > TOKEN_REFRESH_MARGIN_MS) {
      return {
        source: "local_oauth_cached",
        accessToken: tokens.access_token,
        apiVersion,
        defaultCustomerId,
        loginCustomerId,
        maxDailyBudget,
        expiryDate: expiry
      };
    }
    if (tokens.refresh_token) {
      const refreshed = await refreshAccessToken({
        clientId: cfg.clientId,
        clientSecret: cfg.clientSecret || "",
        refreshToken: tokens.refresh_token
      });
      const updated = { ...refreshed, updatedAt: new Date().toISOString() };
      try { writePrivateJson(paths.tokensFile, updated); } catch (_) {}
      return {
        source: "local_oauth_refreshed",
        accessToken: refreshed.access_token,
        apiVersion,
        defaultCustomerId,
        loginCustomerId,
        maxDailyBudget,
        expiryDate: refreshed.expiry_date
      };
    }
    if (!forceRefresh && tokens.access_token) {
      return {
        source: "local_oauth_unverified",
        accessToken: tokens.access_token,
        apiVersion,
        defaultCustomerId,
        loginCustomerId,
        maxDailyBudget,
        expiryDate: expiry || null
      };
    }
  }

  if (process.env.GOOGLE_ADS_CLIENT_ID && process.env.GOOGLE_ADS_REFRESH_TOKEN) {
    const now = Date.now();
    if (!forceRefresh && cachedEnvToken && cachedEnvToken.expiryDate - now > TOKEN_REFRESH_MARGIN_MS) {
      return {
        source: "env_oauth_cached",
        accessToken: cachedEnvToken.accessToken,
        apiVersion,
        defaultCustomerId,
        loginCustomerId,
        maxDailyBudget,
        expiryDate: cachedEnvToken.expiryDate
      };
    }
    const refreshed = await refreshAccessToken({
      clientId: process.env.GOOGLE_ADS_CLIENT_ID.trim(),
      clientSecret: (process.env.GOOGLE_ADS_CLIENT_SECRET || "").trim(),
      refreshToken: process.env.GOOGLE_ADS_REFRESH_TOKEN.trim()
    });
    cachedEnvToken = {
      accessToken: refreshed.access_token,
      expiryDate: refreshed.expiry_date
    };
    return {
      source: "env_oauth_refreshed",
      accessToken: refreshed.access_token,
      apiVersion,
      defaultCustomerId,
      loginCustomerId,
      maxDailyBudget,
      expiryDate: refreshed.expiry_date
    };
  }

  throw new Error(
    "Google Ads OAuth credentials not configured. Run:\n" +
      "  1) node .agents/mcp/google-ads-mcp/cli.js auth-setup --reuse-gemini-notebook --customer-id <10-digit-ID>\n" +
      "  2) node .agents/mcp/google-ads-mcp/cli.js login"
  );
}

function openUrlInBrowser(url) {
  try {
    if (IS_WIN) {
      spawn("rundll32.exe", ["url.dll,FileProtocolHandler", url], { stdio: "ignore", detached: true, windowsHide: true }).unref();
    } else if (IS_MAC) {
      spawn("open", [url], { stdio: "ignore", detached: true }).unref();
    } else {
      spawn("xdg-open", [url], { stdio: "ignore", detached: true }).unref();
    }
  } catch (_) {}
}

async function runOAuthLoginFlow({ port = 0, open_browser = true, timeout_ms = 240000 } = {}) {
  const paths = getConfigPaths();
  const cfg = readJsonIfExists(paths.configFile);
  if (!cfg || !cfg.clientId) {
    return {
      ok: false,
      error: `OAuth client config not found at ${paths.configFile}. Run 'auth-setup' first.`
    };
  }

  const state = crypto.randomBytes(24).toString("hex");
  const codeVerifier = crypto.randomBytes(32).toString("base64url");
  const codeChallenge = crypto.createHash("sha256").update(codeVerifier).digest("base64url");

  return new Promise((resolve) => {
    let settled = false;
    let timer = null;
    let boundPort = port;

    const server = http.createServer(async (req, res) => {
      try {
        const activePort = (server.address() && server.address().port) || boundPort;
        const reqUrl = new URL(req.url, `http://127.0.0.1:${activePort}`);
        if (reqUrl.pathname !== "/callback") {
          res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
          res.end("Not found");
          return;
        }
        const errParam = reqUrl.searchParams.get("error");
        const returnedState = reqUrl.searchParams.get("state");
        const code = reqUrl.searchParams.get("code");

        if (errParam) {
          res.writeHead(400, { "Content-Type": "text/html; charset=utf-8" });
          res.end("<h1>Google Ads Authentication Cancelled / Failed</h1><p>You may close this tab.</p>");
          finish({ ok: false, error: `OAuth authorization error: ${errParam}` });
          return;
        }
        if (returnedState !== state || !code) {
          res.writeHead(400, { "Content-Type": "text/html; charset=utf-8" });
          res.end("<h1>Invalid OAuth callback</h1><p>State mismatch or missing code.</p>");
          finish({ ok: false, error: "Invalid OAuth callback (state mismatch or missing code)." });
          return;
        }

        const redirectUri = `http://127.0.0.1:${activePort}/callback`;
        const bodyParams = new URLSearchParams({
          code,
          client_id: cfg.clientId,
          redirect_uri: redirectUri,
          grant_type: "authorization_code",
          code_verifier: codeVerifier
        });
        if (cfg.clientSecret) bodyParams.set("client_secret", cfg.clientSecret);

        const tokenResp = await fetch(OAUTH_TOKEN_URL, {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: bodyParams.toString()
        });
        const tokenData = await tokenResp.json().catch(() => null);
        if (!tokenResp.ok || !tokenData || !tokenData.access_token) {
          const msg = (tokenData && (tokenData.error_description || tokenData.error)) || `HTTP ${tokenResp.status}`;
          res.writeHead(500, { "Content-Type": "text/html; charset=utf-8" });
          res.end(`<h1>Token exchange failed</h1><p>${escapeHtml(msg)}</p>`);
          finish({ ok: false, error: `Token exchange failed: ${msg}` });
          return;
        }

        const existingTokens = readJsonIfExists(paths.tokensFile) || {};
        const expiresIn = Number(tokenData.expires_in || 3600);
        const saved = {
          access_token: tokenData.access_token,
          refresh_token: tokenData.refresh_token || existingTokens.refresh_token || null,
          token_type: tokenData.token_type || "Bearer",
          scope: tokenData.scope || SCOPE_ADWORDS,
          expiry_date: Date.now() + expiresIn * 1000,
          updatedAt: new Date().toISOString()
        };
        writePrivateJson(paths.tokensFile, saved);

        res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
        res.end("<h1>Google Ads MCP Authentication Successful</h1><p>You may close this tab and return to Antigravity.</p>");
        finish({
          ok: true,
          tokens_file: paths.tokensFile,
          scope: saved.scope,
          has_refresh_token: Boolean(saved.refresh_token),
          expiry_iso: new Date(saved.expiry_date).toISOString()
        });
      } catch (err) {
        if (!res.headersSent) {
          res.writeHead(500, { "Content-Type": "text/plain; charset=utf-8" });
          res.end("Internal OAuth callback error.");
        }
        finish({ ok: false, error: String(err.message || err) });
      }
    });

    function finish(result) {
      if (settled) return;
      settled = true;
      if (timer) clearTimeout(timer);
      try { server.close(); } catch (_) {}
      resolve(result);
    }

    server.on("error", (err) => {
      finish({ ok: false, error: `OAuth loopback server error: ${err.message}` });
    });

    server.listen(port, "127.0.0.1", () => {
      boundPort = server.address().port;
      const redirectUri = `http://127.0.0.1:${boundPort}/callback`;
      const authParams = new URLSearchParams({
        client_id: cfg.clientId,
        redirect_uri: redirectUri,
        response_type: "code",
        scope: SCOPE_ADWORDS,
        access_type: "offline",
        prompt: "consent",
        state,
        code_challenge: codeChallenge,
        code_challenge_method: "S256"
      });
      const authUrl = `${OAUTH_AUTH_URL}?${authParams.toString()}`;
      console.error(`[google-ads-mcp] Open this URL to authorize Google Ads:\n${authUrl}`);
      if (open_browser) openUrlInBrowser(authUrl);
      timer = setTimeout(() => {
        finish({ ok: false, error: `OAuth login timed out after ${Math.round(timeout_ms / 1000)}s.` });
      }, timeout_ms);
    });
  });
}

async function googleAdsRequest(relPath, { method = "GET", body = null, loginCustomerId = null } = {}) {
  for (let attempt = 0; attempt < 2; attempt++) {
    const auth = await resolveAuthContext({ forceRefresh: attempt === 1 });
    const url = `https://googleads.googleapis.com/${auth.apiVersion}/${relPath.replace(/^\/+/, "")}`;
    const headers = {
      Authorization: `Bearer ${auth.accessToken}`,
      Accept: "application/json"
    };
    const effLoginCid = loginCustomerId ? normalizeCustomerId(loginCustomerId) : auth.loginCustomerId;
    if (effLoginCid) {
      headers["login-customer-id"] = effLoginCid;
    }
    if (process.env.GOOGLE_ADS_DEVELOPER_TOKEN) {
      headers["developer-token"] = process.env.GOOGLE_ADS_DEVELOPER_TOKEN.trim();
    }

    const fetchOpts = { method, headers };
    if (body !== null && body !== undefined) {
      headers["Content-Type"] = "application/json";
      fetchOpts.body = JSON.stringify(body);
    }

    const resp = await fetch(url, fetchOpts);
    const text = await resp.text();
    let data = null;
    try { data = text ? JSON.parse(text) : {}; } catch (_) { data = { raw: text }; }

    if (resp.status === 401 && attempt === 0) {
      continue;
    }
    if (!resp.ok) {
      const requestId = resp.headers.get("request-id") || null;
      const errObj = Array.isArray(data) ? data[0] : data;
      const detail = errObj && errObj.error ? (errObj.error.message || JSON.stringify(errObj.error)) : text.slice(0, 400);
      const errDetails = errObj && errObj.error && errObj.error.details ? ` | details: ${JSON.stringify(errObj.error.details).slice(0, 600)}` : "";
      throw new Error(`Google Ads API error (${resp.status}${requestId ? `, req=${requestId}` : ""}): ${detail}${errDetails}`);
    }
    return { data, auth, requestId: resp.headers.get("request-id") || null };
  }
  throw new Error("Google Ads API request failed after token refresh retry.");
}

async function resolveTargetCustomerId(explicitCustomerId) {
  if (explicitCustomerId) return normalizeCustomerId(explicitCustomerId);
  const auth = await resolveAuthContext();
  if (auth.defaultCustomerId) return auth.defaultCustomerId;
  throw new Error("customer_id is required (pass customer_id or set default via 'auth-setup --customer-id <10-digit-ID>').");
}

function getConfiguredMaxDailyBudget() {
  const paths = getConfigPaths();
  const seeded = seedFromUploadDirIfNeeded(paths);
  const cfg = seeded.cfg || {};
  const raw = process.env.GOOGLE_ADS_MAX_DAILY_BUDGET !== undefined && process.env.GOOGLE_ADS_MAX_DAILY_BUDGET !== ""
    ? Number(process.env.GOOGLE_ADS_MAX_DAILY_BUDGET)
    : (cfg.maxDailyBudget !== undefined ? Number(cfg.maxDailyBudget) : DEFAULT_MAX_DAILY_BUDGET);
  if (!Number.isFinite(raw) || raw <= 0) {
    return DEFAULT_MAX_DAILY_BUDGET;
  }
  return raw;
}

function enforceBudgetCap(dailyBudgetAmount, maxDailyBudget) {
  const cap = Number.isFinite(Number(maxDailyBudget)) && Number(maxDailyBudget) > 0
    ? Number(maxDailyBudget)
    : DEFAULT_MAX_DAILY_BUDGET;
  const n = Number(dailyBudgetAmount);
  if (!Number.isFinite(n) || n <= 0) {
    throw new Error(`daily_budget must be a positive number (received: ${dailyBudgetAmount}).`);
  }
  if (n > cap) {
    throw new Error(
      `SAFETY BLOCK: Requested daily_budget (${n}) exceeds configured hard cap (${cap}). ` +
      `Raise cap explicitly via set_safety_limits only after user confirmation.`
    );
  }
  return n;
}

async function getGoogleAdsStatus({ live_check = false } = {}) {
  const paths = getConfigPaths();
  const seeded = seedFromUploadDirIfNeeded(paths);
  const cfg = seeded.cfg || {};
  const tokens = seeded.tokens;

  const result = {
    ok: true,
    config_dir: paths.dir,
    config_exists: Boolean(cfg.clientId),
    tokens_exists: Boolean(tokens && (tokens.refresh_token || tokens.access_token)),
    has_refresh_token: Boolean(tokens && tokens.refresh_token),
    project_id: cfg.projectId || null,
    client_id_masked: cfg.clientId ? maskSecret(cfg.clientId) : null,
    api_version: process.env.GOOGLE_ADS_API_VERSION || cfg.apiVersion || DEFAULT_API_VERSION,
    default_customer_id: cfg.defaultCustomerId ? formatCustomerId(cfg.defaultCustomerId) : null,
    login_customer_id: cfg.loginCustomerId ? formatCustomerId(cfg.loginCustomerId) : null,
    max_daily_budget: cfg.maxDailyBudget !== undefined ? cfg.maxDailyBudget : DEFAULT_MAX_DAILY_BUDGET,
    token_expiry_iso: tokens && tokens.expiry_date ? new Date(tokens.expiry_date).toISOString() : null,
    authenticated: Boolean((cfg.clientId && tokens && (tokens.refresh_token || tokens.access_token)) || process.env.GOOGLE_ADS_ACCESS_TOKEN || (process.env.GOOGLE_ADS_CLIENT_ID && process.env.GOOGLE_ADS_REFRESH_TOKEN))
  };

  if (live_check) {
    try {
      const { data, auth, requestId } = await googleAdsRequest("customers:listAccessibleCustomers");
      const resourceNames = data.resourceNames || [];
      result.live_check = {
        ok: true,
        auth_source: auth.source,
        request_id: requestId,
        accessible_customers_count: resourceNames.length,
        accessible_customers: resourceNames.map((rn) => formatCustomerId(rn.replace("customers/", "")))
      };
    } catch (err) {
      result.ok = false;
      result.live_check = { ok: false, error: String(err.message || err) };
    }
  }
  return result;
}

async function listGoogleAdsAccounts({ include_details = true } = {}) {
  const { data, requestId } = await googleAdsRequest("customers:listAccessibleCustomers");
  const resourceNames = data.resourceNames || [];
  const accounts = [];

  for (const rn of resourceNames) {
    const cid = rn.replace("customers/", "");
    if (!include_details) {
      accounts.push({ resourceName: rn, customerId: formatCustomerId(cid) });
      continue;
    }
    try {
      const q = "SELECT customer.id, customer.descriptive_name, customer.currency_code, customer.time_zone, customer.manager, customer.test_account, customer.status FROM customer LIMIT 1";
      const { data: sr } = await googleAdsRequest(`customers/${cid}/googleAds:search`, {
        method: "POST",
        body: { query: q }
      });
      const row = (sr.results && sr.results[0] && sr.results[0].customer) || {};
      accounts.push({
        resourceName: rn,
        customerId: formatCustomerId(cid),
        descriptiveName: row.descriptiveName || null,
        currencyCode: row.currencyCode || null,
        timeZone: row.timeZone || null,
        isManager: Boolean(row.manager),
        isTestAccount: Boolean(row.testAccount),
        status: row.status || null
      });
    } catch (err) {
      accounts.push({
        resourceName: rn,
        customerId: formatCustomerId(cid),
        detailError: String(err.message || err)
      });
    }
  }

  return { ok: true, request_id: requestId, accounts };
}

async function queryGoogleAdsGaql({ customer_id, query, page_size = 100, page_token, login_customer_id } = {}) {
  if (!query || !String(query).trim()) throw new Error("query (GAQL) is required.");
  const cid = await resolveTargetCustomerId(customer_id);
  const body = { query: String(query).trim(), pageSize: Number(page_size) || 100 };
  if (page_token) body.pageToken = page_token;

  const { data, requestId } = await googleAdsRequest(`customers/${cid}/googleAds:search`, {
    method: "POST",
    body,
    loginCustomerId: login_customer_id
  });
  return {
    ok: true,
    customer_id: formatCustomerId(cid),
    request_id: requestId,
    count: (data.results || []).length,
    nextPageToken: data.nextPageToken || null,
    results: data.results || []
  };
}

async function listGoogleAdsCampaigns({ customer_id, include_removed = false, date_range = "LAST_30_DAYS", login_customer_id } = {}) {
  const cid = await resolveTargetCustomerId(customer_id);
  const whereClause = include_removed ? "" : "WHERE campaign.status != 'REMOVED'";
  const safeRange = String(date_range || "LAST_30_DAYS").replace(/[^A-Z0-9_]/g, "");
  const query = `
    SELECT
      campaign.id,
      campaign.name,
      campaign.status,
      campaign.advertising_channel_type,
      campaign.bidding_strategy_type,
      campaign_budget.resource_name,
      campaign_budget.amount_micros,
      metrics.impressions,
      metrics.clicks,
      metrics.video_views,
      metrics.cost_micros,
      metrics.conversions
    FROM campaign
    ${whereClause}
    ${safeRange ? (whereClause ? `AND segments.date DURING ${safeRange}` : `WHERE segments.date DURING ${safeRange}`) : ""}
    ORDER BY metrics.cost_micros DESC
    LIMIT 100
  `.trim();

  // Fallback query without segments.date so paused/zero-impression campaigns always appear
  const listQuery = `
    SELECT
      campaign.id,
      campaign.name,
      campaign.status,
      campaign.advertising_channel_type,
      campaign.bidding_strategy_type,
      campaign_budget.resource_name,
      campaign_budget.amount_micros
    FROM campaign
    ${whereClause}
    ORDER BY campaign.id DESC
    LIMIT 100
  `.trim();

  const { data: listData, requestId } = await googleAdsRequest(`customers/${cid}/googleAds:search`, {
    method: "POST",
    body: { query: listQuery, pageSize: 100 },
    loginCustomerId: login_customer_id
  });

  const metricsMap = new Map();
  if (safeRange) {
    try {
      const { data: mData } = await googleAdsRequest(`customers/${cid}/googleAds:search`, {
        method: "POST",
        body: { query, pageSize: 100 },
        loginCustomerId: login_customer_id
      });
      for (const r of (mData.results || [])) {
        if (r.campaign && r.campaign.id) {
          metricsMap.set(String(r.campaign.id), r.metrics || {});
        }
      }
    } catch (_) {}
  }

  const campaigns = (listData.results || []).map((r) => {
    const c = r.campaign || {};
    const b = r.campaignBudget || {};
    const m = metricsMap.get(String(c.id)) || {};
    return {
      id: c.id,
      resourceName: c.resourceName,
      name: c.name,
      status: c.status,
      channelType: c.advertisingChannelType,
      biddingStrategyType: c.biddingStrategyType,
      budgetResourceName: b.resourceName || null,
      dailyBudget: fromMicros(b.amountMicros),
      metrics_period: safeRange || null,
      impressions: Number(m.impressions || 0),
      videoViews: Number(m.videoViews || 0),
      clicks: Number(m.clicks || 0),
      cost: fromMicros(m.costMicros),
      conversions: Number(m.conversions || 0)
    };
  });

  return { ok: true, customer_id: formatCustomerId(cid), request_id: requestId, count: campaigns.length, campaigns };
}

async function getYoutubeAdsReport({
  customer_id,
  date_range = "LAST_30_DAYS",
  start_date,
  end_date,
  breakdown = "campaign",
  limit = 100,
  login_customer_id
} = {}) {
  const cid = await resolveTargetCustomerId(customer_id);
  let dateFilter = "";
  if (start_date || end_date) {
    if (!start_date || !end_date) {
      throw new Error("Both start_date and end_date (YYYY-MM-DD) are required when using a custom date range.");
    }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(start_date) || !/^\d{4}-\d{2}-\d{2}$/.test(end_date)) {
      throw new Error("start_date and end_date must be formatted as YYYY-MM-DD.");
    }
    dateFilter = `segments.date BETWEEN '${start_date}' AND '${end_date}'`;
  } else {
    const safeRange = String(date_range || "LAST_30_DAYS").replace(/[^A-Z0-9_]/g, "");
    dateFilter = `segments.date DURING ${safeRange}`;
  }

  const b = String(breakdown || "campaign").toLowerCase();
  let fromResource = "campaign";
  let selectCols = [
    "campaign.id",
    "campaign.name",
    "campaign.status",
    "campaign.advertising_channel_type"
  ];
  if (b === "date") {
    selectCols.push("segments.date");
  } else if (b === "device") {
    selectCols.push("segments.device");
  } else if (b === "adgroup") {
    fromResource = "ad_group";
    selectCols.push("ad_group.id", "ad_group.name", "ad_group.status");
  }

  const metricCols = [
    "metrics.impressions",
    "metrics.video_views",
    "metrics.video_view_rate",
    "metrics.average_cpv",
    "metrics.clicks",
    "metrics.ctr",
    "metrics.cost_micros",
    "metrics.conversions"
  ];

  const query = `
    SELECT ${[...selectCols, ...metricCols].join(", ")}
    FROM ${fromResource}
    WHERE campaign.advertising_channel_type IN ('VIDEO', 'DEMAND_GEN')
      AND ${dateFilter}
    ORDER BY metrics.cost_micros DESC
    LIMIT ${Math.max(1, Math.min(Number(limit) || 100, 1000))}
  `.trim();

  const { data, requestId } = await googleAdsRequest(`customers/${cid}/googleAds:search`, {
    method: "POST",
    body: { query, pageSize: 1000 },
    loginCustomerId: login_customer_id
  });

  const rows = (data.results || []).map((r) => {
    const m = r.metrics || {};
    const out = {
      campaignId: r.campaign && r.campaign.id,
      campaignName: r.campaign && r.campaign.name,
      channelType: r.campaign && r.campaign.advertisingChannelType,
      status: r.campaign && r.campaign.status
    };
    if (r.segments && r.segments.date) out.date = r.segments.date;
    if (r.segments && r.segments.device) out.device = r.segments.device;
    if (r.adGroup) {
      out.adGroupId = r.adGroup.id;
      out.adGroupName = r.adGroup.name;
      out.adGroupStatus = r.adGroup.status;
    }
    out.impressions = Number(m.impressions || 0);
    out.videoViews = Number(m.videoViews || 0);
    out.videoViewRate = m.videoViewRate !== undefined ? Number(m.videoViewRate) : 0;
    out.averageCpv = fromMicros(m.averageCpv);
    out.clicks = Number(m.clicks || 0);
    out.ctr = m.ctr !== undefined ? Number(m.ctr) : 0;
    out.cost = fromMicros(m.costMicros);
    out.conversions = Number(m.conversions || 0);
    return out;
  });

  return {
    ok: true,
    customer_id: formatCustomerId(cid),
    request_id: requestId,
    breakdown: b,
    count: rows.length,
    rows
  };
}

async function listGoogleAdsAdGroups({ customer_id, campaign_id, include_removed = false, login_customer_id } = {}) {
  const cid = await resolveTargetCustomerId(customer_id);
  const conds = [];
  if (!include_removed) conds.push("ad_group.status != 'REMOVED'");
  if (campaign_id) {
    const cleanCid = String(campaign_id).replace(/[^\d]/g, "");
    if (!cleanCid) throw new Error(`Invalid campaign_id: ${campaign_id}`);
    conds.push(`campaign.id = ${cleanCid}`);
  }
  const where = conds.length ? `WHERE ${conds.join(" AND ")}` : "";
  const query = `
    SELECT
      campaign.id,
      campaign.name,
      ad_group.id,
      ad_group.name,
      ad_group.status,
      ad_group.type
    FROM ad_group
    ${where}
    ORDER BY ad_group.id DESC
    LIMIT 100
  `.trim();

  const { data, requestId } = await googleAdsRequest(`customers/${cid}/googleAds:search`, {
    method: "POST",
    body: { query, pageSize: 100 },
    loginCustomerId: login_customer_id
  });
  return {
    ok: true,
    customer_id: formatCustomerId(cid),
    request_id: requestId,
    count: (data.results || []).length,
    adGroups: (data.results || []).map((r) => ({
      campaignId: r.campaign && r.campaign.id,
      campaignName: r.campaign && r.campaign.name,
      id: r.adGroup && r.adGroup.id,
      resourceName: r.adGroup && r.adGroup.resourceName,
      name: r.adGroup && r.adGroup.name,
      status: r.adGroup && r.adGroup.status,
      type: r.adGroup && r.adGroup.type
    }))
  };
}

async function listGoogleAdsAds({ customer_id, campaign_id, login_customer_id } = {}) {
  const cid = await resolveTargetCustomerId(customer_id);
  const conds = ["ad_group_ad.status != 'REMOVED'"];
  if (campaign_id) {
    const cleanCid = String(campaign_id).replace(/[^\d]/g, "");
    if (!cleanCid) throw new Error(`Invalid campaign_id: ${campaign_id}`);
    conds.push(`campaign.id = ${cleanCid}`);
  }
  const query = `
    SELECT
      campaign.id,
      campaign.name,
      ad_group.id,
      ad_group.name,
      ad_group_ad.status,
      ad_group_ad.ad.id,
      ad_group_ad.ad.name,
      ad_group_ad.ad.type,
      ad_group_ad.policy_summary.approval_status,
      ad_group_ad.policy_summary.review_status
    FROM ad_group_ad
    WHERE ${conds.join(" AND ")}
    LIMIT 100
  `.trim();

  const { data, requestId } = await googleAdsRequest(`customers/${cid}/googleAds:search`, {
    method: "POST",
    body: { query, pageSize: 100 },
    loginCustomerId: login_customer_id
  });
  return {
    ok: true,
    customer_id: formatCustomerId(cid),
    request_id: requestId,
    count: (data.results || []).length,
    ads: (data.results || []).map((r) => ({
      campaignId: r.campaign && r.campaign.id,
      campaignName: r.campaign && r.campaign.name,
      adGroupId: r.adGroup && r.adGroup.id,
      adGroupName: r.adGroup && r.adGroup.name,
      status: r.adGroupAd && r.adGroupAd.status,
      adId: r.adGroupAd && r.adGroupAd.ad && r.adGroupAd.ad.id,
      adName: r.adGroupAd && r.adGroupAd.ad && r.adGroupAd.ad.name,
      adType: r.adGroupAd && r.adGroupAd.ad && r.adGroupAd.ad.type,
      approvalStatus: r.adGroupAd && r.adGroupAd.policySummary && r.adGroupAd.policySummary.approvalStatus,
      reviewStatus: r.adGroupAd && r.adGroupAd.policySummary && r.adGroupAd.policySummary.reviewStatus
    }))
  };
}

async function setCampaignStatus({ customer_id, campaign_id, status, validate_only = false, login_customer_id } = {}) {
  const cid = await resolveTargetCustomerId(customer_id);
  const cleanCampId = String(campaign_id || "").replace(/[^\d]/g, "");
  if (!cleanCampId) throw new Error("campaign_id (numeric ID) is required.");
  const targetStatus = String(status || "").toUpperCase().trim();
  if (!["ENABLED", "PAUSED"].includes(targetStatus)) {
    throw new Error("status must be 'ENABLED' or 'PAUSED'.");
  }

  const resourceName = `customers/${cid}/campaigns/${cleanCampId}`;
  const { data, requestId } = await googleAdsRequest(`customers/${cid}/campaigns:mutate`, {
    method: "POST",
    body: {
      operations: [{ update: { resourceName, status: targetStatus }, updateMask: "status" }],
      validateOnly: Boolean(validate_only)
    },
    loginCustomerId: login_customer_id
  });

  return {
    ok: true,
    customer_id: formatCustomerId(cid),
    request_id: requestId,
    validate_only: Boolean(validate_only),
    resourceName,
    status: targetStatus,
    results: data.results || []
  };
}

async function setAdGroupStatus({ customer_id, adgroup_id, status, validate_only = false, login_customer_id } = {}) {
  const cid = await resolveTargetCustomerId(customer_id);
  const cleanAgId = String(adgroup_id || "").replace(/[^\d]/g, "");
  if (!cleanAgId) throw new Error("adgroup_id (numeric ID) is required.");
  const targetStatus = String(status || "").toUpperCase().trim();
  if (!["ENABLED", "PAUSED"].includes(targetStatus)) {
    throw new Error("status must be 'ENABLED' or 'PAUSED'.");
  }

  const resourceName = `customers/${cid}/adGroups/${cleanAgId}`;
  const { data, requestId } = await googleAdsRequest(`customers/${cid}/adGroups:mutate`, {
    method: "POST",
    body: {
      operations: [{ update: { resourceName, status: targetStatus }, updateMask: "status" }],
      validateOnly: Boolean(validate_only)
    },
    loginCustomerId: login_customer_id
  });

  return {
    ok: true,
    customer_id: formatCustomerId(cid),
    request_id: requestId,
    validate_only: Boolean(validate_only),
    resourceName,
    status: targetStatus,
    results: data.results || []
  };
}

async function updateCampaignBudget({ customer_id, campaign_id, budget_resource_name, daily_budget, validate_only = false, login_customer_id } = {}) {
  const maxDailyBudget = getConfiguredMaxDailyBudget();
  const amount = enforceBudgetCap(daily_budget, maxDailyBudget);
  const cid = await resolveTargetCustomerId(customer_id);

  let budgetRn = budget_resource_name ? String(budget_resource_name).trim() : "";
  if (!budgetRn) {
    const cleanCampId = String(campaign_id || "").replace(/[^\d]/g, "");
    if (!cleanCampId) throw new Error("Either budget_resource_name or campaign_id is required.");
    const { data: qData } = await googleAdsRequest(`customers/${cid}/googleAds:search`, {
      method: "POST",
      body: { query: `SELECT campaign.id, campaign_budget.resource_name FROM campaign WHERE campaign.id = ${cleanCampId} LIMIT 1` },
      loginCustomerId: login_customer_id
    });
    budgetRn = qData.results && qData.results[0] && qData.results[0].campaignBudget && qData.results[0].campaignBudget.resourceName;
    if (!budgetRn) throw new Error(`Could not find campaignBudget for campaign ${cleanCampId}.`);
  }

  const amountMicros = toMicros(amount);
  const { data, requestId } = await googleAdsRequest(`customers/${cid}/campaignBudgets:mutate`, {
    method: "POST",
    body: {
      operations: [{ update: { resourceName: budgetRn, amountMicros }, updateMask: "amount_micros" }],
      validateOnly: Boolean(validate_only)
    },
    loginCustomerId: login_customer_id
  });

  return {
    ok: true,
    customer_id: formatCustomerId(cid),
    request_id: requestId,
    validate_only: Boolean(validate_only),
    budgetResourceName: budgetRn,
    dailyBudget: amount,
    amountMicros,
    hardCap: maxDailyBudget,
    results: data.results || []
  };
}

async function createYoutubeDemandGenCampaign({
  customer_id,
  name,
  daily_budget,
  target_cpa,
  adgroup_name,
  youtube_in_stream = true,
  youtube_in_feed = true,
  youtube_shorts = true,
  validate_only = false,
  login_customer_id
} = {}) {
  if (!name || !String(name).trim()) throw new Error("name is required.");
  const maxDailyBudget = getConfiguredMaxDailyBudget();
  const amount = enforceBudgetCap(daily_budget, maxDailyBudget);
  const cid = await resolveTargetCustomerId(customer_id);

  const budgetTmpRn = `customers/${cid}/campaignBudgets/-1`;
  const campaignTmpRn = `customers/${cid}/campaigns/-2`;
  const adGroupTmpRn = `customers/${cid}/adGroups/-3`;

  const campaignObj = {
    resourceName: campaignTmpRn,
    name: String(name).trim(),
    status: "PAUSED", // Hard safety guarantee: never auto-spend on creation
    advertisingChannelType: "DEMAND_GEN",
    campaignBudget: budgetTmpRn,
    geoTargetTypeSetting: {
      positiveGeoTargetType: "PRESENCE",
      negativeGeoTargetType: "PRESENCE"
    },
    maximizeConversions: target_cpa ? { targetCpaMicros: toMicros(target_cpa) } : {}
  };

  const operations = [
    {
      campaignBudgetOperation: {
        create: {
          resourceName: budgetTmpRn,
          name: `${String(name).trim()} Budget (${Date.now()})`,
          amountMicros: toMicros(amount),
          explicitlyShared: false
        }
      }
    },
    {
      campaignOperation: { create: campaignObj }
    }
  ];

  if (adgroup_name) {
    operations.push({
      adGroupOperation: {
        create: {
          resourceName: adGroupTmpRn,
          name: String(adgroup_name).trim(),
          campaign: campaignTmpRn,
          status: "PAUSED",
          demandGenAdGroupSettings: {
            channelControls: {
              channelConfig: "SELECTED_CHANNELS",
              selectedChannels: {
                youtubeInStream: Boolean(youtube_in_stream),
                youtubeInFeed: Boolean(youtube_in_feed),
                youtubeShorts: Boolean(youtube_shorts),
                discover: false,
                gmail: false,
                display: false
              }
            }
          }
        }
      }
    });
  }

  const { data, requestId } = await googleAdsRequest(`customers/${cid}/googleAds:mutate`, {
    method: "POST",
    body: {
      mutateOperations: operations,
      validateOnly: Boolean(validate_only)
    },
    loginCustomerId: login_customer_id
  });

  return {
    ok: true,
    customer_id: formatCustomerId(cid),
    request_id: requestId,
    validate_only: Boolean(validate_only),
    initial_status: "PAUSED",
    daily_budget: amount,
    hard_cap: maxDailyBudget,
    mutateOperationResponses: data.mutateOperationResponses || []
  };
}

function setSafetyLimits({ max_daily_budget, default_customer_id, login_customer_id, api_version } = {}) {
  const paths = getConfigPaths();
  const existing = readJsonIfExists(paths.configFile);
  if (!existing || !existing.clientId) {
    return { ok: false, error: "Run auth-setup first before updating safety limits." };
  }
  return saveOAuthClientConfig({
    customer_id: default_customer_id,
    login_customer_id,
    max_daily_budget,
    api_version
  });
}

const TOOLS_DEFINITION = [
  {
    name: "get_google_ads_status",
    description: "Check Google Ads MCP OAuth status, default customer ID, API version, daily budget hard cap, and optional live API connectivity.",
    inputSchema: {
      type: "object",
      properties: {
        live_check: { type: "boolean", description: "Calls GET /customers:listAccessibleCustomers to verify live token and GCP access tier." }
      }
    }
  },
  {
    name: "list_google_ads_accounts",
    description: "List accessible Google Ads accounts (customer ID, name, currency, time zone, manager/test flag).",
    inputSchema: {
      type: "object",
      properties: {
        include_details: { type: "boolean", description: "Fetch descriptive name and currency for each account (default true)." }
      }
    }
  },
  {
    name: "query_google_ads_gaql",
    description: "Run an arbitrary read-only GAQL (Google Ads Query Language) search query against a Google Ads customer account.",
    inputSchema: {
      type: "object",
      properties: {
        customer_id: { type: "string", description: "10-digit customer ID (e.g. 4228013006). Omit to use default." },
        query: { type: "string", description: "GAQL SELECT query." },
        page_size: { type: "integer" },
        page_token: { type: "string" },
        login_customer_id: { type: "string", description: "Optional MCC manager customer ID." }
      },
      required: ["query"]
    }
  },
  {
    name: "list_google_ads_campaigns",
    description: "List campaigns with status, channel type, daily budget, and recent performance metrics.",
    inputSchema: {
      type: "object",
      properties: {
        customer_id: { type: "string" },
        include_removed: { type: "boolean" },
        date_range: { type: "string", description: "GAQL DURING literal (e.g. LAST_30_DAYS, LAST_7_DAYS, THIS_MONTH)." },
        login_customer_id: { type: "string" }
      }
    }
  },
  {
    name: "get_youtube_ads_report",
    description: "Retrieve YouTube video/Demand Gen advertising metrics (impressions, video views, view rate, average CPV, clicks, CTR, cost, conversions).",
    inputSchema: {
      type: "object",
      properties: {
        customer_id: { type: "string" },
        date_range: { type: "string", description: "LAST_7_DAYS, LAST_30_DAYS, THIS_MONTH, LAST_MONTH (ignored if start_date/end_date given)." },
        start_date: { type: "string", description: "YYYY-MM-DD" },
        end_date: { type: "string", description: "YYYY-MM-DD" },
        breakdown: { type: "string", enum: ["campaign", "adgroup", "date", "device"], description: "Report breakdown level (default 'campaign')." },
        limit: { type: "integer" },
        login_customer_id: { type: "string" }
      }
    }
  },
  {
    name: "list_google_ads_adgroups",
    description: "List ad groups (optionally filtered by campaign_id).",
    inputSchema: {
      type: "object",
      properties: {
        customer_id: { type: "string" },
        campaign_id: { type: "string" },
        include_removed: { type: "boolean" },
        login_customer_id: { type: "string" }
      }
    }
  },
  {
    name: "list_google_ads_ads",
    description: "List ads with approval and policy review statuses.",
    inputSchema: {
      type: "object",
      properties: {
        customer_id: { type: "string" },
        campaign_id: { type: "string" },
        login_customer_id: { type: "string" }
      }
    }
  },
  {
    name: "set_campaign_status",
    description: "Enable or pause a Google Ads campaign (supports validate_only dry-run).",
    inputSchema: {
      type: "object",
      properties: {
        customer_id: { type: "string" },
        campaign_id: { type: "string", description: "Numeric campaign ID." },
        status: { type: "string", enum: ["ENABLED", "PAUSED"] },
        validate_only: { type: "boolean", description: "When true, validates on Google Ads API without applying changes." },
        login_customer_id: { type: "string" }
      },
      required: ["campaign_id", "status"]
    }
  },
  {
    name: "set_adgroup_status",
    description: "Enable or pause a Google Ads ad group (supports validate_only dry-run).",
    inputSchema: {
      type: "object",
      properties: {
        customer_id: { type: "string" },
        adgroup_id: { type: "string", description: "Numeric ad group ID." },
        status: { type: "string", enum: ["ENABLED", "PAUSED"] },
        validate_only: { type: "boolean" },
        login_customer_id: { type: "string" }
      },
      required: ["adgroup_id", "status"]
    }
  },
  {
    name: "update_campaign_budget",
    description: "Update a campaign daily budget (enforces local max_daily_budget safety cap; supports validate_only dry-run).",
    inputSchema: {
      type: "object",
      properties: {
        customer_id: { type: "string" },
        campaign_id: { type: "string", description: "Numeric campaign ID (used if budget_resource_name omitted)." },
        budget_resource_name: { type: "string", description: "Direct campaignBudget resource name." },
        daily_budget: { type: "number", description: "New daily budget in account currency units (e.g. 3000 for JPY 3,000)." },
        validate_only: { type: "boolean" },
        login_customer_id: { type: "string" }
      },
      required: ["daily_budget"]
    }
  },
  {
    name: "create_youtube_demand_gen_campaign",
    description: "Atomically create a PAUSED YouTube Demand Gen campaign + budget (+ optional YouTube-only ad group). Enforces max_daily_budget hard cap and supports validate_only dry-run.",
    inputSchema: {
      type: "object",
      properties: {
        customer_id: { type: "string" },
        name: { type: "string", description: "Campaign display name." },
        daily_budget: { type: "number", description: "Daily budget in account currency units (must be <= max_daily_budget)." },
        target_cpa: { type: "number", description: "Optional target CPA in account currency units." },
        adgroup_name: { type: "string", description: "Optional initial YouTube-only ad group name to create atomically (PAUSED)." },
        youtube_in_stream: { type: "boolean", description: "Enable YouTube In-Stream placement (default true)." },
        youtube_in_feed: { type: "boolean", description: "Enable YouTube In-Feed placement (default true)." },
        youtube_shorts: { type: "boolean", description: "Enable YouTube Shorts placement (default true)." },
        validate_only: { type: "boolean", description: "When true, validates on Google Ads API without creating resources." },
        login_customer_id: { type: "string" }
      },
      required: ["name", "daily_budget"]
    }
  },
  {
    name: "set_safety_limits",
    description: "Update local Google Ads MCP safety limits (max_daily_budget hard cap, default_customer_id, login_customer_id, api_version).",
    inputSchema: {
      type: "object",
      properties: {
        max_daily_budget: { type: "number" },
        default_customer_id: { type: "string" },
        login_customer_id: { type: "string" },
        api_version: { type: "string" }
      }
    }
  }
];

async function handleToolCall(name, args) {
  switch (name) {
    case "get_google_ads_status": return getGoogleAdsStatus(args || {});
    case "list_google_ads_accounts": return listGoogleAdsAccounts(args || {});
    case "query_google_ads_gaql": return queryGoogleAdsGaql(args || {});
    case "list_google_ads_campaigns": return listGoogleAdsCampaigns(args || {});
    case "get_youtube_ads_report": return getYoutubeAdsReport(args || {});
    case "list_google_ads_adgroups": return listGoogleAdsAdGroups(args || {});
    case "list_google_ads_ads": return listGoogleAdsAds(args || {});
    case "set_campaign_status": return setCampaignStatus(args || {});
    case "set_adgroup_status": return setAdGroupStatus(args || {});
    case "update_campaign_budget": return updateCampaignBudget(args || {});
    case "create_youtube_demand_gen_campaign": return createYoutubeDemandGenCampaign(args || {});
    case "set_safety_limits": return setSafetyLimits(args || {});
    default:
      return { ok: false, error: `Unknown tool: ${name}` };
  }
}

function startMcpServer() {
  let buffer = Buffer.alloc(0);
  let framingMode = "content-length";

  function sendResponse(obj) {
    const jsonStr = JSON.stringify(obj);
    if (framingMode === "newline") {
      process.stdout.write(jsonStr + "\n");
    } else {
      const len = Buffer.byteLength(jsonStr, "utf8");
      process.stdout.write(`Content-Length: ${len}\r\n\r\n${jsonStr}`);
    }
  }

  async function handleRpcMessage(msg) {
    if (!msg || typeof msg !== "object") return;
    const { id, method, params } = msg;

    if (method === "initialize") {
      sendResponse({
        jsonrpc: "2.0",
        id,
        result: {
          protocolVersion: (params && params.protocolVersion) || "2024-11-05",
          capabilities: { tools: {} },
          serverInfo: { name: "google-ads-mcp", version: "1.0.0" }
        }
      });
      return;
    }

    if (method === "notifications/initialized" || method === "initialized") return;

    if (method === "ping") {
      sendResponse({ jsonrpc: "2.0", id, result: {} });
      return;
    }

    if (method === "tools/list") {
      sendResponse({ jsonrpc: "2.0", id, result: { tools: TOOLS_DEFINITION } });
      return;
    }

    if (method === "tools/call") {
      const toolName = params && params.name;
      const toolArgs = (params && params.arguments) || {};
      try {
        const res = await handleToolCall(toolName, toolArgs);
        sendResponse({
          jsonrpc: "2.0",
          id,
          result: {
            content: [{ type: "text", text: JSON.stringify(res, null, 2) }],
            isError: res && res.ok === false
          }
        });
      } catch (err) {
        sendResponse({
          jsonrpc: "2.0",
          id,
          result: {
            content: [{ type: "text", text: JSON.stringify({ ok: false, error: String(err.message || err) }, null, 2) }],
            isError: true
          }
        });
      }
      return;
    }

    if (typeof id !== "undefined") {
      sendResponse({
        jsonrpc: "2.0",
        id,
        error: { code: -32601, message: `Method not found: ${method}` }
      });
    }
  }

  function processBuffer() {
    while (buffer.length > 0) {
      const preview = buffer.slice(0, Math.min(buffer.length, 64)).toString("utf8");
      const trimmedPreview = preview.replace(/^[\r\n\s]+/, "");
      if (trimmedPreview.length === 0) {
        buffer = Buffer.alloc(0);
        return;
      }
      const leadingWsBytes = Buffer.byteLength(preview.slice(0, preview.length - trimmedPreview.length), "utf8");
      if (leadingWsBytes > 0) buffer = buffer.slice(leadingWsBytes);

      const headStr = buffer.slice(0, Math.min(buffer.length, 32)).toString("utf8");
      if (/^Content-Length:/i.test(headStr)) {
        framingMode = "content-length";
        const sepIdx = buffer.indexOf("\r\n\r\n");
        const sepIdxLf = buffer.indexOf("\n\n");
        let headerEnd = -1;
        let sepLen = 4;
        if (sepIdx !== -1 && (sepIdxLf === -1 || sepIdx < sepIdxLf)) {
          headerEnd = sepIdx; sepLen = 4;
        } else if (sepIdxLf !== -1) {
          headerEnd = sepIdxLf; sepLen = 2;
        }
        if (headerEnd === -1) return;

        const headerText = buffer.slice(0, headerEnd).toString("utf8");
        const match = headerText.match(/Content-Length:\s*(\d+)/i);
        if (!match) { buffer = buffer.slice(headerEnd + sepLen); continue; }
        const contentLen = parseInt(match[1], 10);
        const totalNeeded = headerEnd + sepLen + contentLen;
        if (buffer.length < totalNeeded) return;

        const bodyText = buffer.slice(headerEnd + sepLen, totalNeeded).toString("utf8");
        buffer = buffer.slice(totalNeeded);
        try { handleRpcMessage(JSON.parse(bodyText)).catch(() => {}); } catch (_) {}
      } else {
        framingMode = "newline";
        const nlIdx = buffer.indexOf("\n");
        if (nlIdx === -1) {
          const candidate = buffer.toString("utf8").trim();
          if (candidate.startsWith("{") && candidate.endsWith("}")) {
            try {
              const msg = JSON.parse(candidate);
              buffer = Buffer.alloc(0);
              handleRpcMessage(msg).catch(() => {});
              return;
            } catch (_) {}
          }
          return;
        }
        const line = buffer.slice(0, nlIdx).toString("utf8").trim();
        buffer = buffer.slice(nlIdx + 1);
        if (line.length > 0) {
          try { handleRpcMessage(JSON.parse(line)).catch(() => {}); } catch (_) {}
        }
      }
    }
  }

  process.stdin.on("data", (chunk) => {
    buffer = Buffer.concat([buffer, chunk]);
    processBuffer();
  });
}

if (require.main === module) {
  startMcpServer();
}

module.exports = {
  getConfigDir,
  getConfigPaths,
  saveOAuthClientConfig,
  runOAuthLoginFlow,
  resolveAuthContext,
  getGoogleAdsStatus,
  listGoogleAdsAccounts,
  queryGoogleAdsGaql,
  listGoogleAdsCampaigns,
  getYoutubeAdsReport,
  listGoogleAdsAdGroups,
  listGoogleAdsAds,
  setCampaignStatus,
  setAdGroupStatus,
  updateCampaignBudget,
  createYoutubeDemandGenCampaign,
  setSafetyLimits,
  normalizeCustomerId,
  formatCustomerId,
  TOOLS_DEFINITION
};
