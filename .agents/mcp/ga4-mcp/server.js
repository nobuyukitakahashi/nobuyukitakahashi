#!/usr/bin/env node
"use strict";

/**
 * Google Analytics 4 (GA4) Official API Local MCP Server (stdio JSON-RPC 2.0)
 *
 * Bridges Antigravity / MCP clients and CLI (local PC + Remote Agents Linux VM)
 * directly to Google Analytics Data API v1beta & Admin API v1beta using
 * Service Account JWT (RS256) authentication.
 *
 * Zero external npm dependencies (Node.js 18+ built-in crypto/fetch/fs/path only).
 * Read-only scope (https://www.googleapis.com/auth/analytics.readonly) for safety.
 * Supports both Content-Length header framing and newline-delimited JSON-RPC.
 */

const fs = require("fs");
const path = require("path");
const os = require("os");
const crypto = require("crypto");

const IS_WIN = process.platform === "win32";
const IS_MAC = process.platform === "darwin";

const OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token";
const DATA_API_BASE = "https://analyticsdata.googleapis.com/v1beta";
const ADMIN_API_BASE = "https://analyticsadmin.googleapis.com/v1beta";
const ANALYTICS_SCOPE = "https://www.googleapis.com/auth/analytics.readonly";
const TOKEN_REFRESH_MARGIN_MS = 5 * 60 * 1000;

let cachedAccessToken = null;
let cachedTokenExpiryMs = 0;
let cachedTokenKeyEmail = null;

/**
 * Resolve local OS config directory (strictly outside Git repository).
 */
function getConfigDir() {
  if (process.env.GA4_MCP_CONFIG_DIR) {
    return path.resolve(process.env.GA4_MCP_CONFIG_DIR);
  }
  if (IS_WIN) {
    const base = process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local");
    return path.join(base, "ga4-mcp");
  }
  if (IS_MAC) {
    return path.join(os.homedir(), "Library", "Application Support", "ga4-mcp");
  }
  const base = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
  return path.join(base, "ga4-mcp");
}

