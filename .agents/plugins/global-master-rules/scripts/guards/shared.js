"use strict";

const os = require("os");
const path = require("path");

function normalizePath(p) {
  const s = String(p || "").replace(/\\/g, "/");
  if (!s.trim()) return s;
  const keepUnc = s.startsWith("//") && !s.startsWith("///");
  const keepTrailing = s.length > 1 && s.endsWith("/");
  let norm = path.posix.normalize(s);
  if (keepUnc && !norm.startsWith("//")) {
    norm = "/" + norm;
  }
  if (keepTrailing && !norm.endsWith("/")) {
    norm += "/";
  }
  return norm;
}

function isCrossPlatformAbsPath(p) {
  const s = String(p || "").trim();
  return /^(?:[A-Za-z]:[\\/]|\\\\|\/)/.test(s);
}

function resolveRelativeToolPath(rawPath, baseCwd) {
  const trimmed = String(rawPath || "").trim();
  if (!trimmed || isCrossPlatformAbsPath(trimmed)) {
    return { resolved: rawPath, wasRelative: false, missingBase: false };
  }
  const base = String(baseCwd || "").trim();
  if (!base || !isCrossPlatformAbsPath(base)) {
    return { resolved: "", wasRelative: true, missingBase: true };
  }
  if (/^(?:[A-Za-z]:[\\/]|\\\\)/.test(base)) {
    return { resolved: path.win32.resolve(base, trimmed), wasRelative: true, missingBase: false };
  }
  return {
    resolved: path.posix.resolve(base.replace(/\\/g, "/"), trimmed.replace(/\\/g, "/")),
    wasRelative: true,
    missingBase: false,
  };
}

function hasNonAscii(str) {
  return /[^\x00-\x7F]/.test(String(str || ""));
}

/**
 * Replace quoted string literals ('...', "...", PowerShell here-strings) with spaces
 * so bare shell operators can be checked without false positives on SSH/python payloads.
 */
function stripQuotedStrings(cmd) {
  let s = String(cmd || "");
  s = s.replace(/@"[\s\S]*?"@/g, (m) => " ".repeat(m.length)).replace(/@'[\s\S]*?'@/g, (m) => " ".repeat(m.length));
  let out = "";
  let inSingle = false;
  let inDouble = false;
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    const next = i + 1 < s.length ? s[i + 1] : "";
    if (inSingle) {
      if (ch === "'" && next === "'") {
        i++;
        out += "  ";
      } else if (ch === "'") {
        inSingle = false;
        out += " ";
      } else {
        out += " ";
      }
    } else if (inDouble) {
      if (ch === "`" && next) {
        i++;
        out += "  ";
      } else if (
        ch === "\\" &&
        next === '"' &&
        i + 2 < s.length &&
        !/[\s;|),\r\n]/.test(s[i + 2]) &&
        s.slice(i + 2).includes('"')
      ) {
        i++;
        out += "  ";
      } else if (ch === '"') {
        inDouble = false;
        out += " ";
      } else {
        out += " ";
      }
    } else {
      if (ch === "'") {
        inSingle = true;
        out += " ";
      } else if (ch === '"') {
        inDouble = true;
        out += " ";
      } else {
        out += ch;
      }
    }
  }
  return out;
}

function getGuardStateDir() {
  return process.env.ORG_GUARD_STATE_DIR || path.join(os.tmpdir(), "agy-org-guard");
}

function sanitizeId(raw) {
  return String(raw || "default").replace(/[^A-Za-z0-9_.-]/g, "_").slice(0, 64) || "default";
}

function unquoteArgString(val) {
  let s = String(val == null ? "" : val).trim();
  if (s.length >= 2 && s.startsWith('"') && s.endsWith('"')) {
    try {
      const parsed = JSON.parse(s);
      if (typeof parsed === "string") return parsed;
    } catch (_) {
      s = s.slice(1, -1);
    }
  }
  return s;
}

module.exports = {
  normalizePath,
  isCrossPlatformAbsPath,
  resolveRelativeToolPath,
  hasNonAscii,
  stripQuotedStrings,
  getGuardStateDir,
  sanitizeId,
  unquoteArgString,
};
