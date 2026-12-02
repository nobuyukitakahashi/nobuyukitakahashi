#!/usr/bin/env node
/**
 * Antigravity Lifecycle Hook: Organization Governance Guard (Cross-Platform)
 * Enforces:
 * 1. Single-source editing: blocks direct writes to ~/.gemini/config/(skills|rules|plugins/global-master-rules)/
 * 2. Delivery subfolder discipline: blocks direct file placement under 04_Delivery_Dept/outputs/<genre>/<file>
 * 3. PowerShell 5.1 safety (files): blocks non-ASCII characters in .agents/ <subdirs> /*.ps1 (UTF-8 no-BOM compatibility)
 * 4. Rule/Skill size guardrail: prompts before writing or expanding >24,000 bytes on AGENTS.md or SKILL.md
 * 5. PowerShell 5.1 safety (run_command): blocks bare && / || chaining and shell redirection to code/doc files
 */
"use strict";

const fs = require("fs");
const path = require("path");

function normalizePath(p) {
  return String(p || "").replace(/\\/g, "/");
}

function respond(obj) {
  process.stdout.write(JSON.stringify(obj) + "\n");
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
  // Remove PowerShell here-strings first while strictly preserving character length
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
      if ((ch === "`" || ch === "\\") && next) {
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

function checkRunCommand(rawCmd) {
  const cmd = String(rawCmd || "");
  if (!cmd.trim()) {
    return { decision: "allow" };
  }
  // Only enforce Windows PowerShell 5.1 syntax guards on Windows (or when explicitly tested)
  const isWin = process.platform === "win32" || process.env.ORG_GUARD_FORCE_WIN === "1";
  if (!isWin) {
    return { decision: "allow" };
  }

  const bare = stripQuotedStrings(cmd);

  // 5a. Block bare && or || chaining (unsupported in Windows PowerShell 5.1)
  if (/(^|[^&])&&([^&]|$)/.test(bare) || /(^|[^|])\|\|([^|]|$)/.test(bare)) {
    return {
      decision: "deny",
      reason:
        "PowerShell 5.1構文ガード: 裸の `&&` / `||` は Windows PowerShell 5.1 で構文エラーになります。`;` と `$LASTEXITCODE`（または `$?`）を使用してください。",
    };
  }

  // 5b. Block shell redirection (> / >> / Out-File) writing directly into code/doc files (UTF-16/SJIS corruption risk)
  const codeDocExt = /\.(?:md|json|py|js|ts|jsx|tsx|ps1|sh|html|css|yml|yaml|xml|svg)$/i;
  // Find bare > or >> positions in bare (same indices as cmd because stripQuotedStrings preserves length).
  // Do NOT consume trailing whitespace in bare because quoted targets were replaced with spaces.
  const redirOpRe = /(?:^|[\s;|&])(?:1?>>?)/g;
  let m;
  while ((m = redirOpRe.exec(bare)) !== null) {
    const pos = m.index + m[0].length;
    const rest = cmd.slice(pos).replace(/^\s+/, "");
    // Extract quoted ("..." / '...') or unquoted token from original cmd
    const tokMatch = rest.match(/^(?:"([^"]+)"|'([^']+)'|([^\s;|&]+))/);
    if (!tokMatch) continue;
    const dest = (tokMatch[1] || tokMatch[2] || tokMatch[3] || "").trim();
    if (!dest || /^(?:&[12]|\$null|nul|\/dev\/null)$/i.test(dest)) continue;
    if (codeDocExt.test(dest)) {
      return {
        decision: "deny",
        reason:
          "PowerShell 5.1文字化けガード: コード/文書ファイル (" +
          dest +
          ") への `>` / `>>` リダイレクト出力は UTF-16/SJIS 文字化けの原因になります。`write_file` / `edit_file` ツールを使用してください。",
      };
    }
  }
  if (/\bOut-File\b/i.test(bare)) {
    const outFileRe = /\bOut-File\b[^\r\n|;]+/gi;
    let om;
    while ((om = outFileRe.exec(cmd)) !== null) {
      const seg = om[0];
      const tokens = seg.match(/"[^"]+"|'[^']+'|[^\s|;]+/g) || [];
      for (const rawTok of tokens) {
        const dest = rawTok.replace(/^['"]|['"]$/g, "");
        if (codeDocExt.test(dest)) {
          return {
            decision: "deny",
            reason:
              "PowerShell 5.1文字化けガード: コード/文書ファイル (" +
              dest +
              ") への `Out-File` 出力は文字化け/BOM混入の原因になります。`write_file` / `edit_file` ツールを使用してください。",
          };
        }
      }
    }
  }

  return { decision: "allow" };
}

let raw = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => {
  raw += chunk;
});

process.stdin.on("end", () => {
  try {
    if (!raw.trim()) {
      return respond({ decision: "allow" });
    }
    const payload = JSON.parse(raw);
    const toolCall = payload.toolCall || {};
    const toolName = String(toolCall.name || "");
    const args = toolCall.args || {};

    if (toolName === "run_command") {
      const cmd = args.CommandLine || args.command || args.commandLine || "";
      return respond(checkRunCommand(cmd));
    }

    if (toolName !== "write_file" && toolName !== "edit_file") {
      return respond({ decision: "allow" });
    }

    const rawPath = String(args.Path || args.path || "");
    const targetPath = normalizePath(rawPath);
    if (!targetPath) {
      return respond({ decision: "allow" });
    }

    // 1. Block direct edits to synced ~/.gemini/config copies
    if (/\/\.gemini\/config\/(skills|rules|plugins\/global-master-rules)\//i.test(targetPath)) {
      return respond({
        decision: "deny",
        reason:
          "単一ソース原則違反: ~/.gemini/config/ 配下の同期コピーは直接編集禁止です。nobuyukitakahashi/.agents/ 原本を編集し、sync_pc_env.ps1 / sync_mac_env.sh で同期してください。",
      });
    }

    // 2. Block direct file placement directly under 04_Delivery_Dept/outputs/<genre>/<file>
    const deliveryMatch = targetPath.match(/04_Delivery_Dept\/outputs\/([^/]+)\/([^/]+)$/i);
    if (deliveryMatch) {
      const fileName = deliveryMatch[2];
      if (fileName !== ".gitkeep" && fileName !== "INDEX.md") {
        return respond({
          decision: "deny",
          reason:
            "納品サブフォルダ規約違反: 04_Delivery_Dept/outputs/<genre>/ 直下へのファイル配置は禁止です。必ず <案件サブフォルダ>/ 配下（例: 04_Delivery_Dept/outputs/" +
            deliveryMatch[1] +
            "/<案件サブフォルダ>/" +
            fileName +
            "）へ格納してください。",
        });
      }
    }

    // 3. Block non-ASCII characters in .agents/ <subdirs> /*.ps1 (breaks Windows PowerShell 5.1 without UTF-8 BOM)
    if (/\/\.agents\/.*\.ps1$/i.test(targetPath) || /^\.agents\/.*\.ps1$/i.test(targetPath)) {
      const textToCheck = toolName === "write_file" ? (args.Content || "") : (args.Replacement || "");
      if (hasNonAscii(textToCheck)) {
        return respond({
          decision: "deny",
          reason:
            "PS1非ASCII禁止違反: .agents/ 配下の .ps1 は UTF-8(BOMなし) で保存されるため、日本語等の非ASCII文字を含めると Windows PowerShell 5.1 で構文エラーになります。純粋ASCIIのみで記述してください。",
        });
      }
    }

    // 4. Warn if writing or expanding > 24,000 bytes into AGENTS.md or SKILL.md
    const baseName = path.posix.basename(targetPath);
    if (baseName === "AGENTS.md" || baseName === "SKILL.md") {
      let projectedBytes = 0;
      if (toolName === "write_file") {
        const content = typeof args.Content === "string" ? args.Content : "";
        projectedBytes = Buffer.byteLength(content, "utf8");
      } else if (toolName === "edit_file" && rawPath && fs.existsSync(rawPath)) {
        const existingBytes = fs.statSync(rawPath).size;
        const targetBytes = Buffer.byteLength(String(args.Target || ""), "utf8");
        const replBytes = Buffer.byteLength(String(args.Replacement || ""), "utf8");
        projectedBytes = Math.max(0, existingBytes - targetBytes + replBytes);
      }
      if (projectedBytes > 24000) {
        return respond({
          decision: "ask",
          reason:
            baseName +
            " が 24,000 バイト上限を超過します (" +
            projectedBytes +
            " B)。切り捨て・予算圧迫防止のため references/ への分離を検討してください。",
        });
      }
    }

    return respond({ decision: "allow" });
  } catch (_) {
    // Fail-safe: never break tool execution on unexpected payload
    return respond({ decision: "allow" });
  }
});