function getConfigPaths() {
  const dir = getConfigDir();
  return {
    dir,
    keyFile: path.join(dir, "service-account.json"),
    configFile: path.join(dir, "config.json")
  };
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

function readJsonIfExists(filePath) {
  if (!filePath || !fs.existsSync(filePath)) return null;
  try {
    const raw = fs.readFileSync(filePath, "utf8").replace(/^\uFEFF/, "").trim();
    if (!raw) return null;
    return JSON.parse(raw);
  } catch (_) {
    return null;
  }
}

function ensurePrivateDir(dirPath) {
  if (!fs.existsSync(dirPath)) {
    fs.mkdirSync(dirPath, { recursive: true, mode: 0o700 });
  }
}

function writePrivateJson(filePath, data) {
  ensurePrivateDir(path.dirname(filePath));
  const payload = JSON.stringify(data, null, 2) + "\n";
  fs.writeFileSync(filePath, payload, { encoding: "utf8", mode: 0o600 });
  if (!IS_WIN) {
    try {
      fs.chmodSync(filePath, 0o600);
    } catch (_) {}
  }
}

function isValidServiceAccount(obj) {
  return Boolean(
    obj &&
    typeof obj === "object" &&
    typeof obj.client_email === "string" &&
    obj.client_email.includes("@") &&
    typeof obj.private_key === "string" &&
    obj.private_key.includes("PRIVATE KEY")
  );
}

/**
 * Seed service-account.json / config.json from Remote Agents Upload Files if needed.
 */
function seedFromUploadDirIfNeeded(paths) {
  let keyData = readJsonIfExists(paths.keyFile);
  let cfgData = readJsonIfExists(paths.configFile);
  let seededKey = null;
  let seededConfig = null;

  const uploadDirs = getUploadDirs();
  for (const dir of uploadDirs) {
    if (!isValidServiceAccount(keyData)) {
      for (const name of ["ga4-service-account.json", "service-account.json"]) {
        const cand = path.join(dir, name);
        const parsed = readJsonIfExists(cand);
        if (isValidServiceAccount(parsed)) {
          keyData = parsed;
          seededKey = cand;
          try {
            writePrivateJson(paths.keyFile, parsed);
          } catch (_) {}
          break;
        }
      }
    }
    if (!cfgData) {
      for (const name of ["ga4-config.json"]) {
        const cand = path.join(dir, name);
        const parsed = readJsonIfExists(cand);
        if (parsed && typeof parsed === "object") {
          cfgData = parsed;
          seededConfig = cand;
          try {
            writePrivateJson(paths.configFile, parsed);
          } catch (_) {}
          break;
        }
      }
    }
  }

  return { keyData, cfgData: cfgData || {}, seededKey, seededConfig };
}

/**
 * Load service account credentials from:
 * 1. Env var GA4_SERVICE_ACCOUNT_JSON (inline JSON string)
 * 2. Env var GA4_SERVICE_ACCOUNT_FILE or GOOGLE_APPLICATION_CREDENTIALS (file path)
 * 3. Local OS config dir (with automatic seeding from Remote Agents Upload Dir)
 */
function loadCredentials() {
  const paths = getConfigPaths();
  const seeded = seedFromUploadDirIfNeeded(paths);
  let keyData = null;
  let source = null;

  if (process.env.GA4_SERVICE_ACCOUNT_JSON) {
    try {
      const parsed = JSON.parse(process.env.GA4_SERVICE_ACCOUNT_JSON);
      if (isValidServiceAccount(parsed)) {
        keyData = parsed;
        source = "env:GA4_SERVICE_ACCOUNT_JSON";
      }
    } catch (_) {}
  }

  if (!keyData) {
    const envFile = process.env.GA4_SERVICE_ACCOUNT_FILE || process.env.GOOGLE_APPLICATION_CREDENTIALS;
    if (envFile && fs.existsSync(envFile)) {
      const parsed = readJsonIfExists(envFile);
      if (isValidServiceAccount(parsed)) {
        keyData = parsed;
        source = `env_file:${path.resolve(envFile)}`;
      }
    }
  }

  if (!keyData && isValidServiceAccount(seeded.keyData)) {
    keyData = seeded.keyData;
    source = seeded.seededKey ? `seeded:${seeded.seededKey}` : paths.keyFile;
  }

  const defaultPropertyId =
    normalizePropertyId(process.env.GA4_DEFAULT_PROPERTY_ID || seeded.cfgData.defaultPropertyId || "");

  return {
    paths,
    keyData,
    config: seeded.cfgData,
    defaultPropertyId,
    source
  };
}

function normalizePropertyId(raw) {
  if (!raw) return "";
  const s = String(raw).trim();
  const m = s.match(/^(?:properties\/)?(\d+)$/);
  return m ? m[1] : s.replace(/^properties\//, "");
}

function base64UrlEncode(input) {
  const buf = Buffer.isBuffer(input) ? input : Buffer.from(String(input), "utf8");
  return buf.toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

/**
 * Mint an OAuth2 access token using Service Account RS256 JWT assertion.
 */
async function getAccessToken(creds) {
  const key = creds.keyData;
  if (!isValidServiceAccount(key)) {
    throw new Error(
      "GA4 service account key is not configured. Run `node .agents/mcp/ga4-mcp/cli.js auth-setup --key <service-account.json>` (or upload `ga4-service-account.json` to Remote Agents Upload Files)."
    );
  }

  const nowMs = Date.now();
  if (
    cachedAccessToken &&
    cachedTokenKeyEmail === key.client_email &&
    nowMs < cachedTokenExpiryMs - TOKEN_REFRESH_MARGIN_MS
  ) {
    return cachedAccessToken;
  }

  const iat = Math.floor(nowMs / 1000);
  const exp = iat + 3600;
  const tokenUri = key.token_uri || OAUTH_TOKEN_URL;

  const header = base64UrlEncode(JSON.stringify({ alg: "RS256", typ: "JWT" }));
  const claimSet = base64UrlEncode(
    JSON.stringify({
      iss: key.client_email,
      scope: ANALYTICS_SCOPE,
      aud: tokenUri,
      iat,
      exp
    })
  );
  const unsignedJwt = `${header}.${claimSet}`;
  const signer = crypto.createSign("RSA-SHA256");
  signer.update(unsignedJwt);
  signer.end();
  const signature = base64UrlEncode(signer.sign(key.private_key));
  const assertion = `${unsignedJwt}.${signature}`;

  const body = new URLSearchParams({
    grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer",
    assertion
  }).toString();

  const res = await fetch(tokenUri, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body
  });
  const text = await res.text();
  let json;
  try {
    json = JSON.parse(text);
  } catch (_) {
    throw new Error(`OAuth token exchange failed (HTTP ${res.status}): ${text.slice(0, 300)}`);
  }
  if (!res.ok || !json.access_token) {
    throw new Error(
      `OAuth token exchange failed (HTTP ${res.status}): ${json.error_description || json.error || text.slice(0, 300)}`
    );
  }

  cachedAccessToken = json.access_token;
  cachedTokenExpiryMs = nowMs + (Number(json.expires_in) || 3600) * 1000;
  cachedTokenKeyEmail = key.client_email;
  return cachedAccessToken;
}

async function googleApiRequest(url, options = {}, creds = null) {
  const resolvedCreds = creds || loadCredentials();
  const token = await getAccessToken(resolvedCreds);
  const headers = Object.assign(
    {
      Authorization: `Bearer ${token}`,
      Accept: "application/json"
    },
    options.headers || {}
  );
  if (options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(url, {
    method: options.method || "GET",
    headers,
    body: options.body ? (typeof options.body === "string" ? options.body : JSON.stringify(options.body)) : undefined
  });

  const text = await res.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch (_) {
      data = { raw: text };
    }
  }
  if (!res.ok) {
    const apiMsg = data && data.error && data.error.message ? data.error.message : text.slice(0, 400);
    throw new Error(`Google API error (HTTP ${res.status}): ${apiMsg}`);
  }
  return data || {};
}

/**
 * Save service account JSON key & optional default property ID into local OS config dir.
 */
function setupAuth({ keyPath, defaultPropertyId } = {}) {
  const paths = getConfigPaths();
  let keyData = null;

  if (keyPath) {
    const resolved = path.resolve(keyPath);
    if (!fs.existsSync(resolved)) {
      throw new Error(`Service account JSON file not found: ${resolved}`);
    }
    keyData = readJsonIfExists(resolved);
    if (!isValidServiceAccount(keyData)) {
      throw new Error(
        `Invalid service account JSON file (missing client_email or private_key): ${resolved}`
      );
    }
    writePrivateJson(paths.keyFile, keyData);
    cachedAccessToken = null;
    cachedTokenExpiryMs = 0;
  } else {
    keyData = readJsonIfExists(paths.keyFile);
  }

  const cfg = readJsonIfExists(paths.configFile) || {};
  if (defaultPropertyId !== undefined && defaultPropertyId !== null && String(defaultPropertyId).trim() !== "") {
    cfg.defaultPropertyId = normalizePropertyId(defaultPropertyId);
  }
  cfg.updatedAt = new Date().toISOString();
  writePrivateJson(paths.configFile, cfg);

  return {
    ok: true,
    configDir: paths.dir,
    keyFile: paths.keyFile,
    keyConfigured: isValidServiceAccount(keyData),
    serviceAccountEmail: keyData ? keyData.client_email : null,
    gcpProjectId: keyData ? keyData.project_id || null : null,
    defaultPropertyId: cfg.defaultPropertyId || null
  };
}

function formatReportRows(apiResp) {
  const dimHeaders = (apiResp.dimensionHeaders || []).map((h) => h.name);
  const metHeaders = (apiResp.metricHeaders || []).map((h) => h.name);
  const rows = (apiResp.rows || []).map((r) => {
    const rowObj = {};
    (r.dimensionValues || []).forEach((v, i) => {
      rowObj[dimHeaders[i] || `dim_${i}`] = v.value;
    });
    (r.metricValues || []).forEach((v, i) => {
      const name = metHeaders[i] || `metric_${i}`;
      const num = Number(v.value);
      rowObj[name] = Number.isFinite(num) && v.value !== "" ? num : v.value;
    });
    return rowObj;
  });
  return {
    dimensions: dimHeaders,
    metrics: metHeaders,
    rowCount: apiResp.rowCount !== undefined ? apiResp.rowCount : rows.length,
    returnedRows: rows.length,
    rows,
    totals: apiResp.totals || undefined,
    metadata: apiResp.metadata || undefined,
    propertyQuota: apiResp.propertyQuota || undefined
  };
}

async function handleGetStatus(args = {}) {
  const creds = loadCredentials();
  const configured = isValidServiceAccount(creds.keyData);
  const base = {
    ok: true,
    configured,
    platform: process.platform,
    configDir: creds.paths.dir,
    keyFile: creds.paths.keyFile,
    source: creds.source,
    serviceAccountEmail: configured ? creds.keyData.client_email : null,
    gcpProjectId: configured ? creds.keyData.project_id || null : null,
    defaultPropertyId: creds.defaultPropertyId || null,
    scope: ANALYTICS_SCOPE
  };

  if (args.live && configured) {
    try {
      const props = await handleListProperties({ page_size: 10 }, creds);
      base.liveCheck = {
        ok: true,
        accessibleProperties: props.propertyCount,
        sampleProperties: props.properties.slice(0, 5)
      };
    } catch (err) {
      base.liveCheck = {
        ok: false,
        error: String(err && err.message ? err.message : err)
      };
    }
  }
  return base;
}

async function handleListProperties(args = {}, existingCreds = null) {
  const creds = existingCreds || loadCredentials();
  const pageSize = Math.min(Math.max(Number(args.page_size) || 200, 1), 200);
  const properties = [];
  let pageToken = "";
  let pages = 0;

  do {
    const url = new URL(`${ADMIN_API_BASE}/accountSummaries`);
    url.searchParams.set("pageSize", String(pageSize));
    if (pageToken) url.searchParams.set("pageToken", pageToken);

    const data = await googleApiRequest(url.toString(), { method: "GET" }, creds);
    for (const acc of data.accountSummaries || []) {
      for (const prop of acc.propertySummaries || []) {
        properties.push({
          propertyId: normalizePropertyId(prop.property),
          propertyResource: prop.property,
          displayName: prop.displayName,
          propertyType: prop.propertyType || null,
          accountName: acc.displayName,
          accountResource: acc.account
        });
      }
    }
    pageToken = data.nextPageToken || "";
    pages++;
  } while (pageToken && pages < 10);

  return {
    ok: true,
    propertyCount: properties.length,
    defaultPropertyId: creds.defaultPropertyId || null,
    properties
  };
}

async function handleRunReport(args = {}) {
  const creds = loadCredentials();
  const propertyId = normalizePropertyId(args.property_id || creds.defaultPropertyId);
  if (!propertyId) {
    throw new Error("property_id is required (or set defaultPropertyId via auth-setup).");
  }

  const dateRanges = Array.isArray(args.date_ranges) && args.date_ranges.length > 0
    ? args.date_ranges
    : [
        {
          startDate: args.start_date || "28daysAgo",
          endDate: args.end_date || "yesterday"
        }
      ];

  const dimensions = (Array.isArray(args.dimensions) ? args.dimensions : [])
    .filter(Boolean)
    .map((d) => (typeof d === "string" ? { name: d } : d));

  const metricsInput = Array.isArray(args.metrics) && args.metrics.length > 0
    ? args.metrics
    : ["activeUsers", "sessions", "screenPageViews"];
  const metrics = metricsInput.map((m) => (typeof m === "string" ? { name: m } : m));

  const body = {
    dateRanges,
    metrics,
    limit: String(Math.min(Math.max(Number(args.limit) || 50, 1), 10000))
  };
  if (dimensions.length > 0) body.dimensions = dimensions;
  if (args.offset !== undefined) body.offset = String(Math.max(Number(args.offset) || 0, 0));
  if (args.dimension_filter && typeof args.dimension_filter === "object") {
    body.dimensionFilter = args.dimension_filter;
  }
  if (args.metric_filter && typeof args.metric_filter === "object") {
    body.metricFilter = args.metric_filter;
  }
  if (Array.isArray(args.order_bys) && args.order_bys.length > 0) {
    body.orderBys = args.order_bys;
  }
  if (args.keep_empty_rows !== undefined) body.keepEmptyRows = Boolean(args.keep_empty_rows);
  if (args.return_property_quota !== undefined) body.returnPropertyQuota = Boolean(args.return_property_quota);

  const url = `${DATA_API_BASE}/properties/${encodeURIComponent(propertyId)}:runReport`;
  const resp = await googleApiRequest(url, { method: "POST", body }, creds);
  return Object.assign(
    {
      ok: true,
      propertyId,
      dateRanges
    },
    formatReportRows(resp)
  );
}

async function handleRunRealtimeReport(args = {}) {
  const creds = loadCredentials();
  const propertyId = normalizePropertyId(args.property_id || creds.defaultPropertyId);
  if (!propertyId) {
    throw new Error("property_id is required (or set defaultPropertyId via auth-setup).");
  }

  const dimensions = (Array.isArray(args.dimensions) ? args.dimensions : ["unifiedScreenName"])
    .filter(Boolean)
    .map((d) => (typeof d === "string" ? { name: d } : d));
  const metricsInput = Array.isArray(args.metrics) && args.metrics.length > 0
    ? args.metrics
    : ["activeUsers"];
  const metrics = metricsInput.map((m) => (typeof m === "string" ? { name: m } : m));

  const body = {
    dimensions,
    metrics,
    limit: String(Math.min(Math.max(Number(args.limit) || 25, 1), 1000))
  };
  if (args.minute_ranges && Array.isArray(args.minute_ranges)) {
    body.minuteRanges = args.minute_ranges;
  }

  const url = `${DATA_API_BASE}/properties/${encodeURIComponent(propertyId)}:runRealtimeReport`;
  const resp = await googleApiRequest(url, { method: "POST", body }, creds);
  return Object.assign(
    {
      ok: true,
      propertyId,
      realtime: true
    },
    formatReportRows(resp)
  );
}

async function handleGetMetadata(args = {}) {
  const creds = loadCredentials();
  const propertyId = normalizePropertyId(args.property_id || creds.defaultPropertyId);
  if (!propertyId) {
    throw new Error("property_id is required (or set defaultPropertyId via auth-setup).");
  }

  const url = `${DATA_API_BASE}/properties/${encodeURIComponent(propertyId)}/metadata`;
  const resp = await googleApiRequest(url, { method: "GET" }, creds);
  const kw = args.filter ? String(args.filter).toLowerCase().trim() : "";
  const limit = Math.min(Math.max(Number(args.limit) || 50, 1), 300);

  const matchFn = (item) => {
    if (!kw) return true;
    return (
      String(item.apiName || "").toLowerCase().includes(kw) ||
      String(item.uiName || "").toLowerCase().includes(kw) ||
      String(item.category || "").toLowerCase().includes(kw) ||
      String(item.description || "").toLowerCase().includes(kw)
    );
  };

  const dims = (resp.dimensions || [])
    .filter(matchFn)
    .slice(0, limit)
    .map((d) => ({
      apiName: d.apiName,
      uiName: d.uiName,
      category: d.category,
      customDefinition: Boolean(d.customDefinition)
    }));

  const mets = (resp.metrics || [])
    .filter(matchFn)
    .slice(0, limit)
    .map((m) => ({
      apiName: m.apiName,
      uiName: m.uiName,
      category: m.category,
      type: m.type,
      customDefinition: Boolean(m.customDefinition)
    }));

  return {
    ok: true,
    propertyId,
    filter: kw || null,
    totalDimensions: (resp.dimensions || []).length,
    totalMetrics: (resp.metrics || []).length,
    matchedDimensions: dims,
    matchedMetrics: mets
  };
}

const TOOLS_DEFINITION = [
  {
    name: "get_ga4_status",
    description: "Check GA4 service account configuration, default property ID, and optionally test live API connectivity.",
    inputSchema: {
      type: "object",
      properties: {
        live: { type: "boolean", description: "If true, verify live Google Analytics Admin API access." }
      }
    }
  },
  {
    name: "list_ga4_properties",
    description: "List all GA4 accounts and properties accessible to the configured service account via Google Analytics Admin API.",
    inputSchema: {
      type: "object",
      properties: {
        page_size: { type: "number", description: "Max account summaries per page (1-200, default 200)." }
      }
    }
  },
  {
    name: "run_ga4_report",
    description: "Run a read-only GA4 Data API report (date ranges, dimensions, metrics, filters, ordering) and return structured rows.",
    inputSchema: {
      type: "object",
      properties: {
        property_id: { type: "string", description: "Numeric GA4 Property ID (optional if defaultPropertyId is set)." },
        start_date: { type: "string", description: "Start date (e.g. '28daysAgo', '7daysAgo', '2026-11-01'). Default '28daysAgo'." },
        end_date: { type: "string", description: "End date (e.g. 'yesterday', 'today', '2026-11-28'). Default 'yesterday'." },
        date_ranges: {
          type: "array",
          description: "Optional multiple date ranges ([{startDate, endDate}]). Overrides start_date/end_date.",
          items: { type: "object" }
        },
        dimensions: {
          type: "array",
          description: "Dimension API names (e.g. ['date'], ['pagePath', 'sessionSourceMedium']).",
          items: { type: "string" }
        },
        metrics: {
          type: "array",
          description: "Metric API names (default ['activeUsers', 'sessions', 'screenPageViews']).",
          items: { type: "string" }
        },
        dimension_filter: { type: "object", description: "Optional GA4 FilterExpression for dimensions." },
        metric_filter: { type: "object", description: "Optional GA4 FilterExpression for metrics." },
        order_bys: { type: "array", description: "Optional GA4 OrderBy array.", items: { type: "object" } },
        limit: { type: "number", description: "Max rows to return (default 50, max 10000)." },
        offset: { type: "number", description: "Row offset for pagination." },
        keep_empty_rows: { type: "boolean" },
        return_property_quota: { type: "boolean" }
      }
    }
  },
  {
    name: "run_ga4_realtime_report",
    description: "Run a GA4 realtime report (last 30 minutes) for active users, pages, countries, or events.",
    inputSchema: {
      type: "object",
      properties: {
        property_id: { type: "string", description: "Numeric GA4 Property ID (optional if defaultPropertyId is set)." },
        dimensions: { type: "array", items: { type: "string" }, description: "Default ['unifiedScreenName']." },
        metrics: { type: "array", items: { type: "string" }, description: "Default ['activeUsers']." },
        limit: { type: "number", description: "Max rows (default 25)." },
        minute_ranges: { type: "array", items: { type: "object" } }
      }
    }
  },
  {
    name: "get_ga4_metadata",
    description: "Inspect available GA4 dimensions and metrics (including custom definitions) for a property, filtered by keyword.",
    inputSchema: {
      type: "object",
      properties: {
        property_id: { type: "string", description: "Numeric GA4 Property ID (optional if defaultPropertyId is set)." },
        filter: { type: "string", description: "Keyword filter matching apiName, uiName, category, or description." },
        limit: { type: "number", description: "Max matched dimensions/metrics to return (default 50)." }
      }
    }
  }
];

async function handleToolCall(name, args = {}) {
  switch (name) {
    case "get_ga4_status":
      return await handleGetStatus(args);
    case "list_ga4_properties":
      return await handleListProperties(args);
    case "run_ga4_report":
      return await handleRunReport(args);
    case "run_ga4_realtime_report":
      return await handleRunRealtimeReport(args);
    case "get_ga4_metadata":
      return await handleGetMetadata(args);
    default:
      throw new Error(`Unknown GA4 MCP tool: ${name}`);
  }
}

function startMcpServer() {
  let framingMode = "newline";
  let buffer = Buffer.alloc(0);

  function sendResponse(obj) {
    const payload = JSON.stringify(obj);
    if (framingMode === "content-length") {
      const byteLen = Buffer.byteLength(payload, "utf8");
      process.stdout.write(`Content-Length: ${byteLen}\r\n\r\n${payload}`);
    } else {
      process.stdout.write(payload + "\n");
    }
  }

  async function handleRpcMessage(msg) {
    if (!msg || typeof msg !== "object") return;
    const { id, method, params } = msg;

    if (method === "notifications/initialized" || method === "initialized") {
      return;
    }

    if (method === "initialize") {
      const clientProto = (params && params.protocolVersion) || "2024-11-05";
      sendResponse({
        jsonrpc: "2.0",
        id,
        result: {
          protocolVersion: clientProto,
          capabilities: { tools: {} },
          serverInfo: { name: "ga4", version: "1.0.0" }
        }
      });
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
            content: [
              {
                type: "text",
                text: JSON.stringify(
                  { ok: false, error: String(err && err.message ? err.message : err) },
                  null,
                  2
                )
              }
            ],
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
        buffer = buffer.slice(Buffer.byteLength(preview, "utf8"));
        continue;
      }
      const leadingWsBytes = Buffer.byteLength(
        preview.slice(0, preview.length - trimmedPreview.length),
        "utf8"
      );
      if (leadingWsBytes > 0) buffer = buffer.slice(leadingWsBytes);

      const headStr = buffer.slice(0, Math.min(buffer.length, 32)).toString("utf8");
      if (/^Content-Length:/i.test(headStr)) {
        framingMode = "content-length";
        const sepIdx = buffer.indexOf("\r\n\r\n");
        const sepIdxLf = buffer.indexOf("\n\n");
        let headerEnd = -1;
        let sepLen = 4;
        if (sepIdx !== -1 && (sepIdxLf === -1 || sepIdx < sepIdxLf)) {
          headerEnd = sepIdx;
          sepLen = 4;
        } else if (sepIdxLf !== -1) {
          headerEnd = sepIdxLf;
          sepLen = 2;
        }
        if (headerEnd === -1) return;

        const headerText = buffer.slice(0, headerEnd).toString("utf8");
        const match = headerText.match(/Content-Length:\s*(\d+)/i);
        if (!match) {
          buffer = buffer.slice(headerEnd + sepLen);
          continue;
        }
        const contentLen = parseInt(match[1], 10);
        const totalNeeded = headerEnd + sepLen + contentLen;
        if (buffer.length < totalNeeded) return;

        const bodyText = buffer.slice(headerEnd + sepLen, totalNeeded).toString("utf8");
        buffer = buffer.slice(totalNeeded);
        try {
          handleRpcMessage(JSON.parse(bodyText));
        } catch (_) {}
      } else {
        framingMode = "newline";
        const nlIdx = buffer.indexOf("\n");
        if (nlIdx === -1) {
          const candidate = buffer.toString("utf8").trim();
          if (candidate.startsWith("{") && candidate.endsWith("}")) {
            try {
              const msg = JSON.parse(candidate);
              buffer = Buffer.alloc(0);
              handleRpcMessage(msg);
              return;
            } catch (_) {}
          }
          return;
        }
        const line = buffer.slice(0, nlIdx).toString("utf8").trim();
        buffer = buffer.slice(nlIdx + 1);
        if (line.length > 0) {
          try {
            handleRpcMessage(JSON.parse(line));
          } catch (_) {}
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
  TOOLS_DEFINITION,
  handleToolCall,
  setupAuth,
  loadCredentials,
  getConfigPaths,
  normalizePropertyId,
  startMcpServer
};
