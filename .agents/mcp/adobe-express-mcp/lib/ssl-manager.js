#!/usr/bin/env node
/**
 * Cross-platform SSL Certificate & Adobe CCWebAddOn Preferences Manager
 * Zero external npm dependencies.
 * - Reuses existing Adobe CCWebAddOn / devcert localhost certificates when valid.
 * - Generates 397-day SAN (DNS:localhost, IP:127.0.0.1) TLS leaf + local Root CA via OpenSSL.
 * - Syncs certificatePath / keyPath into Adobe's official add-on-preferences.json so
 *   `ccweb-add-on-scripts start` (:5241) and AGY Bridge Daemon (:5242) share the exact same cert.
 */

const fs = require("fs");
const path = require("path");
const os = require("os");
const crypto = require("crypto");
const { spawnSync } = require("child_process");

const CA_COMMON_NAME = "AGY Adobe Express Local CA";

function getRuntimeRoot() {
  return path.join(os.homedir(), ".gemini", "runtime", "adobe-express-addon");
}

function getAdobePreferencesPath() {
  if (process.platform === "win32") {
    const localAppData = process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local");
    return path.join(localAppData, "Adobe", "CCWebAddOn", "add-on-preferences.json");
  }
  if (process.platform === "darwin") {
    return path.join(
      os.homedir(),
      "Library",
      "Application Support",
      "Adobe",
      "CCWebAddOn",
      "add-on-preferences.json"
    );
  }
  const xdg = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
  return path.join(xdg, "Adobe", "CCWebAddOn", "add-on-preferences.json");
}

function getDevcertDomainDir(hostname = "localhost") {
  if (process.platform === "win32") {
    const localAppData = process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local");
    return path.join(localAppData, "devcert", "domains", hostname);
  }
  if (process.platform === "darwin") {
    return path.join(os.homedir(), "Library", "Application Support", "devcert", "domains", hostname);
  }
  const xdg = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), ".config");
  return path.join(xdg, "devcert", "domains", hostname);
}

function findOpenSslBinary() {
  const candidates = process.platform === "win32"
    ? [
        "openssl.exe",
        "C:\\Program Files\\Git\\usr\\bin\\openssl.exe",
        "C:\\Program Files\\Git\\mingw64\\bin\\openssl.exe",
        "C:\\Program Files\\OpenSSL-Win64\\bin\\openssl.exe"
      ]
    : ["openssl", "/opt/homebrew/bin/openssl", "/usr/local/bin/openssl", "/usr/bin/openssl"];

  for (const cand of candidates) {
    if (path.isAbsolute(cand)) {
      if (fs.existsSync(cand)) return cand;
      continue;
    }
    const checkCmd = process.platform === "win32" ? "where.exe" : "which";
    const res = spawnSync(checkCmd, [cand], { encoding: "utf8", timeout: 4000 });
    if (res.status === 0 && res.stdout.trim()) {
      return res.stdout.trim().split(/\r?\n/)[0].trim();
    }
  }
  return null;
}

function isCertValid(certPath, keyPath, minDaysRemaining = 3) {
  try {
    if (!certPath || !keyPath || !fs.existsSync(certPath) || !fs.existsSync(keyPath)) {
      return { valid: false, reason: "missing_files" };
    }
    const certPem = fs.readFileSync(certPath, "utf8");
    const keyPem = fs.readFileSync(keyPath, "utf8");
    if (!certPem.includes("BEGIN CERTIFICATE") || !keyPem.includes("PRIVATE KEY")) {
      return { valid: false, reason: "invalid_pem_format" };
    }
    if (typeof crypto.X509Certificate === "function") {
      const x509 = new crypto.X509Certificate(certPem);
      const validToMs = Date.parse(x509.validTo);
      const daysLeft = (validToMs - Date.now()) / (1000 * 60 * 60 * 24);
      if (Number.isFinite(daysLeft) && daysLeft < minDaysRemaining) {
        return { valid: false, reason: "expired_or_expiring", daysLeft: Math.floor(daysLeft) };
      }
      return {
        valid: true,
        subject: x509.subject,
        issuer: x509.issuer,
        validTo: x509.validTo,
        daysLeft: Math.floor(daysLeft)
      };
    }
    return { valid: true };
  } catch (err) {
    return { valid: false, reason: err.message };
  }
}

