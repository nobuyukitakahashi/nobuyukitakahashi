#!/usr/bin/env node
/**
 * Google AdSense Management API v2 Local MCP Server (stdio JSON-RPC 2.0)
 *
 * Zero external npm dependencies (Node.js 18+ built-in fetch/http/crypto/fs only).
 * Supports both Content-Length framing and newline-delimited JSON-RPC.
 * Supports Windows, macOS, and Linux (including Antigravity Remote Agents VM).
 *
 * Authentication:
 * - AdSense Management API v2 does NOT support standard GCP service accounts for
 *   regular publisher accounts; OAuth 2.0 Desktop Client with PKCE (S256) and
 *   automatic refresh_token rotation is used (same pattern as gemini-notebook-mcp).
 * - Default scope is read-only (`adsense.readonly`). Write scope (`adsense`) can
 *   be opted in via `auth-setup --write` if needed for custom channels.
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

const API_BASE = "https://adsense.googleapis.com/v2";
const OAUTH_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth";
const OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token";
const SCOPE_READONLY = "https://www.googleapis.com/auth/adsense.readonly";
const SCOPE_READWRITE = "https://www.googleapis.com/auth/adsense";
const TOKEN_REFRESH_MARGIN_MS = 5 * 60 * 1000;

let cachedEnvToken = null;

function getConfigDir() {
  if (process.env.ADSENSE_CONFIG_DIR) {
    return path.resolve(process.env.ADSENSE_CONFIG_DIR);
  }
  if (IS_WIN) {
    const base = process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local");
    return path.join(base, "adsense-mcp");
  }
  if (IS_MAC) {
    return path.join(os.homedir(), "Library", "Application Support", "adsense-mcp");
  }
  const base = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
  return path.join(base, "adsense-mcp");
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
      for (const name of ["adsense-config.json"]) {
        const parsed = readJsonIfExists(path.join(dir, name));
        if (parsed && typeof parsed.clientId === "string" && parsed.clientId) {
          cfg = parsed;
          try { writePrivateJson(paths.configFile, cfg); } catch (_) {}
          break;
        }
      }
    }
    if (!tokens || (!tokens.refresh_token && !tokens.access_token)) {
      for (const name of ["adsense-tokens.json"]) {
        const parsed = readJsonIfExists(path.join(dir, name));
        if (parsed && (typeof parsed.refresh_token === "string" || typeof parsed.access_token === "string")) {
          tokens = parsed;
          try { writePrivateJson(paths.tokensFile, tokens); } catch (_) {}
          break;
        }
      }
    }
  }
  return { cfg, tokens };
}

function normalizeAccountName(account) {
  const s = String(account || "").trim();
  if (!s) return "";
  if (s.startsWith("accounts/")) return s;
  if (s.startsWith("pub-")) return `accounts/${s}`;
  if (/^\d+$/.test(s)) return `accounts/pub-${s}`;
  return `accounts/${s}`;
}

function extractPublisherId(accountName) {
  const norm = normalizeAccountName(accountName);
  const m = norm.match(/^accounts\/(pub-\d+)$/);
  return m ? m[1] : norm.replace(/^accounts\//, "");
}

function saveOAuthClientConfig({
  client_secret_path,
  client_id,
  client_secret,
  project_id,
  default_account,
  write_access,
  reuse_gemini_notebook = false
} = {}) {
  const paths = getConfigPaths();
  const existing = readJsonIfExists(paths.configFile) || {};

  let resolvedClientId = client_id || existing.clientId || null;
  let resolvedClientSecret = client_secret !== undefined ? client_secret : (existing.clientSecret || "");
  let resolvedProjectId = project_id || existing.projectId || null;
  let resolvedDefaultAccount = default_account ? normalizeAccountName(default_account) : (existing.defaultAccount || null);
  let resolvedScope = write_access === true
    ? SCOPE_READWRITE
    : (write_access === false ? SCOPE_READONLY : (existing.scope || SCOPE_READONLY));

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
    if (!parsed) {
      return { ok: false, error: `Failed to parse JSON from: ${absPath}` };
    }
    const block = parsed.installed || parsed.web || parsed;
    if (!block.client_id) {
      return { ok: false, error: "JSON does not contain 'installed.client_id' or 'client_id'." };
    }
    resolvedClientId = block.client_id;
    resolvedClientSecret = block.client_secret || "";
    if (!resolvedProjectId && block.project_id) {
      resolvedProjectId = block.project_id;
    }
  }

  if (!resolvedClientId) {
    return {
      ok: false,
      error: "client_id is required (pass --client-secret <json>, --reuse-gemini-notebook, or --client-id <id>)."
    };
  }

  const nextConfig = {
    projectId: resolvedProjectId ? String(resolvedProjectId).trim() : null,
    clientId: String(resolvedClientId).trim(),
    clientSecret: String(resolvedClientSecret || "").trim(),
    scope: resolvedScope,
    defaultAccount: resolvedDefaultAccount,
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
    default_account: nextConfig.defaultAccount
  };
}

async function refreshAccessToken({ clientId, clientSecret, refreshToken, fallbackScope }) {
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
    throw new Error(`AdSense OAuth token refresh failed: ${errDesc}`);
  }

  const expiresInSec = Number(data.expires_in || 3600);
  return {
    access_token: data.access_token,
    refresh_token: data.refresh_token || refreshToken,
    token_type: data.token_type || "Bearer",
    scope: data.scope || fallbackScope || SCOPE_READONLY,
    expiry_date: Date.now() + expiresInSec * 1000
  };
}

async function resolveAuthContext({ forceRefresh = false } = {}) {
  const paths = getConfigPaths();
  const seeded = seedFromUploadDirIfNeeded(paths);
  const cfg = seeded.cfg;
  const tokens = seeded.tokens;
  const defaultAccount =
    process.env.ADSENSE_DEFAULT_ACCOUNT
      ? normalizeAccountName(process.env.ADSENSE_DEFAULT_ACCOUNT)
      : (cfg && cfg.defaultAccount ? normalizeAccountName(cfg.defaultAccount) : null);

  if (process.env.ADSENSE_ACCESS_TOKEN) {
    return {
      source: "env_access_token",
      accessToken: process.env.ADSENSE_ACCESS_TOKEN.trim(),
      scope: (cfg && cfg.scope) || SCOPE_READONLY,
      defaultAccount,
      expiryDate: null
    };
  }

  if (cfg && cfg.clientId && tokens && (tokens.access_token || tokens.refresh_token)) {
    const now = Date.now();
    const expiry = Number(tokens.expiry_date || 0);
    if (!forceRefresh && tokens.access_token && expiry - now > TOKEN_REFRESH_MARGIN_MS) {
      return {
        source: "local_oauth_cached",
        accessToken: tokens.access_token,
        scope: tokens.scope || cfg.scope || SCOPE_READONLY,
        defaultAccount,
        expiryDate: expiry
      };
    }
    if (tokens.refresh_token) {
      const refreshed = await refreshAccessToken({
        clientId: cfg.clientId,
        clientSecret: cfg.clientSecret || "",
        refreshToken: tokens.refresh_token,
        fallbackScope: tokens.scope || cfg.scope || SCOPE_READONLY
      });
      const updated = { ...refreshed, updatedAt: new Date().toISOString() };
      try { writePrivateJson(paths.tokensFile, updated); } catch (_) {}
      return {
        source: "local_oauth_refreshed",
        accessToken: refreshed.access_token,
        scope: refreshed.scope,
        defaultAccount,
        expiryDate: refreshed.expiry_date
      };
    }
    if (!forceRefresh && tokens.access_token) {
      return {
        source: "local_oauth_unverified",
        accessToken: tokens.access_token,
        scope: tokens.scope || cfg.scope || SCOPE_READONLY,
        defaultAccount,
        expiryDate: expiry || null
      };
    }
  }

  if (process.env.ADSENSE_CLIENT_ID && process.env.ADSENSE_REFRESH_TOKEN) {
    const now = Date.now();
    if (!forceRefresh && cachedEnvToken && cachedEnvToken.expiryDate - now > TOKEN_REFRESH_MARGIN_MS) {
      return {
        source: "env_oauth_cached",
        accessToken: cachedEnvToken.accessToken,
        scope: cachedEnvToken.scope,
        defaultAccount,
        expiryDate: cachedEnvToken.expiryDate
      };
    }
    const refreshed = await refreshAccessToken({
      clientId: process.env.ADSENSE_CLIENT_ID.trim(),
      clientSecret: (process.env.ADSENSE_CLIENT_SECRET || "").trim(),
      refreshToken: process.env.ADSENSE_REFRESH_TOKEN.trim(),
      fallbackScope: SCOPE_READONLY
    });
    cachedEnvToken = {
      accessToken: refreshed.access_token,
      scope: refreshed.scope,
      expiryDate: refreshed.expiry_date
    };
    return {
      source: "env_oauth_refreshed",
      accessToken: refreshed.access_token,
      scope: refreshed.scope,
      defaultAccount,
      expiryDate: refreshed.expiry_date
    };
  }

  throw new Error(
    "AdSense OAuth credentials not configured. Run:\n" +
      "  1) node .agents/mcp/adsense-mcp/cli.js auth-setup --reuse-gemini-notebook (or --client-secret <path/to/client_secret.json>)\n" +
      "  2) node .agents/mcp/adsense-mcp/cli.js login"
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

async function runOAuthLoginFlow({ write_access, port = 0, open_browser = true, timeout_ms = 180000 } = {}) {
  const paths = getConfigPaths();
  const cfg = readJsonIfExists(paths.configFile);
  if (!cfg || !cfg.clientId) {
    return {
      ok: false,
      error: `OAuth client config not found at ${paths.configFile}. Run 'auth-setup' first.`
    };
  }

  const scope = write_access === true
    ? SCOPE_READWRITE
    : (write_access === false ? SCOPE_READONLY : (cfg.scope || SCOPE_READONLY));
  if (scope !== cfg.scope) {
    writePrivateJson(paths.configFile, { ...cfg, scope, updatedAt: new Date().toISOString() });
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
          res.end("<h1>AdSense Authentication Cancelled / Failed</h1><p>You may close this tab.</p>");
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
          scope: tokenData.scope || scope,
          expiry_date: Date.now() + expiresIn * 1000,
          updatedAt: new Date().toISOString()
        };
        writePrivateJson(paths.tokensFile, saved);

        res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
        res.end("<h1>AdSense MCP Authentication Successful</h1><p>You may close this tab and return to Antigravity.</p>");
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
        scope,
        access_type: "offline",
        prompt: "consent",
        state,
        code_challenge: codeChallenge,
        code_challenge_method: "S256"
      });
      const authUrl = `${OAUTH_AUTH_URL}?${authParams.toString()}`;
      console.error(`[adsense-mcp] Open this URL to authorize AdSense:\n${authUrl}`);
      if (open_browser) openUrlInBrowser(authUrl);
      timer = setTimeout(() => {
        finish({ ok: false, error: `OAuth login timed out after ${Math.round(timeout_ms / 1000)}s.` });
      }, timeout_ms);
    });
  });
}

async function adsenseApiRequest(relPath, { method = "GET", query = null, body = null } = {}) {
  const buildUrl = () => {
    const url = new URL(`${API_BASE}/${relPath.replace(/^\/+/, "")}`);
    if (query) {
      for (const [k, v] of Object.entries(query)) {
        if (v === undefined || v === null || v === "") continue;
        if (Array.isArray(v)) {
          for (const item of v) {
            if (item !== undefined && item !== null && item !== "") {
              url.searchParams.append(k, String(item));
            }
          }
        } else {
          url.searchParams.set(k, String(v));
        }
      }
    }
    return url.toString();
  };

  const fullUrl = buildUrl();
  for (let attempt = 0; attempt < 2; attempt++) {
    const auth = await resolveAuthContext({ forceRefresh: attempt === 1 });
    const headers = {
      Authorization: `Bearer ${auth.accessToken}`,
      Accept: "application/json"
    };
    const fetchOpts = { method, headers };
    if (body !== null && body !== undefined) {
      headers["Content-Type"] = "application/json";
      fetchOpts.body = JSON.stringify(body);
    }

    const resp = await fetch(fullUrl, fetchOpts);
    const text = await resp.text();
    let data = null;
    try { data = text ? JSON.parse(text) : {}; } catch (_) { data = { raw: text }; }

    if (resp.status === 401 && attempt === 0) {
      continue;
    }
    if (!resp.ok) {
      const apiErr = (data && data.error && (data.error.message || JSON.stringify(data.error))) || `HTTP ${resp.status}`;
      throw new Error(`AdSense API error (${resp.status}): ${apiErr}`);
    }
    return { data, auth };
  }
  throw new Error("AdSense API request failed after token refresh retry.");
}

async function resolveTargetAccount(explicitAccount) {
  if (explicitAccount) return normalizeAccountName(explicitAccount);
  const paths = getConfigPaths();
  const cfg = readJsonIfExists(paths.configFile);
  if (process.env.ADSENSE_DEFAULT_ACCOUNT) return normalizeAccountName(process.env.ADSENSE_DEFAULT_ACCOUNT);
  if (cfg && cfg.defaultAccount) return normalizeAccountName(cfg.defaultAccount);

  const { data } = await adsenseApiRequest("accounts", { query: { pageSize: 20 } });
  const accounts = data.accounts || [];
  if (accounts.length === 0) {
    throw new Error("No AdSense accounts found for the authorized Google account.");
  }
  const chosen = accounts[0].name;
  if (cfg && !cfg.defaultAccount) {
    try {
      writePrivateJson(paths.configFile, { ...cfg, defaultAccount: chosen, updatedAt: new Date().toISOString() });
    } catch (_) {}
  }
  return chosen;
}

async function getAdsenseStatus({ live_check = false } = {}) {
  const paths = getConfigPaths();
  const seeded = seedFromUploadDirIfNeeded(paths);
  const cfg = seeded.cfg;
  const tokens = seeded.tokens;

  const result = {
    ok: true,
    config_dir: paths.dir,
    config_exists: Boolean(cfg && cfg.clientId),
    tokens_exists: Boolean(tokens && (tokens.refresh_token || tokens.access_token)),
    has_refresh_token: Boolean(tokens && tokens.refresh_token),
    project_id: (cfg && cfg.projectId) || null,
    client_id_masked: cfg ? maskSecret(cfg.clientId) : null,
    configured_scope: (tokens && tokens.scope) || (cfg && cfg.scope) || SCOPE_READONLY,
    default_account: (cfg && cfg.defaultAccount) || (process.env.ADSENSE_DEFAULT_ACCOUNT ? normalizeAccountName(process.env.ADSENSE_DEFAULT_ACCOUNT) : null),
    token_expiry_iso: tokens && tokens.expiry_date ? new Date(tokens.expiry_date).toISOString() : null,
    authenticated: Boolean((cfg && cfg.clientId && tokens && (tokens.refresh_token || tokens.access_token)) || process.env.ADSENSE_ACCESS_TOKEN || (process.env.ADSENSE_CLIENT_ID && process.env.ADSENSE_REFRESH_TOKEN))
  };

  if (live_check) {
    try {
      const { data, auth } = await adsenseApiRequest("accounts", { query: { pageSize: 20 } });
      result.live_check = {
        ok: true,
        auth_source: auth.source,
        accounts_count: (data.accounts || []).length,
        accounts: (data.accounts || []).map((a) => ({
          name: a.name,
          displayName: a.displayName,
          state: a.state,
          timeZone: a.timeZone && a.timeZone.id
        }))
      };
    } catch (err) {
      result.ok = false;
      result.live_check = { ok: false, error: String(err.message || err) };
    }
  }
  return result;
}

async function listAdsenseAccounts({ page_size = 50, page_token } = {}) {
  const { data } = await adsenseApiRequest("accounts", {
    query: { pageSize: page_size, pageToken: page_token }
  });
  return {
    ok: true,
    accounts: data.accounts || [],
    nextPageToken: data.nextPageToken || null
  };
}

async function listAdsenseSites({ account, page_size = 100, page_token } = {}) {
  const acc = await resolveTargetAccount(account);
  const { data } = await adsenseApiRequest(`${acc}/sites`, {
    query: { pageSize: page_size, pageToken: page_token }
  });
  return {
    ok: true,
    account: acc,
    sites: data.sites || [],
    nextPageToken: data.nextPageToken || null
  };
}

async function listAdsenseAdClients({ account, page_size = 50, page_token } = {}) {
  const acc = await resolveTargetAccount(account);
  const { data } = await adsenseApiRequest(`${acc}/adclients`, {
    query: { pageSize: page_size, pageToken: page_token }
  });
  return {
    ok: true,
    account: acc,
    adClients: data.adClients || [],
    nextPageToken: data.nextPageToken || null
  };
}

async function resolveDefaultAdClient(account, explicitAdClient) {
  const acc = await resolveTargetAccount(account);
  if (explicitAdClient) {
    return explicitAdClient.startsWith("accounts/") ? explicitAdClient : `${acc}/adclients/${explicitAdClient}`;
  }
  const { data } = await adsenseApiRequest(`${acc}/adclients`, { query: { pageSize: 50 } });
  const clients = data.adClients || [];
  if (clients.length === 0) throw new Error(`No adClients found under ${acc}.`);
  const afc = clients.find((c) => c.productCode === "AFC") || clients[0];
  return afc.name;
}

async function listAdsenseAdUnits({ account, adclient, page_size = 100, page_token } = {}) {
  const clientName = await resolveDefaultAdClient(account, adclient);
  const { data } = await adsenseApiRequest(`${clientName}/adunits`, {
    query: { pageSize: page_size, pageToken: page_token }
  });
  return {
    ok: true,
    adClient: clientName,
    adUnits: data.adUnits || [],
    nextPageToken: data.nextPageToken || null
  };
}

async function getAdsenseAdCode({ account, adclient, adunit, include_adblocking_tag = false } = {}) {
  const acc = await resolveTargetAccount(account);
  let targetResource = "";
  let codeResp = null;

  if (adunit) {
    if (adunit.startsWith("accounts/")) {
      targetResource = adunit;
    } else {
      const clientName = await resolveDefaultAdClient(acc, adclient);
      targetResource = `${clientName}/adunits/${adunit}`;
    }
    const { data } = await adsenseApiRequest(`${targetResource}/adcode`);
    codeResp = data;
  } else {
    targetResource = await resolveDefaultAdClient(acc, adclient);
    const { data } = await adsenseApiRequest(`${targetResource}/adcode`);
    codeResp = data;
  }

  const out = {
    ok: true,
    account: acc,
    resource: targetResource,
    adCode: codeResp.adCode || null,
    ampHead: codeResp.ampHead || null,
    ampBody: codeResp.ampBody || null
  };

  if (include_adblocking_tag) {
    try {
      const { data: abr } = await adsenseApiRequest(`${acc}/adBlockingRecoveryTag`);
      out.adBlockingRecoveryTag = abr;
    } catch (err) {
      out.adBlockingRecoveryTagError = String(err.message || err);
    }
  }
  return out;
}

function parseYmd(dateStr) {
  const m = String(dateStr || "").trim().match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!m) return null;
  return { year: Number(m[1]), month: Number(m[2]), day: Number(m[3]) };
}

async function runAdsenseReport({
  account,
  date_range = "LAST_30_DAYS",
  start_date,
  end_date,
  dimensions = ["DATE"],
  metrics = ["ESTIMATED_EARNINGS", "PAGE_VIEWS", "IMPRESSIONS", "CLICKS", "PAGE_VIEWS_RPM", "PAGE_VIEWS_CTR"],
  filters = [],
  order_by = [],
  limit = 100,
  currency_code,
  reporting_time_zone = "ACCOUNT_TIME_ZONE"
} = {}) {
  const acc = await resolveTargetAccount(account);
  const query = {
    dimensions: Array.isArray(dimensions) ? dimensions : String(dimensions).split(",").map((s) => s.trim()).filter(Boolean),
    metrics: Array.isArray(metrics) ? metrics : String(metrics).split(",").map((s) => s.trim()).filter(Boolean),
    filters: Array.isArray(filters) ? filters : (filters ? [String(filters)] : []),
    orderBy: Array.isArray(order_by) ? order_by : (order_by ? String(order_by).split(",").map((s) => s.trim()).filter(Boolean) : []),
    limit: limit || 100,
    reportingTimeZone: reporting_time_zone
  };
  if (currency_code) query.currencyCode = currency_code;

  if (start_date || end_date) {
    if (!start_date || !end_date) {
      throw new Error("Both start_date and end_date are required when using a custom date range (YYYY-MM-DD).");
    }
    const s = parseYmd(start_date);
    const e = parseYmd(end_date);
    if (!s || !e) throw new Error("start_date and end_date must be formatted as YYYY-MM-DD.");
    query.dateRange = "CUSTOM";
    query["startDate.year"] = s.year;
    query["startDate.month"] = s.month;
    query["startDate.day"] = s.day;
    query["endDate.year"] = e.year;
    query["endDate.month"] = e.month;
    query["endDate.day"] = e.day;
  } else {
    query.dateRange = date_range || "LAST_30_DAYS";
  }

  const { data } = await adsenseApiRequest(`${acc}/reports:generate`, { query });
  const headers = (data.headers || []).map((h) => h.name);
  const rows = (data.rows || []).map((r) => {
    const obj = {};
    (r.cells || []).forEach((c, idx) => {
      obj[headers[idx] || `col_${idx}`] = c.value;
    });
    return obj;
  });

  const totals = {};
  if (data.totals && data.totals.cells) {
    data.totals.cells.forEach((c, idx) => {
      totals[headers[idx] || `col_${idx}`] = c.value;
    });
  }

  return {
    ok: true,
    account: acc,
    startDate: data.startDate || null,
    endDate: data.endDate || null,
    totalMatchedRows: Number(data.totalMatchedRows || rows.length),
    headers: data.headers || [],
    totals,
    rows,
    warnings: data.warnings || []
  };
}

async function listAdsenseAlerts({ account, language_code = "ja" } = {}) {
  const acc = await resolveTargetAccount(account);
  const { data } = await adsenseApiRequest(`${acc}/alerts`, {
    query: { languageCode: language_code }
  });
  return {
    ok: true,
    account: acc,
    alerts: data.alerts || []
  };
}

async function listAdsensePolicyIssues({ account, page_size = 100, page_token } = {}) {
  const acc = await resolveTargetAccount(account);
  const { data } = await adsenseApiRequest(`${acc}/policyIssues`, {
    query: { pageSize: page_size, pageToken: page_token }
  });
  return {
    ok: true,
    account: acc,
    policyIssues: data.policyIssues || [],
    nextPageToken: data.nextPageToken || null
  };
}

async function listAdsensePayments({ account } = {}) {
  const acc = await resolveTargetAccount(account);
  const { data } = await adsenseApiRequest(`${acc}/payments`);
  return {
    ok: true,
    account: acc,
    payments: data.payments || []
  };
}

async function checkAdsenseAdsTxt({ site_url, account, publisher_id } = {}) {
  if (!site_url) throw new Error("site_url is required (e.g. https://example.com).");
  let baseUrl = String(site_url).trim();
  if (!/^https?:\/\//i.test(baseUrl)) baseUrl = `https://${baseUrl}`;
  const u = new URL(baseUrl);
  const adsTxtUrl = `${u.origin}/ads.txt`;

  let expectedPubId = publisher_id ? extractPublisherId(publisher_id) : "";
  if (!expectedPubId) {
    try {
      const acc = await resolveTargetAccount(account);
      expectedPubId = extractPublisherId(acc);
    } catch (_) {
      // Allow checking public ads.txt even before OAuth login if publisher_id not supplied
    }
  }

  const resp = await fetch(adsTxtUrl, {
    method: "GET",
    headers: { "User-Agent": "Antigravity-AdSense-Audit/1.0" },
    redirect: "follow"
  });
  const body = await resp.text();
  const lines = body
    .split(/\r?\n/)
    .map((l) => l.replace(/#.*$/, "").trim())
    .filter(Boolean);

  const googleEntries = lines.filter((l) => /^google\.com\s*,/i.test(l));
  const matchedPub = expectedPubId
    ? googleEntries.some((l) => {
        const fields = l.split(",").map((f) => f.trim());
        return fields.length >= 2 && fields[1].toLowerCase() === expectedPubId.toLowerCase();
      })
    : null;

  return {
    ok: resp.ok,
    url: adsTxtUrl,
    http_status: resp.status,
    content_type: resp.headers.get("content-type"),
    expected_publisher_id: expectedPubId || null,
    expected_entry: expectedPubId ? `google.com, ${expectedPubId}, DIRECT, f08c47fec0942fa0` : null,
    publisher_matched: matchedPub,
    google_entries: googleEntries,
    total_active_lines: lines.length
  };
}

const TOOLS_DEFINITION = [
  {
    name: "get_adsense_status",
    description: "Check Google AdSense MCP OAuth status, configured scope, default account, and optional live API connectivity.",
    inputSchema: {
      type: "object",
      properties: {
        live_check: { type: "boolean", description: "When true, calls GET /v2/accounts to verify live token connectivity." }
      }
    }
  },
  {
    name: "list_adsense_accounts",
    description: "List Google AdSense publisher accounts accessible to the authorized user.",
    inputSchema: {
      type: "object",
      properties: {
        page_size: { type: "integer", description: "Max accounts to return (default 50)." },
        page_token: { type: "string", description: "Pagination token." }
      }
    }
  },
  {
    name: "list_adsense_sites",
    description: "List registered sites and their approval/Auto Ads status under an AdSense account.",
    inputSchema: {
      type: "object",
      properties: {
        account: { type: "string", description: "AdSense account (e.g. accounts/pub-xxxx or pub-xxxx). Omit to use default." },
        page_size: { type: "integer" },
        page_token: { type: "string" }
      }
    }
  },
  {
    name: "list_adsense_adclients",
    description: "List AdClients (e.g. AFC content ads) under an AdSense account.",
    inputSchema: {
      type: "object",
      properties: {
        account: { type: "string" },
        page_size: { type: "integer" },
        page_token: { type: "string" }
      }
    }
  },
  {
    name: "list_adsense_adunits",
    description: "List ad units under an AdSense AdClient (auto-selects AFC client if adclient omitted).",
    inputSchema: {
      type: "object",
      properties: {
        account: { type: "string" },
        adclient: { type: "string", description: "Full resource name or adClient ID (e.g. ca-pub-xxxx)." },
        page_size: { type: "integer" },
        page_token: { type: "string" }
      }
    }
  },
  {
    name: "get_adsense_adcode",
    description: "Retrieve HTML/AMP ad code snippet for a specific ad unit or the global AdClient, plus optional Ad Blocking Recovery tag.",
    inputSchema: {
      type: "object",
      properties: {
        account: { type: "string" },
        adclient: { type: "string" },
        adunit: { type: "string", description: "AdUnit resource name or ID. Omit to get global AdClient head snippet." },
        include_adblocking_tag: { type: "boolean", description: "Also fetch account adBlockingRecoveryTag." }
      }
    }
  },
  {
    name: "run_adsense_report",
    description: "Generate a Google AdSense performance report (earnings, page views, impressions, clicks, RPM, CTR) by date, domain, ad unit, country, or platform.",
    inputSchema: {
      type: "object",
      properties: {
        account: { type: "string" },
        date_range: { type: "string", description: "TODAY, YESTERDAY, LAST_7_DAYS, LAST_30_DAYS, MONTH_TO_DATE, YEAR_TO_DATE (ignored when start_date/end_date provided)." },
        start_date: { type: "string", description: "Custom start date YYYY-MM-DD." },
        end_date: { type: "string", description: "Custom end date YYYY-MM-DD." },
        dimensions: { type: "array", items: { type: "string" }, description: "e.g. ['DATE'], ['DOMAIN_NAME'], ['AD_UNIT_NAME'], ['PLATFORM_TYPE_NAME']." },
        metrics: { type: "array", items: { type: "string" }, description: "e.g. ['ESTIMATED_EARNINGS','PAGE_VIEWS','IMPRESSIONS','CLICKS','PAGE_VIEWS_RPM','PAGE_VIEWS_CTR']." },
        filters: { type: "array", items: { type: "string" }, description: "AdSense filter expressions (e.g. ['DOMAIN_NAME==example.com'])." },
        order_by: { type: "array", items: { type: "string" }, description: "e.g. ['-ESTIMATED_EARNINGS'] or ['+DATE']." },
        limit: { type: "integer", description: "Max rows (default 100)." },
        currency_code: { type: "string", description: "Optional ISO-4217 currency code (e.g. JPY)." },
        reporting_time_zone: { type: "string", description: "ACCOUNT_TIME_ZONE (default) or GOOGLE_TIME_ZONE." }
      }
    }
  },
  {
    name: "list_adsense_alerts",
    description: "List active AdSense account alerts and warnings.",
    inputSchema: {
      type: "object",
      properties: {
        account: { type: "string" },
        language_code: { type: "string", description: "BCP-47 language code (default 'ja')." }
      }
    }
  },
  {
    name: "list_adsense_policy_issues",
    description: "List AdSense policy issues and ad-serving restrictions across sites and pages.",
    inputSchema: {
      type: "object",
      properties: {
        account: { type: "string" },
        page_size: { type: "integer" },
        page_token: { type: "string" }
      }
    }
  },
  {
    name: "list_adsense_payments",
    description: "List unpaid earnings and recent payment history for an AdSense account.",
    inputSchema: {
      type: "object",
      properties: {
        account: { type: "string" }
      }
    }
  },
  {
    name: "check_adsense_ads_txt",
    description: "Fetch https://<domain>/ads.txt and verify whether the authorized AdSense publisher ID (pub-XXXX) is properly declared.",
    inputSchema: {
      type: "object",
      properties: {
        site_url: { type: "string", description: "Target site URL or domain (e.g. https://example.com)." },
        account: { type: "string", description: "Optional AdSense account name to derive pub-XXXX." },
        publisher_id: { type: "string", description: "Optional explicit pub-XXXX to check without API call." }
      },
      required: ["site_url"]
    }
  }
];

async function handleToolCall(name, args) {
  switch (name) {
    case "get_adsense_status": return getAdsenseStatus(args || {});
    case "list_adsense_accounts": return listAdsenseAccounts(args || {});
    case "list_adsense_sites": return listAdsenseSites(args || {});
    case "list_adsense_adclients": return listAdsenseAdClients(args || {});
    case "list_adsense_adunits": return listAdsenseAdUnits(args || {});
    case "get_adsense_adcode": return getAdsenseAdCode(args || {});
    case "run_adsense_report": return runAdsenseReport(args || {});
    case "list_adsense_alerts": return listAdsenseAlerts(args || {});
    case "list_adsense_policy_issues": return listAdsensePolicyIssues(args || {});
    case "list_adsense_payments": return listAdsensePayments(args || {});
    case "check_adsense_ads_txt": return checkAdsenseAdsTxt(args || {});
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
          serverInfo: { name: "adsense-mcp", version: "1.0.0" }
        }
      });
      return;
    }

    if (method === "notifications/initialized" || method === "initialized") {
      return;
    }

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
  getAdsenseStatus,
  listAdsenseAccounts,
  listAdsenseSites,
  listAdsenseAdClients,
  listAdsenseAdUnits,
  getAdsenseAdCode,
  runAdsenseReport,
  listAdsenseAlerts,
  listAdsensePolicyIssues,
  listAdsensePayments,
  checkAdsenseAdsTxt,
  normalizeAccountName,
  extractPublisherId,
  TOOLS_DEFINITION
};
