#!/usr/bin/env node
/**
 * Antigravity Lifecycle Hook: Organization Governance Guard (Cross-Platform)
 * Enforces:
 * 1. Single-source editing: blocks direct writes to ~/.gemini/config/(skills|rules|plugins/global-master-rules)/
 * 2. Delivery subfolder discipline: blocks direct file placement under 04_Delivery_Dept/outputs/<genre>/<file>
 * 3. PowerShell 5.1 safety (files): blocks non-ASCII characters in .agents/ <subdirs> /*.ps1 (UTF-8 no-BOM compatibility)
 * 4. Rule/Skill size guardrail: prompts before writing or expanding >24,000 bytes on AGENTS.md or SKILL.md
 * 5. PowerShell 5.1 & Windows safety (run_command): blocks bare && / ||, code/doc shell redirection, missing rg binary, unbounded Get-ChildItem -Recurse on cloud/root dirs, and fragile python -c inline quoting
 * 6. Google Drive shortcut safety (read_file): blocks direct read_file on .gdoc / .gsheet / .gslides pointer files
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

  // 5c. Block bare `rg` (ripgrep) invocations when rg is not installed on Windows
  if (/(?:^|[;|\r\n])\s*rg(?:\s|$)/.test(bare)) {
    return {
      decision: "deny",
      reason:
        "Windows未導入コマンドガード: このWindows環境には `rg` (ripgrep) が導入されていません。`Select-String`、`git grep`、または Python スクリプトを使用してください。",
    };
  }

  // 5d. Block unbounded `Get-ChildItem -Recurse` (without -Depth) on workspace root or cloud/home root directories
  // Match only on `bare` so quoted payloads (ssh "...", python -c "...") never false-positive.
  const gciBareRe = /\b(?:Get-ChildItem|gci)\b[^;|\r\n]*/gi;
  let gm;
  while ((gm = gciBareRe.exec(bare)) !== null) {
    const bareSeg = gm[0];
    if (/(?:^|\s)-Recurse\b/i.test(bareSeg) && !/(?:^|\s)-Depth\b/i.test(bareSeg)) {
      const origSeg = cmd.slice(gm.index, gm.index + bareSeg.length);
      const rawTokens = origSeg.match(/"(?:\\.|`"|[^"])*"|'(?:''|[^'])*'|[^\s]+/g) || [];
      const broadRootRe =
        /^(?:[a-z]:)?\/?(?:マイドライブ|Google\s*Drive)(?:\/(?:git(?:\/nobuyukitakahashi)?|My Documents(?:\/クライアント別)?))?$|(?:^|\/)OneDrive(?:\/My Documents(?:\/クライアント別)?)?$|\/Users\/[^/]+(?:\/\.gemini(?:\/antigravity(?:\/brain)?)?)?$|^\$(?:HOME|env:USERPROFILE)(?:\/\.gemini)?$/i;

      const pathArgs = [];
      // Skip leading command token (Get-ChildItem / gci)
      for (let ti = 1; ti < rawTokens.length; ti++) {
        const tok = rawTokens[ti];
        if (/^-(?:Path|LiteralPath)$/i.test(tok)) {
          if (ti + 1 < rawTokens.length) {
            pathArgs.push(rawTokens[++ti]);
          }
        } else if (/^-(?:Filter|Include|Exclude|ErrorAction|WarningAction|InformationAction|OutVariable|OutBuffer|PipelineVariable)$/i.test(tok)) {
          ti++; // skip flag's value token
        } else if (tok.startsWith("-")) {
          // boolean switch (-Recurse, -Force, -File, -Directory, etc.)
          continue;
        } else {
          // positional path argument (quoted or unquoted, including comma-separated lists)
          pathArgs.push(tok);
        }
      }

      let isUnsafe = pathArgs.length === 0;
      for (const pa of pathArgs) {
        // Handle comma-separated path lists if unquoted
        const subPaths = pa.startsWith('"') || pa.startsWith("'") ? [pa] : pa.split(",");
        for (const sp of subPaths) {
          const cleanTok = normalizePath(sp.trim().replace(/^['"]|['"]$/g, "")).replace(/\/+$/, "");
          if (!cleanTok || cleanTok === "." || cleanTok === "./" || broadRootRe.test(cleanTok)) {
            isUnsafe = true;
            break;
          }
        }
        if (isUnsafe) break;
      }

      if (isUnsafe) {
        return {
          decision: "deny",
          reason:
            "仮想FSハング防止ガード: Google Drive / OneDrive / ワークスペース直下での `-Depth` 指定なし `Get-ChildItem -Recurse` はタイムアウトの原因になります。`-Depth 2` 等を明示するか `git ls-files` を使用してください。",
        };
      }
    }
  }

  // 5e. Block fragile `python -c` / `py -c` inline invocations in Windows PowerShell 5.1
  // (nested quotes, backticks, $ expansion in "...", inner " in '...', unquoted code, or multiline payloads)
  const pyInlineRe = /(?:^|[;|&(\r\n])\s*(?:&\s+)?(?:[\w:\\/.-]+[\\/])?(?:python3?|py)(?:\.exe)?(?:\s+-[A-Za-z0-9.]+)*\s+-c(?=\s|$)/gi;
  let pm;
  while ((pm = pyInlineRe.exec(bare)) !== null) {
    const afterC = cmd.slice(pm.index + pm[0].length);
    const wsMatch = afterC.match(/^[ \t]*/);
    const rest = afterC.slice(wsMatch ? wsMatch[0].length : 0);
    let unsafeReason = "";

    if (!rest || (rest[0] !== '"' && rest[0] !== "'")) {
      unsafeReason = "未クォートまたは空の `-c` 引数";
    } else if (rest[0] === '"') {
      let closed = false;
      for (let i = 1; i < rest.length; i++) {
        const ch = rest[i];
        const nxt = i + 1 < rest.length ? rest[i + 1] : "";
        if (ch === "\r" || ch === "\n") {
          unsafeReason = "複数行の `-c` インラインコード";
          break;
        }
        if (ch === "\\" && nxt === '"') {
          unsafeReason = '`-c "..."` 内の `\\"` エスケープ（PS 5.1でクォート剥離・パイプ誤認が発生）';
          break;
        }
        if (ch === "`") {
          unsafeReason = '`-c "..."` 内のバッククォートエスケープ（PS 5.1ネイティブ引数渡しでクォート消失）';
          break;
        }
        if (ch === "$") {
          unsafeReason = '`-c "..."` 内の `$`（PowerShell変数展開によるコード破損）';
          break;
        }
        if (ch === '"') {
          if (nxt === '"') {
            unsafeReason = '`-c "..."` 内の連続ダブルクォート';
            break;
          }
          closed = true;
          break;
        }
      }
      if (!closed && !unsafeReason) {
        unsafeReason = "閉じられていない `-c` ダブルクォート";
      }
    } else if (rest[0] === "'") {
      let closed = false;
      for (let i = 1; i < rest.length; i++) {
        const ch = rest[i];
        const nxt = i + 1 < rest.length ? rest[i + 1] : "";
        if (ch === "\r" || ch === "\n") {
          unsafeReason = "複数行の `-c` インラインコード";
          break;
        }
        if (ch === '"') {
          unsafeReason = "`-c '...'` 内の `\"`（PS 5.1のWin32引数展開でダブルクォートが剥離し構文エラー発生）";
          break;
        }
        if (ch === "'") {
          if (nxt === "'") {
            unsafeReason = "`-c '...'` 内のネストされたシングルクォート `''`";
            break;
          }
          closed = true;
          break;
        }
      }
      if (!closed && !unsafeReason) {
        unsafeReason = "閉じられていない `-c` シングルクォート";
      }
    }

    if (unsafeReason) {
      return {
        decision: "deny",
        reason:
          "PowerShell 5.1 `python -c` 構文破損ガード: " +
          unsafeReason +
          " が検出されました。`@'\\n...\\n'@ | python -`（単一引用ヒアストリング標準入力渡し）または `.py` スクリプト実行を使用してください。",
      };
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

    if (toolName === "read_file") {
      const readPath = normalizePath(args.Path || args.path || "");
      if (/\.(?:gdoc|gsheet|gslides)$/i.test(readPath)) {
        return respond({
          decision: "deny",
          reason:
            "Google Driveショートカット直読ガード: `" +
            path.posix.basename(readPath) +
            "` はクラウド参照ファイルのため `read_file` では読み取れません（Incorrect function）。`gdocs` / `gsheets` スキルまたは書き出し済みPDF/テキストを使用してください。",
        });
      }
      return respond({ decision: "allow" });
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