function readAdobePreferences() {
  const prefPath = getAdobePreferencesPath();
  if (!fs.existsSync(prefPath)) return {};
  try {
    return JSON.parse(fs.readFileSync(prefPath, "utf8"));
  } catch (_) {
    return {};
  }
}

function writeAdobePreferencesSsl(certificatePath, keyPath) {
  const prefPath = getAdobePreferencesPath();
  fs.mkdirSync(path.dirname(prefPath), { recursive: true });
  const existing = readAdobePreferences();
  const next = {
    ...existing,
    hasTelemetryConsent: existing.hasTelemetryConsent === true ? true : false,
    ssl: {
      ...(existing.ssl && typeof existing.ssl === "object" ? existing.ssl : {}),
      localhost: {
        certificatePath,
        keyPath
      }
    }
  };
  fs.writeFileSync(prefPath, JSON.stringify(next, null, 2) + "\n", "utf8");
  return prefPath;
}

function discoverExistingSsl() {
  // 1) Adobe add-on-preferences.json
  const prefs = readAdobePreferences();
  if (prefs && prefs.ssl && prefs.ssl.localhost) {
    const { certificatePath, keyPath } = prefs.ssl.localhost;
    const check = isCertValid(certificatePath, keyPath);
    if (check.valid) {
      return { source: "adobe-preferences", certificatePath, keyPath, ...check };
    }
  }
  if (prefs && prefs.sslCertPath && prefs.sslKeyPath) {
    const check = isCertValid(prefs.sslCertPath, prefs.sslKeyPath);
    if (check.valid) {
      return {
        source: "adobe-preferences-v1",
        certificatePath: prefs.sslCertPath,
        keyPath: prefs.sslKeyPath,
        ...check
      };
    }
  }

  // 2) devcert default directory
  const devcertDir = getDevcertDomainDir("localhost");
  const dcCert = path.join(devcertDir, "certificate.cert");
  const dcKey = path.join(devcertDir, "certificate.key");
  const dcCheck = isCertValid(dcCert, dcKey);
  if (dcCheck.valid) {
    return { source: "devcert", certificatePath: dcCert, keyPath: dcKey, ...dcCheck };
  }

  // 3) AGY runtime certs directory
  const certDir = path.join(getRuntimeRoot(), "certs");
  const rtCert = path.join(certDir, "localhost-cert.pem");
  const rtKey = path.join(certDir, "localhost-key.pem");
  const rtCheck = isCertValid(rtCert, rtKey);
  if (rtCheck.valid) {
    return { source: "agy-runtime", certificatePath: rtCert, keyPath: rtKey, ...rtCheck };
  }

  return null;
}

function checkCaTrustedInStore() {
  try {
    if (process.platform === "win32") {
      const certutilExe = process.env.SystemRoot
        ? path.join(process.env.SystemRoot, "System32", "certutil.exe")
        : "certutil.exe";
      const res = spawnSync(certutilExe, ["-user", "-verifystore", "Root", CA_COMMON_NAME], {
        encoding: "utf8",
        timeout: 6000
      });
      return res.status === 0;
    }
    if (process.platform === "darwin") {
      const res = spawnSync("security", ["find-certificate", "-c", CA_COMMON_NAME], {
        encoding: "utf8",
        timeout: 6000
      });
      return res.status === 0;
    }
  } catch (_) {}
  return false;
}

function installCaIntoUserTrustStore(caCertPath) {
  if (!fs.existsSync(caCertPath)) {
    return { ok: false, error: `CA certificate not found: ${caCertPath}` };
  }
  if (process.platform === "win32") {
    const certutilExe = process.env.SystemRoot
      ? path.join(process.env.SystemRoot, "System32", "certutil.exe")
      : "certutil.exe";
    const res = spawnSync(certutilExe, ["-user", "-addstore", "-f", "Root", caCertPath], {
      encoding: "utf8",
      timeout: 30000
    });
    return {
      ok: res.status === 0,
      exitCode: res.status,
      output: ((res.stdout || "") + "\n" + (res.stderr || "")).trim()
    };
  }
  if (process.platform === "darwin") {
    const keychain = path.join(os.homedir(), "Library", "Keychains", "login.keychain-db");
    const res = spawnSync(
      "security",
      ["add-trusted-cert", "-d", "-r", "trustRoot", "-k", keychain, caCertPath],
      { encoding: "utf8", timeout: 30000 }
    );
    return {
      ok: res.status === 0,
      exitCode: res.status,
      output: ((res.stdout || "") + "\n" + (res.stderr || "")).trim()
    };
  }
  return { ok: false, error: `Unsupported automatic trust store setup for ${process.platform}` };
}

function generateLocalhostCertificates(certDir) {
  const openssl = findOpenSslBinary();
  if (!openssl) {
    throw new Error(
      "OpenSSL binary not found. Install Git for Windows / OpenSSL or run `npx @adobe/ccweb-add-on-ssl setup --hostname localhost`."
    );
  }

  fs.mkdirSync(certDir, { recursive: true });
  const caKeyPath = path.join(certDir, "agy-express-ca-key.pem");
  const caCertPath = path.join(certDir, "agy-express-ca-cert.pem");
  const caSerialPath = path.join(certDir, "agy-express-ca.srl");
  const leafKeyPath = path.join(certDir, "localhost-key.pem");
  const leafCsrPath = path.join(certDir, "localhost.csr");
  const leafOnlyPath = path.join(certDir, "localhost-leaf.pem");
  const fullChainPath = path.join(certDir, "localhost-cert.pem");
  const opensslCnfPath = path.join(certDir, "openssl-localhost.cnf");

  const cnf = [
    "[req]",
    "default_bits = 2048",
    "prompt = no",
    "default_md = sha256",
    "distinguished_name = dn",
    "req_extensions = v3_leaf",
    "",
    "[dn]",
    "C = JP",
    "O = Antigravity Local Bridge",
    "CN = localhost",
    "",
    "[v3_ca]",
    "subjectKeyIdentifier = hash",
    "authorityKeyIdentifier = keyid:always,issuer",
    "basicConstraints = critical, CA:true",
    "keyUsage = critical, digitalSignature, cRLSign, keyCertSign",
    "",
    "[v3_leaf]",
    "basicConstraints = critical, CA:false",
    "keyUsage = critical, digitalSignature, keyEncipherment",
    "extendedKeyUsage = serverAuth, clientAuth",
    "subjectAltName = @alt_names",
    "",
    "[alt_names]",
    "DNS.1 = localhost",
    "IP.1 = 127.0.0.1",
    "IP.2 = ::1",
    ""
  ].join("\n");
  fs.writeFileSync(opensslCnfPath, cnf, "utf8");

  if (!fs.existsSync(caKeyPath) || !fs.existsSync(caCertPath)) {
    const caRes = spawnSync(
      openssl,
      [
        "req",
        "-x509",
        "-newkey",
        "rsa:2048",
        "-nodes",
        "-keyout",
        caKeyPath,
        "-out",
        caCertPath,
        "-sha256",
        "-days",
        "3650",
        "-subj",
        `/C=JP/O=Antigravity Local Bridge/CN=${CA_COMMON_NAME}`,
        "-config",
        opensslCnfPath,
        "-extensions",
        "v3_ca"
      ],
      { encoding: "utf8", timeout: 15000 }
    );
    if (caRes.status !== 0) {
      throw new Error(`OpenSSL Root CA generation failed: ${caRes.stderr || caRes.stdout}`);
    }
  }

  // Leaf validity <= 397 days to satisfy Chrome & Apple WebKit 398-day maximum TLS certificate lifetime
  const csrRes = spawnSync(
    openssl,
    [
      "req",
      "-new",
      "-newkey",
      "rsa:2048",
      "-nodes",
      "-keyout",
      leafKeyPath,
      "-out",
      leafCsrPath,
      "-config",
      opensslCnfPath
    ],
    { encoding: "utf8", timeout: 15000 }
  );
  if (csrRes.status !== 0) {
    throw new Error(`OpenSSL CSR generation failed: ${csrRes.stderr || csrRes.stdout}`);
  }

  const signRes = spawnSync(
    openssl,
    [
      "x509",
      "-req",
      "-in",
      leafCsrPath,
      "-CA",
      caCertPath,
      "-CAkey",
      caKeyPath,
      "-CAcreateserial",
      "-CAserial",
      caSerialPath,
      "-out",
      leafOnlyPath,
      "-days",
      "397",
      "-sha256",
      "-extfile",
      opensslCnfPath,
      "-extensions",
      "v3_leaf"
    ],
    { encoding: "utf8", timeout: 15000 }
  );
  if (signRes.status !== 0) {
    throw new Error(`OpenSSL Leaf signing failed: ${signRes.stderr || signRes.stdout}`);
  }

  const fullChain =
    fs.readFileSync(leafOnlyPath, "utf8").trim() +
    "\n" +
    fs.readFileSync(caCertPath, "utf8").trim() +
    "\n";
  fs.writeFileSync(fullChainPath, fullChain, "utf8");

  try {
    fs.unlinkSync(leafCsrPath);
  } catch (_) {}

  return {
    caCertPath,
    certificatePath: fullChainPath,
    keyPath: leafKeyPath
  };
}

function ensureLocalhostSsl(options = {}) {
  const certDir = options.certDir || path.join(getRuntimeRoot(), "certs");
  const registerPreferences = options.registerPreferences !== false;
  const installTrustStore = Boolean(options.installTrustStore);
  const forceRegenerate = Boolean(options.forceRegenerate);

  let sslInfo = !forceRegenerate ? discoverExistingSsl() : null;
  let generated = false;
  const caCertPath = path.join(certDir, "agy-express-ca-cert.pem");

  if (!sslInfo) {
    const gen = generateLocalhostCertificates(certDir);
    const check = isCertValid(gen.certificatePath, gen.keyPath);
    sslInfo = {
      source: "generated-openssl",
      certificatePath: gen.certificatePath,
      keyPath: gen.keyPath,
      caCertPath: gen.caCertPath,
      ...check
    };
    generated = true;
  }

  let preferencesPath = null;
  if (registerPreferences) {
    preferencesPath = writeAdobePreferencesSsl(sslInfo.certificatePath, sslInfo.keyPath);
  }

  let trustResult = null;
  if (installTrustStore && fs.existsSync(caCertPath)) {
    trustResult = installCaIntoUserTrustStore(caCertPath);
  }

  const caTrusted =
    sslInfo.source === "devcert"
      ? true
      : fs.existsSync(caCertPath)
      ? checkCaTrustedInStore()
      : null;

  return {
    ok: true,
    generated,
    source: sslInfo.source,
    certificatePath: sslInfo.certificatePath,
    keyPath: sslInfo.keyPath,
    caCertPath: fs.existsSync(caCertPath) ? caCertPath : null,
    caTrustedInUserStore: caTrusted,
    trustInstallResult: trustResult,
    adobePreferencesPath: preferencesPath || getAdobePreferencesPath(),
    validTo: sslInfo.validTo || null,
    daysLeft: sslInfo.daysLeft !== undefined ? sslInfo.daysLeft : null
  };
}

module.exports = {
  CA_COMMON_NAME,
  getRuntimeRoot,
  getAdobePreferencesPath,
  findOpenSslBinary,
  isCertValid,
  discoverExistingSsl,
  checkCaTrustedInStore,
  installCaIntoUserTrustStore,
  ensureLocalhostSsl
};
