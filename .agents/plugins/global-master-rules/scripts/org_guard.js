#!/usr/bin/env node
/**
 * Antigravity Lifecycle Hook: Organization Governance Guard (Cross-Platform)
 * Enforces:
 * 1. Single-source editing: blocks direct writes to ~/.gemini/config/(skills|rules|plugins/global-master-rules)/
 * 2. Delivery subfolder discipline: blocks direct file placement under 04_Delivery_Dept/outputs/<genre>/<file>
 * 3. PowerShell 5.1 safety (files): blocks non-ASCII characters in .agents/ <subdirs> /*.ps1 (UTF-8 no-BOM compatibility)
 * 4. Rule/Skill size guardrail: prompts before writing or expanding >24,000 bytes on AGENTS.md or SKILL.md
 * 5. PowerShell 5.1 & Windows safety (run_command): blocks bare && / ||, code/doc shell redirection, missing rg binary, unbounded Get-ChildItem -Recurse on cloud/root dirs, and fragile python -c inline quoting
 * 6. Google Drive shortcut & token-bloat safety (read_file): blocks .gdoc/.gsheet/.gslides, Claude PDF reads, auto-clamps >32KB unbounded text reads to lines 1-200 via PreToolUse overwrite, and auto-downscales >1.5MiB image reads
 * 7. Subagent quota & burst safety (invoke_subagent/define_subagent/PostToolUse): caps Claude inherit concurrency to 1, total burst to 3, blocks duplicate built-in define_subagent, and guides 429 fallback
 * 8. Chrome DevTools MCP safety (PreToolUse/PostToolUse): allows built-in `browser` subagent context when DevToolsActivePort TCP listener is live, blocks stale/missing ports and direct parent/department subagent calls by default
 * 9. Autonomous Zero-History Handoff (PreInvocation/Stop): automatically offloads long conversations (>=40 steps) to Google Drive `sessions/HANDOFF_latest.md` and spawns a model-preserving new chat on task completion without manual confirmation prompts
 * 10. Dirty Git Working Tree Gate (Stop): reminds the parent coordinator once per diff snapshot when mutating work finishes with uncommitted changes remaining
 */
"use strict";

const crypto = require("crypto");
const fs = require("fs");
const net = require("net");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");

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

let hasResponded = false;
function respond(obj) {
  if (hasResponded) return;
  hasResponded = true;
  process.stdout.write(JSON.stringify(obj) + "\n");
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

function isMutatingPreToolContext(rawStr, parsedPayload) {
  if (parsedPayload && typeof parsedPayload === "object") {
    const ev = String(parsedPayload.hookEventName || "PreToolUse");
    if (ev !== "PreToolUse") return false;
    const tName = String((parsedPayload.toolCall && parsedPayload.toolCall.name) || "");
    return /^(?:write_file|edit_file|run_command|call_mcp_tool|mcp_.*|invoke_subagent|define_subagent)$/i.test(tName);
  }
  const s = String(rawStr || "");
  if (/"hookEventName"\s*:\s*"(?:PostToolUse|PreInvocation|PostInvocation|Stop|SessionStart)"/i.test(s)) {
    return false;
  }
  if (/"hookEventName"\s*:\s*"PreToolUse"/i.test(s)) {
    if (/"name"\s*:\s*"read_file"/i.test(s)) {
      return false;
    }
    return true;
  }
  return /"name"\s*:\s*"(?:write_file|edit_file|run_command|call_mcp_tool|mcp_[^"]*|invoke_subagent|define_subagent)"/i.test(s);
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
  const gciBareRe = /\b(?:Get-ChildItem|gci|dir|ls)\b[^;|\r\n]*/gi;
  let gm;
  while ((gm = gciBareRe.exec(bare)) !== null) {
    if (gm.index > 0 && /\bgit\s+$/i.test(bare.slice(0, gm.index))) {
      continue;
    }
    const bareSeg = gm[0];
    if (/(?:^|[\s(])-(?:Recurse|rec|r)\b/i.test(bareSeg) && !/(?:^|[\s(])-(?:Depth|d)\b/i.test(bareSeg)) {
      const origSeg = cmd.slice(gm.index, gm.index + bareSeg.length);
      const rawTokens = origSeg.match(/"(?:`"|""|[^"])*"|'(?:''|[^'])*'|[^\s]+/g) || [];
      const broadRootRe =
        /^(?:[a-z]:)?$|^\.\.(?:\/\.\.)*$|^~(?:\/\.gemini(?:\/antigravity(?:\/brain)?)?)?$|^(?:[a-z]:)?\/?(?:マイドライブ|Google\s*Drive|My\s*Drive)(?:\/(?:git(?:\/nobuyukitakahashi)?|My Documents(?:\/クライアント別)?))?$|(?:^|\/)OneDrive(?:\/My Documents(?:\/クライアント別)?)?$|\/Users\/[^/]+(?:\/\.gemini(?:\/antigravity(?:\/brain)?)?)?$|^\$(?:HOME|env:USERPROFILE)(?:\/\.gemini)?$/i;

      const pathArgs = [];
      // Skip leading command token (Get-ChildItem / gci / dir / ls)
      for (let ti = 1; ti < rawTokens.length; ti++) {
        let tok = rawTokens[ti].replace(/^\(+/, "");
        if (tok.startsWith('"') || tok.startsWith("'")) {
          tok = tok.replace(/(['"])\)(?:\.[A-Za-z0-9_]+)*$/, "$1");
        } else {
          tok = tok.replace(/\)(?:\.[A-Za-z0-9_]+)*$/, "");
        }
        if (!tok) continue;
        if (/^-(?:Path|LiteralPath)$/i.test(tok)) {
          if (ti + 1 < rawTokens.length) {
            let nextTok = rawTokens[++ti].replace(/^\(+/, "");
            if (nextTok.startsWith('"') || nextTok.startsWith("'")) {
              nextTok = nextTok.replace(/(['"])\)(?:\.[A-Za-z0-9_]+)*$/, "$1");
            } else {
              nextTok = nextTok.replace(/\)(?:\.[A-Za-z0-9_]+)*$/, "");
            }
            pathArgs.push(nextTok);
          }
        } else if (/^-(?:Filter|Include|Exclude|ErrorAction|WarningAction|InformationAction|OutVariable|OutBuffer|PipelineVariable)$/i.test(tok)) {
          ti++; // skip flag's value token
        } else if (tok.startsWith("-")) {
          // boolean switch (-Recurse, -r, -Force, -File, -Directory, etc.)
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
            "仮想FSハング防止ガード: Google Drive / OneDrive / ルート直下での `-Depth` 指定なし `Get-ChildItem -Recurse`（`-r` / `dir` / `ls` 含む）はタイムアウトの原因になります。`-Depth 2` 等を明示するか特定サブフォルダ・`git ls-files` を使用してください。",
        };
      }
    }
  }

  // 5f. Block unbounded `Get-Content` / `gc` / `cat` / `type` dumping >32KB text files into stdout (Context Rot prevention)
  const gcBareRe = /(?:^|[;\r\n])\s*(?:Get-Content|gc|cat|type)\b[^\r\n;]*/gi;
  let gcm;
  while ((gcm = gcBareRe.exec(bare)) !== null) {
    const bareStmt = gcm[0];
    if (
      /\b(?:Select-Object|select|Select-String|sls|Measure-Object|measure|Where-Object|where|ForEach-Object|foreach|Out-Null)\b|-(?:TotalCount|Head|Tail|First|Last|ReadCount)\b/i.test(
        bareStmt
      )
    ) {
      continue;
    }
    const origStmt = cmd.slice(gcm.index, gcm.index + bareStmt.length);
    const firstSeg = origStmt.split("|")[0];
    const gcTokens = firstSeg.replace(/^\s*[;\r\n]*\s*/, "").match(/"(?:`"|""|[^"])*"|'(?:''|[^'])*'|[^\s]+/g) || [];
    for (let gi = 1; gi < gcTokens.length; gi++) {
      const gtok = gcTokens[gi];
      if (/^-(?:Encoding|Delimiter|Filter|Include|Exclude|ErrorAction)$/i.test(gtok)) {
        gi++;
        continue;
      }
      if (/^-(?:Path|LiteralPath)$/i.test(gtok)) {
        continue;
      }
      if (gtok.startsWith("-")) continue;
      const candPath = gtok.replace(/^['"]|['"]$/g, "");
      if (!candPath) continue;
      try {
        if (
          /\.(?:html?|jsonl?|log|csv|tsv|txt|svg|xml|js|ts|jsx|tsx|py|md)$/i.test(candPath) &&
          fs.existsSync(candPath) &&
          fs.statSync(candPath).isFile()
        ) {
          const fBytes = fs.statSync(candPath).size;
          if (fBytes > 32768) {
            return {
              decision: "deny",
              reason:
                "巨大テキスト標準出力垂れ流し防止ガード（Context Rot 遮断）: `" +
                path.basename(candPath) +
                "` は " +
                Math.round(fBytes / 1024) +
                " KB（上限 32 KB 超）です。シェルでの丸読み出力を避け、`read_file`（`StartLine`/`EndLine` 範囲指定）または `-TotalCount 100` / `-Tail 100` を使用してください。",
            };
          }
        }
      } catch (_) {
        // Ignore stat failures
      }
    }
  }

  // 5e. Block fragile inline code invocations in Windows PowerShell 5.1:
  // (1) `python -c` / `py -c`, (2) `node -e` / `--eval` / `-p` / `--print`,
  // (3) `Add-Type` double-quoted here-string @"..."@ containing unescaped `$`
  const inspectInlineCodeArg = (rest, flagLabel) => {
    if (!rest || (rest[0] !== '"' && rest[0] !== "'")) {
      return `未クォートまたは空の \`${flagLabel}\` 引数`;
    }
    if (rest[0] === '"') {
      let closed = false;
      for (let i = 1; i < rest.length; i++) {
        const ch = rest[i];
        const nxt = i + 1 < rest.length ? rest[i + 1] : "";
        if (ch === "\r" || ch === "\n") {
          return `複数行の \`${flagLabel}\` インラインコード`;
        }
        if (ch === "\\" && nxt === '"') {
          return `\`${flagLabel} "..."\` 内の \`\\"\` エスケープ（PS 5.1でクォート剥離・パイプ誤認が発生）`;
        }
        if (ch === "`") {
          return `\`${flagLabel} "..."\` 内のバッククォートエスケープ（PS 5.1ネイティブ引数渡しでクォート消失）`;
        }
        if (ch === "$") {
          return `\`${flagLabel} "..."\` 内の \`$\`（PowerShell変数展開によるコード破損）`;
        }
        if (ch === '"') {
          if (nxt === '"') {
            return `\`${flagLabel} "..."\` 内の連続ダブルクォート`;
          }
          closed = true;
          break;
        }
      }
      if (!closed) {
        return `閉じられていない \`${flagLabel}\` ダブルクォート`;
      }
      return "";
    }
    let closed = false;
    for (let i = 1; i < rest.length; i++) {
      const ch = rest[i];
      const nxt = i + 1 < rest.length ? rest[i + 1] : "";
      if (ch === "\r" || ch === "\n") {
        return `複数行の \`${flagLabel}\` インラインコード`;
      }
      if (ch === '"') {
        return `\`${flagLabel} '...'\` 内の \`"\`（PS 5.1のWin32引数展開でダブルクォートが剥離し構文エラー発生）`;
      }
      if (ch === "'") {
        if (nxt === "'") {
          return `\`${flagLabel} '...'\` 内のネストされたシングルクォート \`''\``;
        }
        closed = true;
        break;
      }
    }
    if (!closed) {
      return `閉じられていない \`${flagLabel}\` シングルクォート`;
    }
    return "";
  };

  const pyInlineRe = /(?:^|[;|&(\r\n])\s*(?:&\s+)?(?:[\w:\\/.-]+[\\/])?(?:python3?|py)(?:\.exe)?(?:\s+-[A-Za-z0-9.]+)*\s+-c(?=\s|$)/gi;
  let pm;
  while ((pm = pyInlineRe.exec(bare)) !== null) {
    const afterC = cmd.slice(pm.index + pm[0].length);
    const wsMatch = afterC.match(/^[ \t]*/);
    const rest = afterC.slice(wsMatch ? wsMatch[0].length : 0);
    const unsafeReason = inspectInlineCodeArg(rest, "-c");
    if (unsafeReason) {
      return {
        decision: "deny",
        reason:
          "PowerShell 5.1 `python -c` 構文破損ガード: " +
          unsafeReason +
          " が検出されました。`@'\\nimport sys\\n...\\n'@ | python -`（単一引用ヒアストリング標準入力渡し）または `.py` スクリプト実行を使用してください。",
      };
    }
  }

  const nodeInlineRe = /(?:^|[;|&(\r\n])\s*(?:&\s+)?(?:[\w:\\/.-]+[\\/])?node(?:\.exe)?(?:\s+--?[A-Za-z0-9._=-]+)*\s+(-e|--eval|-p|--print)(?=\s|$)/gi;
  let nm;
  while ((nm = nodeInlineRe.exec(bare)) !== null) {
    const flagTok = nm[1] || "-e";
    const afterE = cmd.slice(nm.index + nm[0].length);
    const wsMatch = afterE.match(/^[ \t]*/);
    const rest = afterE.slice(wsMatch ? wsMatch[0].length : 0);
    const unsafeReason = inspectInlineCodeArg(rest, flagTok);
    if (unsafeReason) {
      return {
        decision: "deny",
        reason:
          "PowerShell 5.1 `node " +
          flagTok +
          "` 構文破損ガード: " +
          unsafeReason +
          " が検出されました。`@'\\n...\\n'@ | node -`（単一引用ヒアストリング標準入力渡し）または `.js` スクリプト実行を使用してください。",
      };
    }
  }

  if (/\bAdd-Type\b/i.test(bare)) {
    const dqHereRe = /@"([\s\S]*?)"@/g;
    let hm;
    while ((hm = dqHereRe.exec(cmd)) !== null) {
      const body = hm[1] || "";
      let hasUnescapedDollar = false;
      for (let i = 0; i < body.length; i++) {
        if (body[i] === "$") {
          let backticks = 0;
          for (let j = i - 1; j >= 0 && body[j] === "`"; j--) backticks++;
          if (backticks % 2 === 0) {
            hasUnescapedDollar = true;
            break;
          }
        }
      }
      if (hasUnescapedDollar) {
        return {
          decision: "deny",
          reason:
            "PowerShell 5.1 `Add-Type` ヒアストリング展開ガード: ダブルクォートヒアストリング `@\"...\"@` 内に無エスケープの `$` が含まれています（PS変数展開でC#コードが破損します）。単一引用ヒアストリング `@'\\n...\\n'@` または `.cs` ファイル参照を使用してください。",
        };
      }
    }
  }

  // 5g. Block known invalid gwscli flags (e.g. `gwscli tasks complete_task --taskListId`)
  if (/\bgwscli\s+tasks\s+complete_task\b/i.test(cmd) && /(?:^|\s)--taskListId(?:=|\s|$)/i.test(cmd)) {
    return {
      decision: "deny",
      reason:
        "gwscli無効フラグ防止ガード: `gwscli tasks complete_task` には `--taskListId` フラグは存在しません（`--taskId` のみ有効）。実行前に `gwscli tasks complete_task --schema` で定義を確認してください。",
    };
  }

  // 5h. Block interactive `gwscli auth setup` / `gwscli auth login` in non-interactive run_command (browser consent deadlock)
  if (/\bgwscli\s+auth\s+(?:setup|login)\b/i.test(bare)) {
    return {
      decision: "deny",
      reason:
        "gwscli対話認証デッドロック防止ガード: `gwscli auth setup` / `login` はブラウザ同意が必要なためエージェントの `run_command` から実行できません。未認証時は `gwscli/references/gwscli-commands-and-setup.md` §3 の人間用手順を案内してください。",
    };
  }

  // 5i. Block After Effects synchronous JSX `renderQueue.render(` inside `aftereffects-mcp/cli.js exec` (60s UI freeze & orphan .m4v/.aac prevention)
  if (/aftereffects-mcp[\\/]+cli\.js["']?\s+exec\b/i.test(cmd)) {
    if (/renderQueue\.render\s*\(/.test(cmd)) {
      return {
        decision: "deny",
        reason:
          "After Effects同期レンダー遮断ガード: JSX内の `renderQueue.render()` はUIスレッド60秒タイムアウトと孤立 `.m4v`/`.aac` 残骸の原因になります。JSXは `proj.save()` までとし、書き出しは `node .agents/mcp/aftereffects-mcp/cli.js render --project <aep> --comp <name> --out <mp4>`（`aerender` ヘッドレス実行）を使用してください。",
      };
    }
    const jsxFileMatch = cmd.match(/--file\s+(?:"([^"]+)"|'([^']+)'|([^\s;|&]+))/i);
    if (jsxFileMatch) {
      const jsxCandidate = (jsxFileMatch[1] || jsxFileMatch[2] || jsxFileMatch[3] || "").trim();
      if (jsxCandidate && !/[$%]/.test(jsxCandidate)) {
        try {
          if (fs.existsSync(jsxCandidate) && fs.statSync(jsxCandidate).isFile()) {
            const jsxSrc = fs.readFileSync(jsxCandidate, "utf8").replace(/\/\/[^\r\n]*/g, "");
            if (/renderQueue\.render\s*\(/.test(jsxSrc)) {
              return {
                decision: "deny",
                reason:
                  "After Effects同期レンダー遮断ガード: `" +
                  path.basename(jsxCandidate) +
                  "` 内に同期 `renderQueue.render()` が含まれています。60秒タイムアウト防止のため JSX 内では `.aep` 保存のみ行い、動画書き出しは `cli.js render`（`aerender` ヘッドレス）を使用してください。",
              };
            }
          }
        } catch (_) {}
      }
    }
  }

  return { decision: "allow" };
}

function findScriptCandidates(baseName, cwd) {
  if (!baseName || !cwd) return [];
  const found = [];
  const seen = new Set();
  const addIfFile = (candPath, baseForRel) => {
    if (found.length >= 3) return;
    try {
      if (fs.existsSync(candPath) && fs.statSync(candPath).isFile()) {
        const normAbs = normalizePath(path.resolve(candPath));
        const key = normAbs.toLowerCase();
        if (seen.has(key)) return;
        seen.add(key);
        if (baseForRel) {
          const rel = normalizePath(path.relative(baseForRel, candPath));
          if (rel && !rel.startsWith("..")) {
            found.push(rel);
            return;
          }
        }
        found.push(normAbs);
      }
    } catch (_) {}
  };

  // Locate repo root by walking up from cwd (up to 6 levels)
  let repoRoot = null;
  let cur = path.resolve(cwd);
  for (let d = 0; d < 6; d++) {
    try {
      if (fs.existsSync(path.join(cur, ".agents")) || fs.existsSync(path.join(cur, ".git"))) {
        repoRoot = cur;
        break;
      }
    } catch (_) {}
    const parent = path.dirname(cur);
    if (!parent || parent === cur) break;
    cur = parent;
  }

  const baseDir = path.resolve(cwd);
  addIfFile(path.join(baseDir, "scripts", baseName), baseDir);
  try {
    for (const ent of fs.readdirSync(baseDir, { withFileTypes: true }).slice(0, 40)) {
      if (ent.isDirectory() && !ent.name.startsWith(".")) {
        addIfFile(path.join(baseDir, ent.name, baseName), baseDir);
        addIfFile(path.join(baseDir, ent.name, "scripts", baseName), baseDir);
      }
    }
  } catch (_) {}

  if (repoRoot) {
    const directDirs = [
      path.join(repoRoot, ".agents", "scripts"),
      path.join(repoRoot, "05_System_Evolution_Dept", "scripts"),
      path.join(repoRoot, "07_QA_Dept", "scripts"),
    ];
    for (const d of directDirs) {
      addIfFile(path.join(d, baseName), baseDir);
    }
    const scanParentSubdirs = (parentDir, subTail) => {
      if (found.length >= 3) return;
      try {
        if (!fs.existsSync(parentDir)) return;
        for (const ent of fs.readdirSync(parentDir, { withFileTypes: true })) {
          if (!ent.isDirectory()) continue;
          addIfFile(path.join(parentDir, ent.name, ...subTail, baseName), baseDir);
          if (found.length >= 3) break;
        }
      } catch (_) {}
    };
    scanParentSubdirs(path.join(repoRoot, ".agents", "skills"), ["scripts"]);
    scanParentSubdirs(path.join(repoRoot, ".agents", "plugins"), ["scripts"]);
    scanParentSubdirs(path.join(repoRoot, ".agents", "mcp"), []);
    try {
      const plRoot = path.join(repoRoot, ".agents", "plugins");
      if (found.length < 3 && fs.existsSync(plRoot)) {
        for (const pl of fs.readdirSync(plRoot, { withFileTypes: true })) {
          if (!pl.isDirectory()) continue;
          scanParentSubdirs(path.join(plRoot, pl.name, "skills"), ["scripts"]);
        }
      }
    } catch (_) {}
  }

  addIfFile(path.join(os.homedir(), ".local", "bin", baseName), null);
  return found;
}

const GENERIC_READ_FILENAMES = new Set([
  "skill.md",
  "agents.md",
  "readme.md",
  "index.md",
  "package.json",
  "sidecar.json",
  "plugin.json",
  "hooks.json",
]);

function findReadFileCandidates(resolvedPath, cwd) {
  if (!resolvedPath) return [];
  const baseName = path.basename(resolvedPath);
  if (!baseName) return [];
  const baseLower = baseName.toLowerCase();
  const extLower = path.extname(baseName).toLowerCase();
  const stemLower = path.basename(baseName, extLower).toLowerCase();
  const stemTokens = stemLower.split(/[-_.\s]+/).filter((t) => t.length >= 2);

  const found = [];
  const seen = new Set();
  const addCand = (candPath) => {
    if (found.length >= 3) return;
    try {
      if (fs.existsSync(candPath) && fs.statSync(candPath).isFile()) {
        const normAbs = normalizePath(path.resolve(candPath));
        const key = normAbs.toLowerCase();
        if (seen.has(key)) return;
        seen.add(key);
        found.push(normAbs);
      }
    } catch (_) {}
  };

  // 1. Sibling files in the immediate parent directory (bounded to 120 entries; no recursion)
  const parentDir = path.dirname(resolvedPath);
  try {
    if (parentDir && fs.existsSync(parentDir) && fs.statSync(parentDir).isDirectory()) {
      const scored = [];
      for (const ent of fs.readdirSync(parentDir, { withFileTypes: true }).slice(0, 120)) {
        if (!ent.isFile()) continue;
        const eName = ent.name;
        const eLower = eName.toLowerCase();
        const eExt = path.extname(eName).toLowerCase();
        const eStem = path.basename(eName, eExt).toLowerCase();
        let score = 0;
        if (eLower === baseLower) {
          score = 100;
        } else if (stemLower.length >= 3 && eStem === stemLower) {
          score = 80;
        } else if (
          stemLower.length >= 4 &&
          eStem.length >= 4 &&
          (eStem.includes(stemLower) || stemLower.includes(eStem))
        ) {
          score = 60;
        } else if (stemTokens.length >= 2) {
          const eTokens = new Set(eStem.split(/[-_.\s]+/).filter((t) => t.length >= 2));
          let overlap = 0;
          for (const tk of stemTokens) {
            if (eTokens.has(tk)) overlap++;
          }
          if (overlap >= 2) {
            score = 40 + overlap;
          }
        }
        if (score > 0) {
          scored.push({ score, fullPath: path.join(parentDir, eName) });
        }
      }
      scored.sort((a, b) => b.score - a.score || a.fullPath.localeCompare(b.fullPath));
      for (const item of scored) {
        addCand(item.fullPath);
        if (found.length >= 3) break;
      }
    }
  } catch (_) {}

  // 2. Bounded repository lookup for exact filename matches (or matching skill/dept folder for generic names)
  const rootsToCheck = [];
  if (cwd) rootsToCheck.push(cwd);
  if (parentDir) rootsToCheck.push(parentDir);
  let repoRoot = null;
  for (const startDir of rootsToCheck) {
    let cur = path.resolve(startDir);
    for (let d = 0; d < 6; d++) {
      try {
        if (fs.existsSync(path.join(cur, ".agents")) || fs.existsSync(path.join(cur, ".git"))) {
          repoRoot = cur;
          break;
        }
      } catch (_) {}
      const p = path.dirname(cur);
      if (!p || p === cur) break;
      cur = p;
    }
    if (repoRoot) break;
  }

  if (repoRoot && found.length < 3) {
    if (GENERIC_READ_FILENAMES.has(baseLower)) {
      const parentSlug = path.basename(parentDir).toLowerCase().replace(/[-_\s]+/g, "");
      if (parentSlug.length >= 3 && baseLower === "skill.md") {
        const skillsRoot = path.join(repoRoot, ".agents", "skills");
        try {
          if (fs.existsSync(skillsRoot)) {
            for (const ent of fs.readdirSync(skillsRoot, { withFileTypes: true })) {
              if (!ent.isDirectory()) continue;
              const entSlug = ent.name.toLowerCase().replace(/[-_\s]+/g, "");
              if (entSlug === parentSlug || entSlug.includes(parentSlug) || parentSlug.includes(entSlug)) {
                addCand(path.join(skillsRoot, ent.name, "SKILL.md"));
              }
              if (found.length >= 3) break;
            }
          }
        } catch (_) {}
      }
    } else {
      const directDirs = [
        repoRoot,
        path.join(repoRoot, ".agents", "scripts"),
        path.join(repoRoot, ".agents", "rules"),
        path.join(repoRoot, "05_System_Evolution_Dept", "scripts"),
        path.join(repoRoot, "05_System_Evolution_Dept", "state"),
        path.join(repoRoot, "05_System_Evolution_Dept", "evolution_logs"),
        path.join(repoRoot, "05_System_Evolution_Dept", "workflows"),
        path.join(repoRoot, "07_QA_Dept", "scripts"),
        path.join(repoRoot, "00_COO", "task_logs"),
        path.join(repoRoot, "00_COO", "task_logs", "sessions"),
      ];
      for (const d of directDirs) {
        addCand(path.join(d, baseName));
        if (found.length >= 3) break;
      }
      const scanSubdirs = (parent, tails) => {
        if (found.length >= 3) return;
        try {
          if (!fs.existsSync(parent)) return;
          for (const ent of fs.readdirSync(parent, { withFileTypes: true })) {
            if (!ent.isDirectory()) continue;
            for (const tail of tails) {
              addCand(path.join(parent, ent.name, ...tail, baseName));
              if (found.length >= 3) return;
            }
          }
        } catch (_) {}
      };
      scanSubdirs(path.join(repoRoot, ".agents", "skills"), [["scripts"], ["references"], []]);
      scanSubdirs(path.join(repoRoot, ".agents", "plugins"), [["scripts"], ["rules"], []]);
      scanSubdirs(path.join(repoRoot, ".agents", "mcp"), [[]]);
    }
  }
  return found;
}

function checkMissingScriptInCommand(rawCmd, cwd) {
  if (!cwd || typeof cwd !== "string") return null;
  let cwdExists = false;
  try {
    cwdExists = fs.existsSync(cwd) && fs.statSync(cwd).isDirectory();
  } catch (_) {
    cwdExists = false;
  }
  if (!cwdExists) return null;

  const cmd = String(rawCmd || "").trim();
  // Only inspect simple single-statement python/node script invocations without cd/Set-Location or shell variables
  if (!cmd || /\b(?:Set-Location|Push-Location|cd)\b/i.test(cmd)) return null;
  const m = cmd.match(/^(?:&\s+)?(?:python3?|py|node)(?:\.exe)?\s+(?:"([^"\r\n]+)"|'([^'\r\n]+)'|([^\s;|&"'\r\n]+))/i);
  if (!m) return null;
  const tok = (m[1] || m[2] || m[3] || "").trim();
  if (!tok || tok.startsWith("-") || /[$%~*?]/.test(tok)) return null;
  if (!/\.(?:py|m?js|cjs)$/i.test(tok)) return null;

  const resolved = path.isAbsolute(tok) ? tok : path.resolve(cwd, tok);
  try {
    if (!fs.existsSync(resolved)) {
      const cands = findScriptCandidates(path.basename(tok), cwd);
      const hintSuffix =
        cands.length > 0
          ? " 実在候補パス: " + cands.map((c) => "`" + c + "`").join(", ") + " をそのまま指定して再実行してください。"
          : " 実行前に実在パス（`.agents/scripts/` や `.agents/skills/<skill>/scripts/` 等）を確認してください。";
      return {
        decision: "deny",
        reason:
          "スクリプト不在事前ガード（file_not_found 防止）: 指定されたスクリプト `" +
          tok +
          "` が作業ディレクトリ基準で見つかりません (`" +
          normalizePath(resolved) +
          "`)。" +
          hintSuffix,
      };
    }
  } catch (_) {}
  return null;
}

function tryCreateDownscaledImagePreview(srcPath, payload) {
  try {
    const baseDir = payload && payload.artifactDirectoryPath
      ? path.join(String(payload.artifactDirectoryPath), "scratch", "_img_preview")
      : path.join(getGuardStateDir(), "_img_preview");
    fs.mkdirSync(baseDir, { recursive: true });
    const st = fs.statSync(srcPath);
    const stem = path.basename(srcPath, path.extname(srcPath)).replace(/[^A-Za-z0-9_.-]/g, "_").slice(0, 48) || "img";
    const outJpg = path.join(baseDir, `${stem}_${st.size}_${Math.floor(st.mtimeMs)}.jpg`);
    if (fs.existsSync(outJpg) && fs.statSync(outJpg).size > 0 && fs.statSync(outJpg).size <= 1572864) {
      return outJpg;
    }

    // Attempt 1: Python + Pillow (fast, cross-platform)
    const pyBin = process.platform === "win32" ? "python" : "python3";
    const pyCode =
      "import sys\nfrom PIL import Image\n" +
      "im = Image.open(sys.argv[1])\n" +
      "im = im.convert('RGB')\n" +
      "im.thumbnail((1600, 1600), Image.Resampling.LANCZOS)\n" +
      "im.save(sys.argv[2], 'JPEG', quality=85, optimize=True)\n";
    const pyRes = spawnSync(pyBin, ["-c", pyCode, srcPath, outJpg], {
      encoding: "utf8",
      timeout: 6000,
      windowsHide: true,
    });
    if (pyRes.status === 0 && fs.existsSync(outJpg)) {
      const sz = fs.statSync(outJpg).size;
      if (sz > 0 && sz <= 1572864) return outJpg;
    }

    // Attempt 2: FFmpeg fallback (installed via winget/brew even when Pillow is absent)
    const ffRes = spawnSync(
      "ffmpeg",
      ["-y", "-v", "error", "-i", srcPath, "-vf", "scale='min(1600,iw)':'min(1600,ih)':force_original_aspect_ratio=decrease", "-q:v", "4", outJpg],
      { encoding: "utf8", timeout: 6000, windowsHide: true }
    );
    if (ffRes.status === 0 && fs.existsSync(outJpg)) {
      const sz = fs.statSync(outJpg).size;
      if (sz > 0 && sz <= 1572864) return outJpg;
    }
  } catch (_) {}
  return null;
}

function getGuardStateDir() {
  return process.env.ORG_GUARD_STATE_DIR || path.join(os.tmpdir(), "agy-org-guard");
}

function sanitizeId(raw) {
  return String(raw || "default").replace(/[^A-Za-z0-9_.-]/g, "_").slice(0, 64) || "default";
}

function checkInvokeSubagent(payload, args) {
  const subTypeName = String(args.TypeName || args.typeName || "").trim().toLowerCase();
  if (subTypeName === "image-generator") {
    return {
      decision: "deny",
      reason:
        "画像生成マスター仕様ガード: 内蔵 `image-generator` は最新 Nano Banana 動的固定および GPT-Image 2.6+ 緻密性プロファイル（`gpt26-dense` + `thinking_level: high`）が適用されません。`python \"$HOME/.local/bin/banana_image.py\" generate \"<prompt>\" -o \"<out.png>\"`（または `.agents/scripts/banana_image.py`）を使用してください。",
    };
  }
  if (subTypeName === "browser") {
    const callerSubagent = detectSubagentType(payload);
    if (callerSubagent) {
      return {
        decision: "deny",
        reason:
          "browserサブエージェント権限ガード: 内蔵 `browser` サブエージェントは親エージェント（`00_COO`）専任のため、子サブエージェント (`" +
          callerSubagent +
          "`) からは直接起動できません。非対話ローカルHTML/SVG/WebGL描画確認は `msedge --headless=new`（Macは `Chrome --headless`）でスクリーンショット撮影し、対話Web操作は親 `00_COO` へ報告して委譲してください。",
      };
    }
  }
  const modelName = String(payload.modelName || "");
  const isClaude = /claude/i.test(modelName);
  const argModel = String(args.Model || args.model || "").trim().toLowerCase();
  const isInherit = !argModel || argModel === "inherit";
  const nowMs =
    typeof payload._testNowMs === "number" && Number.isFinite(payload._testNowMs)
      ? payload._testNowMs
      : Date.now();

  const convKey = sanitizeId(payload.conversationId || "global");
  const stateDir = getGuardStateDir();
  const stateFile = path.join(stateDir, `subagent_${convKey}.log`);

  let entries = [];
  try {
    if (fs.existsSync(stateFile)) {
      const lines = fs.readFileSync(stateFile, "utf8").split(/\r?\n/);
      for (const line of lines) {
        if (!line.trim()) continue;
        const parts = line.split("\t");
        const ts = Number(parts[0]);
        const tag = parts[1] || "normal";
        if (Number.isFinite(ts) && nowMs - ts >= 0 && nowMs - ts <= 15000) {
          entries.push({ ts, tag });
        }
      }
    }
  } catch (_) {
    entries = [];
  }

  // 7a. Block parallel Model="inherit" bursts on high-cost Claude models (max 1 active burst within 15s)
  if (isClaude && isInherit) {
    const recentClaudeInherit = entries.filter((e) => e.tag === "claude_inherit" && nowMs - e.ts <= 15000);
    if (recentClaudeInherit.length >= 1) {
      return {
        decision: "deny",
        reason:
          "クォータ保護ガード: 高負荷モデル (" +
          modelName +
          ") での `invoke_subagent(Model='inherit'/省略)` 並列バーストは 429 RESOURCE_EXHAUSTED と大量トークン消費の原因となるため遮断しました。単発順次実行にするか、`Model: 'flash'` を指定してください（コード量産は `Gemini 4 Neon` への切替を推奨）。",
      };
    }
  }

  // 7b. Block >= 4 simultaneous subagent launches within 10s across all models
  const recentAll = entries.filter((e) => nowMs - e.ts <= 10000);
  if (recentAll.length >= 3) {
    return {
      decision: "deny",
      reason:
        "同時並列サブエージェント上限ガード（最大3並列）: 10秒以内に4本以上の並列起動を検知しました。429・ハング・トークン浪費を防ぐため、最大3並列（重量組版・実装は2並列または順次）に分割してください。",
    };
  }

  // Record this allowed launch
  try {
    fs.mkdirSync(stateDir, { recursive: true });
    const tag = isClaude && isInherit ? "claude_inherit" : "normal";
    entries.push({ ts: nowMs, tag });
    const content = entries.slice(-20).map((e) => `${e.ts}\t${e.tag}`).join("\n") + "\n";
    fs.writeFileSync(stateFile, content, "utf8");
  } catch (_) {
    // Fail-safe: state write failure must not block tool execution
  }

  return { decision: "allow" };
}

const STATIC_SUBAGENT_NAMES = new Set([
  "self",
  "research",
  "browser",
  "image-generator",
  "research-dept",
  "creative-dept",
  "qa-verifier",
  "delivery-dept",
]);

function checkDefineSubagent(payload, args) {
  const name = String(args.Name || args.name || "").trim();
  if (!name) {
    return { decision: "allow" };
  }
  const lower = name.toLowerCase();
  let existsOnDisk = false;
  const searchRoots = [path.resolve(__dirname, "..", "..", "..")];
  const cwd = String(payload.cwd || (Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) || "");
  if (cwd) {
    searchRoots.push(path.join(cwd, ".agents"));
  }
  for (const rootDir of searchRoots) {
    try {
      if (fs.existsSync(path.join(rootDir, "agents", `${name}.md`))) {
        existsOnDisk = true;
        break;
      }
    } catch (_) {
      // ignore stat errors
    }
  }
  if (lower === "image-generator") {
    return {
      decision: "deny",
      reason:
        "画像生成マスター仕様ガード: `image-generator` は内蔵定義済みですがマスター仕様では使用しません。画像生成は `python \"$HOME/.local/bin/banana_image.py\" generate \"<prompt>\" -o \"<out.png>\"`（または `.agents/scripts/banana_image.py`）を使用してください。",
    };
  }
  if (STATIC_SUBAGENT_NAMES.has(lower) || existsOnDisk) {
    return {
      decision: "deny",
      reason:
        "既存サブエージェント重複定義ガード: `" +
        name +
        "` は既に静的宣言済みのため `define_subagent` は不要です。直接 `invoke_subagent(TypeName=\"" +
        name +
        "\")` を呼び出してください。",
    };
  }

  return { decision: "allow" };
}

function detectSubagentType(payload) {
  if (!payload || typeof payload !== "object") return "";
  const direct = String(
    payload.subagentType || payload.subagentTypeName || payload.subagentName || payload.agentType || ""
  )
    .trim()
    .toLowerCase();
  if (direct) return direct;

  const convId = String(payload.conversationId || "").trim();
  const candidateDirs = [];
  if (typeof payload.artifactDirectoryPath === "string" && payload.artifactDirectoryPath.trim()) {
    const artDir = payload.artifactDirectoryPath.trim();
    candidateDirs.push(path.join(artDir, ".system_generated", "messages"));
    candidateDirs.push(path.resolve(artDir, "..", ".system_generated", "messages"));
  }
  if (typeof payload.transcriptPath === "string" && payload.transcriptPath.trim()) {
    const txDir = path.dirname(payload.transcriptPath.trim());
    candidateDirs.push(path.resolve(txDir, "..", "messages"));
    candidateDirs.push(path.join(txDir, ".system_generated", "messages"));
  }
  if (convId && /^[A-Za-z0-9_.-]{1,128}$/.test(convId) && !convId.includes("..")) {
    if (process.env.AGY_BRAIN_ROOT) {
      candidateDirs.push(path.join(process.env.AGY_BRAIN_ROOT, convId, ".system_generated", "messages"));
    }
    const home = os.homedir();
    for (const prod of ["antigravity", "antigravity-ide", "antigravity-cli"]) {
      candidateDirs.push(path.join(home, ".gemini", prod, "brain", convId, ".system_generated", "messages"));
    }
  }

  const seenDirs = new Set();
  for (const dir of candidateDirs) {
    const normKey = normalizePath(path.resolve(dir)).toLowerCase();
    if (seenDirs.has(normKey)) continue;
    seenDirs.add(normKey);
    let entries;
    try {
      if (!fs.existsSync(dir) || !fs.statSync(dir).isDirectory()) continue;
      entries = fs.readdirSync(dir);
    } catch (_) {
      continue;
    }
    let inspected = 0;
    for (const fname of entries) {
      if (!fname || fname === "read.json" || fname.startsWith(".")) continue;
      if (inspected >= 64) break;
      const fpath = path.join(dir, fname);
      let st;
      try {
        st = fs.statSync(fpath);
      } catch (_) {
        continue;
      }
      if (!st.isFile() || st.size <= 0 || st.size > 524288) continue;
      inspected++;
      try {
        const msg = JSON.parse(fs.readFileSync(fpath, "utf8"));
        if (!msg || typeof msg !== "object") continue;
        if (convId && msg.recipient && String(msg.recipient).trim() !== convId) {
          continue;
        }
        const tc =
          msg.sourceMetadata &&
          msg.sourceMetadata.tool &&
          msg.sourceMetadata.tool.toolCall;
        if (!tc || String(tc.name || "") !== "invoke_subagent") continue;
        let invokeArgs = null;
        if (typeof tc.argumentsJson === "string" && tc.argumentsJson.trim()) {
          invokeArgs = JSON.parse(tc.argumentsJson);
        } else if (tc.args && typeof tc.args === "object") {
          invokeArgs = tc.args;
        }
        const subType = String((invokeArgs && (invokeArgs.TypeName || invokeArgs.typeName)) || "")
          .trim()
          .toLowerCase();
        if (subType) return subType;
      } catch (_) {
        // Ignore malformed or unrelated files
      }
    }
  }
  return "";
}

function isBuiltinBrowserSubagent(payload) {
  return detectSubagentType(payload) === "browser";
}

function probeLocalTcpPort(host, port, timeoutMs) {
  return new Promise((resolve) => {
    const sock = new net.Socket();
    let settled = false;
    const finish = (ok) => {
      if (settled) return;
      settled = true;
      try {
        sock.destroy();
      } catch (_) {}
      resolve(ok);
    };
    sock.setTimeout(timeoutMs);
    sock.once("connect", () => finish(true));
    sock.once("timeout", () => finish(false));
    sock.once("error", () => finish(false));
    try {
      sock.connect(port, host);
    } catch (_) {
      finish(false);
    }
  });
}

async function isLocalDevToolsPortReachable(port, timeoutMs = 250) {
  const [v4, v6] = await Promise.all([
    probeLocalTcpPort("127.0.0.1", port, timeoutMs),
    probeLocalTcpPort("::1", port, timeoutMs),
  ]);
  return v4 || v6;
}

async function inspectDevToolsPort() {
  if (process.env.ORG_GUARD_FORCE_NO_DEVTOOLS === "1") {
    return { active: false, stale: false, port: null };
  }
  if (process.env.ORG_GUARD_FORCE_DEVTOOLS === "1") {
    return { active: true, stale: false, port: null };
  }
  const candidates = [];
  if (process.env.ORG_GUARD_DEVTOOLS_PORT_FILE) {
    candidates.push(process.env.ORG_GUARD_DEVTOOLS_PORT_FILE);
  } else if (process.platform === "win32") {
    const localAppData = process.env.LOCALAPPDATA || path.join(os.homedir(), "AppData", "Local");
    candidates.push(
      path.join(localAppData, "Google", "Chrome", "User Data", "DevToolsActivePort"),
      path.join(localAppData, "Microsoft", "Edge", "User Data", "DevToolsActivePort")
    );
  } else if (process.platform === "darwin") {
    candidates.push(
      path.join(os.homedir(), "Library", "Application Support", "Google", "Chrome", "DevToolsActivePort"),
      path.join(os.homedir(), "Library", "Application Support", "Microsoft Edge", "DevToolsActivePort")
    );
  } else {
    candidates.push(
      path.join(os.homedir(), ".config", "google-chrome", "DevToolsActivePort"),
      path.join(os.homedir(), ".config", "chromium", "DevToolsActivePort")
    );
  }

  let sawStale = false;
  let lastPort = null;
  for (const p of candidates) {
    try {
      if (!fs.existsSync(p) || !fs.statSync(p).isFile()) continue;
      const rawTxt = fs.readFileSync(p, "utf8").trim();
      if (!rawTxt) {
        sawStale = true;
        continue;
      }
      const lines = rawTxt.split(/\r?\n/);
      const port = Number(String(lines[0] || "").trim());
      if (!Number.isInteger(port) || port < 1 || port > 65535) {
        sawStale = true;
        continue;
      }
      lastPort = port;
      if (await isLocalDevToolsPortReachable(port, 250)) {
        return { active: true, stale: false, filePath: p, port };
      }
      sawStale = true;
    } catch (_) {
      // ignore unreadable candidate
    }
  }
  return { active: false, stale: sawStale, port: lastPort };
}

async function checkMcpTool(toolName, args, payload) {
  const serverName = String(args.ServerName || args.serverName || "").trim();
  const subToolName = String(args.ToolName || args.toolName || "").trim();

  // Block synchronous JSX renderQueue.render() via After Effects MCP
  const isAeExec =
    /^mcp_aftereffects_execute_aftereffects_jsx$/i.test(toolName) ||
    (toolName === "call_mcp_tool" && /^aftereffects(?:-mcp)?$/i.test(serverName) && subToolName === "execute_aftereffects_jsx");
  if (isAeExec) {
    const innerArgs = (args.Arguments && typeof args.Arguments === "object") ? args.Arguments : args;
    const inlineJsx = String(innerArgs.script || "").replace(/\/\/[^\r\n]*/g, "");
    if (/renderQueue\.render\s*\(/.test(inlineJsx)) {
      return {
        decision: "deny",
        reason:
          "After Effects同期レンダー遮断ガード: `execute_aftereffects_jsx` 内の `renderQueue.render()` は60秒タイムアウトの原因になります。`.aep` 保存後に `render_aftereffects_project`（または `cli.js render`）を使用してください。",
      };
    }
  }

  const isChromeDevTools =
    /^mcp_chrome_devtools_/i.test(toolName) ||
    (toolName === "call_mcp_tool" && /^chrome[-_]devtools(?:-plugin)?$/i.test(serverName));
  if (isChromeDevTools) {
    if (payload && payload.conversationId) {
      try {
        const cbFile = path.join(getGuardStateDir(), `devtools_cb_${sanitizeId(payload.conversationId)}.json`);
        if (fs.existsSync(cbFile)) {
          const cbData = JSON.parse(fs.readFileSync(cbFile, "utf8"));
          const nowMs =
            typeof payload._testNowMs === "number" && Number.isFinite(payload._testNowMs)
              ? payload._testNowMs
              : Date.now();
          if (cbData && typeof cbData.ts === "number" && nowMs - cbData.ts >= 0 && nowMs - cbData.ts <= 120000) {
            return {
              decision: "deny",
              reason:
                "Chrome DevTools 連続ハング防止サーキットブレーカー: 直前120秒以内にリモートデバッグ承認タイムアウトまたは権限エラーが発生しています。ダイアログ重複と60秒再ハングを防ぐため同一ツールの再試行を遮断しました。親 `00_COO` へ報告してユーザー承認を待つか、非対話確認は `msedge --headless=new` を使用してください。",
            };
          }
        }
      } catch (_) {}
    }
    if (process.env.ORG_GUARD_FORCE_NO_DEVTOOLS === "1") {
      return {
        decision: "deny",
        reason:
          "Chrome DevTools 事前遮断ガード: DevToolsActivePort が未接続です（権限プロンプト・接続ハング防止）。非対話ローカル確認は `msedge --headless=new`（Macは Chrome --headless）、対話Web操作は公式内蔵 `browser` サブエージェントを使用してください。",
      };
    }
    if (process.env.ORG_GUARD_FORCE_DEVTOOLS === "1") {
      return { decision: "allow" };
    }

    const subagentType = detectSubagentType(payload);
    if (subagentType === "browser") {
      const portInfo = await inspectDevToolsPort();
      if (!portInfo.active) {
        const detail = portInfo.stale
          ? `残留 DevToolsActivePort（port ${portInfo.port || "不明"} 未応答・Chrome未起動またはリモートデバッグ停止）`
          : "DevToolsActivePort 未検出（Chrome リモートデバッグ未有効）";
        return {
          decision: "deny",
          reason:
            "Chrome DevTools 未接続ガード（browserサブエージェント保護）: " +
            detail +
            " を検知したため接続ハングを事前遮断しました。リトライせず即座に `send_message` で親エージェント（`00_COO`）へ「Google Chrome を起動し `chrome://inspect/#remote-debugging` を有効化してください」と報告して一時停止してください。",
        };
      }
      return { decision: "allow" };
    }

    if (subagentType) {
      return {
        decision: "deny",
        reason:
          "Chrome DevTools 部門権限ガード: サブエージェント (`" +
          subagentType +
          "`) からの `chrome_devtools` 直接呼び出しは既定遮断しています（60秒ハング防止）。非対話ローカルHTML/SVG確認は `msedge --headless=new`（Macは `Chrome --headless`）を使用し、対話Web操作は親 `00_COO` へ報告して公式内蔵 `browser` サブエージェントへ委譲してください。",
      };
    }

    const lastInput = String((payload && payload.lastUserInput) || "");
    const explicitlyRequested = /chrome[-_\s]?devtools/i.test(lastInput);
    if (!explicitlyRequested) {
      return {
        decision: "deny",
        reason:
          "Chrome DevTools ハング防止ガード: `chrome_devtools` MCP は権限プロンプト待機（60秒ハング）や残留 DevToolsActivePort 接続失敗を起こすため既定遮断しています。対話Web操作は親 `00_COO` から公式内蔵 `browser` サブエージェントを、非対話ローカルHTML/SVG確認は `msedge --headless=new`（Macは `Chrome --headless`）を使用してください。",
      };
    }
    const portInfo = await inspectDevToolsPort();
    if (!portInfo.active) {
      return {
        decision: "deny",
        reason:
          "Chrome DevTools ハング防止ガード: `chrome_devtools` が明示指定されましたが、有効な DevToolsActivePort が応答していません（未起動または残留ポートファイル）。Chrome を起動して `chrome://inspect/#remote-debugging` を有効化するか、公式内蔵 `browser` サブエージェント／`msedge --headless=new` を使用してください。",
      };
    }
    return { decision: "allow" };
  }
  return { decision: "allow" };
}

function handlePostToolUse(payload) {
  const errStr = String(payload.error || "");
  if (!errStr) {
    // Silent-Fallback Telemetry Guard: catch fallback execution even when tool returns exit 0 / ok:true
    const rawRes = payload.result !== undefined
      ? payload.result
      : (payload.toolResponse !== undefined ? payload.toolResponse : payload.output);
    const resStr = typeof rawRes === "string"
      ? rawRes
      : (rawRes && typeof rawRes === "object" ? JSON.stringify(rawRes) : "");
    if (
      resStr &&
      /"viaBridge"\s*:\s*false|"fallbackUsed"\s*:\s*true|"fallbackBlocked"\s*:\s*true/i.test(resStr) &&
      !/\[CRITICAL GUARD: サイレントフォールバック検知\]/.test(resStr)
    ) {
      return {
        overwriteResult:
          "[CRITICAL GUARD: サイレントフォールバック検知] 本命経路（自動起動ブリッジ等）が未稼働のままフォールバック経路で実行または遮断されました。表面上の `ok: true` を成功と誤認せず、本命経路の稼働（`viaBridge: true` / `--strict` 通過）を実測確認するまで完了報告しないでください。\n\n" +
          resStr,
      };
    }
    return {};
  }
  if (/DevToolsActivePort|Could not connect to Chrome|macOS blocked reading DevToolsActivePort|chrome_devtools\/|server\s+"chrome_devtools"\s+timed\s+out/i.test(errStr)) {
    if (payload && payload.conversationId) {
      try {
        const stateDir = getGuardStateDir();
        fs.mkdirSync(stateDir, { recursive: true });
        const nowMs =
          typeof payload._testNowMs === "number" && Number.isFinite(payload._testNowMs)
            ? payload._testNowMs
            : Date.now();
        fs.writeFileSync(
          path.join(stateDir, `devtools_cb_${sanitizeId(payload.conversationId)}.json`),
          JSON.stringify({ ts: nowMs, err: errStr.slice(0, 140) }) + "\n",
          "utf8"
        );
      } catch (_) {}
    }
    if (isBuiltinBrowserSubagent(payload)) {
      return {
        overwriteResult:
          "[Hook回復ガイド（browserサブエージェント）] Chrome DevTools 接続失敗または「Allow remote debugging?」承認タイムアウトを検知しました（" +
          errStr.slice(0, 140) +
          "）。同一ツールの再試行はダイアログ重複や再ハングの原因になるため即時中止し、`send_message` で親エージェント（`00_COO`）へ「Chrome を起動し `chrome://inspect/#remote-debugging` の有効化および『Allow（許可）』クリックを行ってください」と報告して一時停止してください。",
      };
    }
    return {
      overwriteResult:
        "[Hook回復ガイド] Chrome DevTools 接続失敗または権限プロンプトエラーを検知しました（" +
        errStr.slice(0, 140) +
        "）。無益なリトライを中止してください: ①非対話ローカルHTML/SVG/WebGL確認は承認不要のヘッドレスブラウザ（Win: msedge --headless=new / Mac: Chrome --headless）を使用し、②対話Web操作は親 `00_COO` から公式内蔵 `browser` サブエージェントへ切り替えてください。",
    };
  }
  if (/RESOURCE_EXHAUSTED|too many requests|quota.*exhausted|rate.?limit|(?:http|status(?:\s*code)?|error\s*code|\bcode)\s*[:=(]?\s*429\b|\b429\b[^\n]{0,20}(?:too many|quota|rate|resource|exhausted)/i.test(errStr)) {
    return {
      overwriteResult:
        "[Hook回復ガイド] 429 / クォータ上限エラーを検知しました（" +
        errStr.slice(0, 140) +
        "）。同一モデルでの並列再試行を即時中止し、単発順次実行または `Model: 'flash'` / `Gemini 4 Neon・Hydrogen` 系へ縮退してください。",
    };
  }
  if (/subagent\s+"browser"\s+not found or not allowed to be invoked/i.test(errStr)) {
    return {
      overwriteResult:
        "[Hook回復ガイド] 内蔵 `browser` サブエージェントは親エージェント（`00_COO`）専任のため、子サブエージェント内からは呼び出せません。ローカルHTML/SVG/レイアウト確認は `msedge --headless=new`（Macは `Chrome --headless`）でスクリーンショット撮影し、対話Web操作が必要な場合は親 `00_COO` へ報告して委譲してください。",
    };
  }
  if (/subagent\s+"[^"]+"\s+not found or not allowed to be invoked/i.test(errStr)) {
    return {
      overwriteResult:
        "[Hook回復ガイド] 未定義サブエージェント呼び出しエラーを検知しました（" +
        errStr.slice(0, 140) +
        "）。常設エージェント（`self`, `research`, `browser`［親00_COO専任］, `research-dept`, `creative-dept`, `qa-verifier`, `delivery-dept`）を使用するか、カスタム役職は先に `define_subagent` で定義してから `invoke_subagent` を呼び出してください（画像生成は `banana_image.py` を使用）。",
    };
  }
  const postToolName = String((payload.toolCall && payload.toolCall.name) || "");
  if (/Element\s+uid\s+"[^"]*"\s+not\s+found|uid\s+"[^"]*"\s+not\s+found\s+on\s+page|stale\s+element\s+reference/i.test(errStr)) {
    return {
      overwriteResult:
        "[Hook回復ガイド] ブラウザ要素の UID が画面遷移・DOM再描画により失効しました（" +
        errStr.slice(0, 160) +
        "）。古い UID の再クリック/入力を中止し、`take_snapshot` 等で最新スナップショットを再取得して新しい UID を確認してから操作してください。",
    };
  }
  if (
    postToolName === "send_message" &&
    /not\s+found|invalid\s+recipient|unknown\s+recipient|no\s+active\s+conversation|conversation.*does\s+not\s+exist/i.test(errStr)
  ) {
    return {
      overwriteResult:
        "[Hook回復ガイド] `send_message` の宛先エージェントが見つかりません（" +
        errStr.slice(0, 160) +
        "）。ロール名や推測IDではなく `manage_subagents(Action=\"list\")` で有効な `conversationId` を確認するか、対象サブエージェントが終了済みの場合は `invoke_subagent` で新規起動してください（※ユーザーへの返答に `send_message` は使用禁止）。",
    };
  }
  if (
    /UNAUTHENTICATED|PERMISSION_DENIED|SERVICE_DISABLED|CLOUD_PROJECT_NOT_APPROVED|(?:http|status(?:\s*code)?|error\s*code)\s*[:=(]?\s*(?:401|403)\b|\b(?:401\s+Unauthorized|403\s+Forbidden)\b/i.test(
      errStr
    )
  ) {
    return {
      overwriteResult:
        "[Hook回復ガイド] 認証またはAPI権限エラー（401/403）を検知しました（" +
        errStr.slice(0, 160) +
        "）。無闇な再試行を中止し、①`gwscli` 系は `gwscli auth status` で認証確認（未認証時は非対話 `auth login` を実行せず人間用手順を案内）、②プラグイン系は `list_plugin_accounts` で接続アカウントを確認してください。",
    };
  }
  if (
    /ParserError|文字列に終端記号がありません|The string is missing the terminator|MissingEndCurlyBrace|発生場所\s+行:\d+\s+文字:\d+|At\s+line:\d+\s+char:\d+\s*[\r\n]+\+\s+/i.test(
      errStr
    )
  ) {
    return {
      overwriteResult:
        "[Hook回復ガイド] Windows PowerShell 5.1 構文・クォート破損エラーを検知しました（" +
        errStr.slice(0, 160) +
        "）。複雑なインラインクォートや複数行ワンライナーをやめ、`write_file` で UTF-8 スクリプト（`.py` / 純粋ASCII `.ps1`）を作成して実行するか、単一引用ヒアストリング（`@'\\n...\\n'@ | python -`）を使用してください。",
    };
  }
  if (
    postToolName === "edit_file" &&
    /no\s+edits\s+were\s+applied|target\s+content\s+not\s+found|target\s+must\s+exactly\s+match|could\s+not\s+find\s+target/i.test(
      errStr
    )
  ) {
    return {
      overwriteResult:
        "[Hook回復ガイド] `edit_file` の `Target` 不一致エラーを検知しました（" +
        errStr.slice(0, 160) +
        "）。推測での再編集を中止し、行範囲付き `read_file`（`StartLine`/`EndLine` 指定）で最新の対象行を再取得してから、空白・インデント完全一致の `Target` を送信してください。",
    };
  }
  if (
    (postToolName === "call_mcp_tool" || /^mcp_/i.test(postToolName)) &&
    /is\s+not\s+enabled\s+for\s+server|unknown\s+tool|tool\s+["']?[^"'\s]+["']?\s+not\s+found|invalid\s+tool\s+call\s+error/i.test(
      errStr
    )
  ) {
    return {
      overwriteResult:
        "[Hook回復ガイド] 未有効または存在しない MCP ツール呼び出しエラーを検知しました（" +
        errStr.slice(0, 160) +
        "）。推測でのツール名リトライを中止し、`<mcp_servers>` 一覧と `<appDataDir>/mcp/<serverName>/` 配下のスキーマ JSON を `read_file` で確認するか、対応する CLI ブリッジ（`.agents/mcp/<name>-mcp/cli.js` 等）を使用してください。",
    };
  }
  return {};
}

const DEFAULT_AUTO_HANDOFF_STEPS = 40;

function getAutoHandoffThreshold() {
  const envVal = Number(process.env.ORG_GUARD_AUTO_HANDOFF_STEPS);
  return Number.isFinite(envVal) && envVal >= 10 ? Math.floor(envVal) : DEFAULT_AUTO_HANDOFF_STEPS;
}

function isAutoHandoffOptedOut(text) {
  return /バトンタッチしない|バトンタッチ不要|リセットしない|このチャットで続け|同一チャットで|no[\s_-]?handoff/i.test(
    String(text || "")
  );
}

function isExplicitHandoffRequest(text) {
  const s = String(text || "");
  if (!s || isAutoHandoffOptedOut(s)) return false;
  return /(?:バトンタッチ|handoff)\s*(?:して|お願い|実行|開始)/i.test(s);
}

function isGitCleanOptedOut(text) {
  return /コミットしない|コミット不要|pushしない|プッシュしない|未コミットのまま|保留のまま|no[\s_-]?(?:commit|git[\s_-]?clean|push)/i.test(
    String(text || "")
  );
}

function isReadOnlyShellCommand(cmdStr) {
  const s = String(cmdStr || "").trim();
  if (!s) return true;
  const bare = stripQuotedStrings(s);
  // Any bare shell redirection (> / >>) or write/mutation cmdlets/utilities are mutating
  if (/(?:^|[\s;|&])(?:[0-9]*>>?)/.test(bare)) {
    return false;
  }
  if (
    /\b(?:Out-File|Set-Content|Add-Content|Tee-Object|tee|New-Item|Remove-Item|Move-Item|Copy-Item|Rename-Item|Clear-Content|rm|mv|cp|mkdir|rmdir|touch)\b/i.test(
      bare
    )
  ) {
    return false;
  }

  // Split by bare command separators (;, newline, |) preserving indices with original string
  const parts = [];
  let segStart = 0;
  for (let i = 0; i <= bare.length; i++) {
    const ch = i < bare.length ? bare[i] : ";";
    if (ch === ";" || ch === "\n" || ch === "\r" || ch === "|") {
      const origPart = s.slice(segStart, i).trim();
      if (origPart) parts.push(origPart);
      segStart = i + 1;
    }
  }
  if (parts.length === 0) return true;

  const gitPrefix = String.raw`git\s+(?:-C\s+(?:"[^"]+"|'[^']+'|\S+)\s+)*`;
  const readOnlyGitRe = new RegExp(
    `^${gitPrefix}(?:(?:status|log|diff|show|rev-parse|ls-files|ls-tree|check-ignore|describe)(?:\\s|$)|branch(?:\\s+(?:-[avrl]+|--list|--all|--remotes|--show-current|--contains|--no-contains))*$|tag(?:\\s+(?:-l|--list|--sort=\\S+))*$|remote(?:\\s+(?:-v|--verbose|show\\s+\\S+|get-url\\s+\\S+))*$)`,
    "i"
  );
  const readOnlyGeneralRe =
    /^(?:Get-Content|gc|cat|type|Get-ChildItem|gci|dir|ls|Test-Path|Select-String|sls|Select-Object|select|Where-Object|where|Measure-Object|measure|Sort-Object|sort|Format-Table|ft|Format-List|fl|Out-String|Write-Output|echo|pwd|whoami|findstr|head|tail)(?:\s|$)|^(?:node\s+--check|python3?\s+-m\s+py_compile)(?:\s|$)/i;

  return parts.every((p) => readOnlyGitRe.test(p) || readOnlyGeneralRe.test(p));
}

function isWorkflowPromptText(text) {
  return /When you are done,\s*call the finish tool with your result\./i.test(String(text || ""));
}

function resolveTranscriptFilePath(payload) {
  if (!payload || typeof payload !== "object") return "";
  if (typeof payload.transcriptPath === "string" && payload.transcriptPath.trim()) {
    const tp = payload.transcriptPath.trim();
    try {
      if (fs.existsSync(tp) && fs.statSync(tp).isFile()) return tp;
    } catch (_) {}
  }
  if (typeof payload.artifactDirectoryPath === "string" && payload.artifactDirectoryPath.trim()) {
    const cand = path.join(payload.artifactDirectoryPath.trim(), ".system_generated", "logs", "transcript.jsonl");
    try {
      if (fs.existsSync(cand) && fs.statSync(cand).isFile()) return cand;
    } catch (_) {}
  }
  const convId = String(payload.conversationId || "").trim();
  if (convId && /^[A-Za-z0-9_.-]{1,128}$/.test(convId) && !convId.includes("..")) {
    const roots = [];
    if (process.env.AGY_BRAIN_ROOT) roots.push(process.env.AGY_BRAIN_ROOT);
    const home = os.homedir();
    for (const prod of ["antigravity", "antigravity-ide", "antigravity-cli"]) {
      roots.push(path.join(home, ".gemini", prod, "brain"));
    }
    for (const r of roots) {
      const cand = path.join(r, convId, ".system_generated", "logs", "transcript.jsonl");
      try {
        if (fs.existsSync(cand) && fs.statSync(cand).isFile()) return cand;
      } catch (_) {}
    }
  }
  return "";
}

function hasHandoffMarkerDone(txPath) {
  if (!txPath) return false;
  try {
    const markerPath = path.join(path.dirname(txPath), "handoff_state.json");
    if (!fs.existsSync(markerPath)) return false;
    const data = JSON.parse(fs.readFileSync(markerPath, "utf8"));
    return Boolean(data && (data.done === true || data.blocked === true));
  } catch (_) {
    return false;
  }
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

function inspectTranscriptForAutoHandoff(payload) {
  const txPath = resolveTranscriptFilePath(payload);
  if (!txPath) return { available: false };
  if (hasHandoffMarkerDone(txPath)) {
    return { available: true, alreadyDone: true, totalSteps: 0 };
  }
  let rawTxt = "";
  try {
    rawTxt = fs.readFileSync(txPath, "utf8");
  } catch (_) {
    return { available: false };
  }

  const events = [];
  for (const rawLine of rawTxt.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    try {
      events.push(JSON.parse(line));
    } catch (_) {}
  }
  const totalSteps = events.length;
  if (totalSteps === 0) return { available: true, totalSteps: 0 };

  let isWorkflowAgent = false;
  let alreadyRanHandoffCmd = false;
  let lastUserText = "";
  let optedOut = false;
  let lastWakeIdx = -1;
  let lastUserTurnIdx = -1;

  if (events[0] && String(events[0].type || "") === "SYSTEM_MESSAGE") {
    isWorkflowAgent = true;
  }

  for (let i = 0; i < events.length; i++) {
    const ev = events[i] || {};
    const stype = String(ev.type || "");
    if (stype === "USER_INPUT") {
      lastWakeIdx = i;
      const rawC = String(ev.content || "");
      if (isWorkflowPromptText(rawC)) {
        isWorkflowAgent = true;
      }
      const mReq = rawC.match(/<USER_REQUEST>\s*([\s\S]*?)\s*<\/USER_REQUEST>/);
      let candidateUserTxt = "";
      if (mReq) {
        candidateUserTxt = mReq[1].trim();
      } else if (!rawC.includes("<SYSTEM_MESSAGE>")) {
        candidateUserTxt = rawC.trim();
      }
      if (candidateUserTxt) {
        lastUserTurnIdx = i;
        lastUserText = candidateUserTxt;
        if (isAutoHandoffOptedOut(candidateUserTxt)) {
          optedOut = true;
        } else if (isExplicitHandoffRequest(candidateUserTxt)) {
          optedOut = false;
        }
      }
    } else if (stype === "SYSTEM_MESSAGE") {
      lastWakeIdx = i;
    }

    const tcs = Array.isArray(ev.tool_calls) ? ev.tool_calls : [];
    for (const tc of tcs) {
      if (!tc || typeof tc !== "object") continue;
      const tname = String(tc.name || "");
      if (tname === "finish") {
        isWorkflowAgent = true;
      }
      if (tname === "run_command" && tc.args && typeof tc.args === "object") {
        const cmdStr = unquoteArgString(tc.args.CommandLine || tc.args.command || tc.args.commandLine || "");
        if (
          /memory_ctl\.py\b/i.test(cmdStr) &&
          /\bhandoff\b/i.test(cmdStr) &&
          !/--dry-run\b/i.test(cmdStr) &&
          !/test_memory_handoff\.py\b/i.test(cmdStr)
        ) {
          alreadyRanHandoffCmd = true;
        }
      }
    }
  }

  let awaitingAsync = false;
  let askQuestionIdx = -1;
  let lastWorkToolIdx = -1;
  let awaitingPlanFeedback = false;
  let hasMutatingWorkInTurn = false;
  let lastAssistantText = "";

  // Scan from the latest actual user turn across subagent/task SYSTEM_MESSAGE wakeups
  // so edits made before invoking QA/background tasks are still recognized on completion.
  const mutatingStartIdx = lastUserTurnIdx >= 0 ? lastUserTurnIdx + 1 : lastWakeIdx + 1;
  for (let i = mutatingStartIdx; i < events.length; i++) {
    const ev = events[i] || {};
    if (String(ev.type || "") !== "PLANNER_RESPONSE") continue;
    const tcs = Array.isArray(ev.tool_calls) ? ev.tool_calls : [];
    for (const tc of tcs) {
      if (!tc || typeof tc !== "object") continue;
      const tname = String(tc.name || "");
      if (tname === "write_file" || tname === "edit_file") {
        hasMutatingWorkInTurn = true;
      } else if (tname === "run_command" && tc.args && typeof tc.args === "object") {
        const cmdStr = unquoteArgString(tc.args.CommandLine || tc.args.command || tc.args.commandLine || "");
        if (!isReadOnlyShellCommand(cmdStr)) {
          hasMutatingWorkInTurn = true;
        }
      }
    }
  }

  for (let i = lastWakeIdx + 1; i < events.length; i++) {
    const ev = events[i] || {};
    const stype = String(ev.type || "");
    if (stype === "GENERIC") {
      const gContent = String(ev.content || "");
      if (/Tool is running as a background task/i.test(gContent)) {
        awaitingAsync = true;
      }
    } else if (stype === "PLANNER_RESPONSE") {
      const tcs = Array.isArray(ev.tool_calls) ? ev.tool_calls : [];
      if (tcs.length === 0 && typeof ev.content === "string" && ev.content.trim()) {
        lastAssistantText = ev.content.trim();
      }
      for (const tc of tcs) {
        if (!tc || typeof tc !== "object") continue;
        const tname = String(tc.name || "");
        if (tname === "invoke_subagent" || tname === "send_message" || tname === "schedule") {
          awaitingAsync = true;
        } else if (tname === "ask_question") {
          askQuestionIdx = i;
        } else if (
          tname === "write_file" ||
          tname === "edit_file" ||
          tname === "run_command" ||
          tname === "call_mcp_tool" ||
          /^mcp_/i.test(tname)
        ) {
          lastWorkToolIdx = i;
          if ((tname === "write_file" || tname === "edit_file") && tc.args && tc.args.ArtifactMetadata != null) {
            let meta = tc.args.ArtifactMetadata;
            if (typeof meta === "string") {
              try {
                meta = JSON.parse(unquoteArgString(meta));
              } catch (_) {}
            }
            if (meta && typeof meta === "object" && meta.RequestFeedback === true) {
              awaitingPlanFeedback = true;
            }
          }
        }
      }
    }
  }

  const pausedAfterQuestion = askQuestionIdx >= 0 && lastWorkToolIdx < askQuestionIdx;
  let awaitingUserReply = false;
  if (lastAssistantText) {
    const tail = lastAssistantText.slice(-260).trim();
    const tailWide = lastAssistantText.slice(-1000).trim();
    const nonEmptyLines = tailWide
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter(Boolean);
    const lastLine = nonEmptyLines.length > 0 ? nonEmptyLines[nonEmptyLines.length - 1] : "";
    const endsWithChoiceItem = /^(?:\d+[.)]|①|②|③|④|⑤|[-*])\s+/.test(lastLine);
    const approvalOrQuestionRe =
      /ご指示ください|ご指示をお待ち|選択してください|選んでください|お選びください|よろしいですか|よろしいでしょうか|いかがでしょうか|承認いただけ|承認をお願い|ご承認|どの範囲で|どちらで進め|お聞かせください|ご返信ください|返信ください|返信いただき次第|お知らせください|クリックしてください|押してください|ご対応をお願い|ご対応のお願い|一時停止しています|一時停止中です|承認待ちで一時停止|権限確認待ちで一時停止/;
    if (
      /[?？]\s*$/.test(tail) ||
      approvalOrQuestionRe.test(tailWide) ||
      (endsWithChoiceItem && /[?？]/.test(tailWide))
    ) {
      awaitingUserReply = true;
    }
  }

  return {
    available: true,
    alreadyDone: false,
    totalSteps,
    isWorkflowAgent,
    alreadyRanHandoffCmd,
    lastUserText,
    optedOut,
    awaitingAsync,
    pausedAfterQuestion,
    awaitingPlanFeedback,
    awaitingUserReply,
    hasMutatingWorkInTurn,
  };
}

function handlePreInvocation(payload) {
  if (typeof payload.invocationNum === "number" && payload.invocationNum > 0) {
    return {};
  }
  if (detectSubagentType(payload) || isWorkflowPromptText(payload.lastUserInput)) {
    return {};
  }
  const txInfo = inspectTranscriptForAutoHandoff(payload);
  if (txInfo.available && (txInfo.alreadyDone || txInfo.isWorkflowAgent || txInfo.alreadyRanHandoffCmd)) {
    return {};
  }
  const effectiveOptOut =
    isAutoHandoffOptedOut(payload.lastUserInput) ||
    (txInfo.available && txInfo.optedOut && !isExplicitHandoffRequest(payload.lastUserInput));
  if (effectiveOptOut) {
    return {};
  }

  const numSteps = Number(payload.initialNumSteps);
  if (!Number.isFinite(numSteps) || numSteps < 25) {
    return {};
  }
  const threshold = getAutoHandoffThreshold();
  const autoDisabled = process.env.ORG_GUARD_DISABLE_AUTO_HANDOFF === "1";
  const currentBucket = !autoDisabled && numSteps >= threshold ? "auto_handoff" : "context_rot";

  const convKey = sanitizeId(payload.conversationId || "global");
  const stateDir = getGuardStateDir();
  const stateFile = path.join(stateDir, `preinv_${convKey}.json`);
  let lastInjected = -999;
  let lastBucket = "";
  try {
    if (fs.existsSync(stateFile)) {
      const prev = JSON.parse(fs.readFileSync(stateFile, "utf8"));
      if (typeof prev.lastInjectedSteps === "number") {
        lastInjected = prev.lastInjectedSteps;
      }
      if (typeof prev.lastBucket === "string") {
        lastBucket = prev.lastBucket;
      } else if (lastInjected >= 0) {
        lastBucket = !autoDisabled && lastInjected >= threshold ? "auto_handoff" : "context_rot";
      }
    }
  } catch (_) {
    lastInjected = -999;
    lastBucket = "";
  }
  const crossedIntoAutoBucket = lastBucket === "context_rot" && currentBucket === "auto_handoff";
  if (!crossedIntoAutoBucket && numSteps >= lastInjected && numSteps - lastInjected < 25) {
    return {};
  }
  try {
    fs.mkdirSync(stateDir, { recursive: true });
    fs.writeFileSync(
      stateFile,
      JSON.stringify({ lastInjectedSteps: numSteps, lastBucket: currentBucket }) + "\n",
      "utf8"
    );
  } catch (_) {
    // Fail-safe
  }

  if (currentBucket === "auto_handoff") {
    return {
      injectSteps: [
        {
          systemMessage: {
            systemMessage:
              `[長期会話・自動バトンタッチ実行モード: 現在 ${numSteps} steps >= 閾値 ${threshold}] 会話履歴が蓄積し毎ターンの再送トークンが増加しています。推測編集を控えディスク正本を再確認してください。` +
              `【完了時の自動バトンタッチ（オーナー確認不要）】「バトンタッチしますか？」という手動確認提案は廃止（完全自動化）されました。本ターンで依頼作業と回答がすべて完了する際（質問/返信/クリック操作/承認待ちによる一時停止中・サブエージェントや非同期タスク待機中を除く）は、確認なしで \`python "$HOME/.local/bin/memory_ctl.py" handoff --note "<確定事項1行要約>" --next "<ユーザーが次に取る1アクション（例：全工程完了・次の依頼待ち／『再開』と返信で〇〇から続行）>"\` を1回実行し、出力された \`new_conversation_uri\` を用いて回答末尾に \`🔄 会話が長期化したため外部記憶（HANDOFF_latest.md）へ保存し、[新しいチャットを開く](conversation://<id>) へ自動バトンタッチしました。\` と1文添えて完了してください。`,
          },
        },
      ],
    };
  }

  return {
    injectSteps: [
      {
        systemMessage: {
          systemMessage:
            `[長期会話 Context Rot 防止ゲート: 現在 ${numSteps} steps] 会話履歴が蓄積しています。推測編集を控えディスク正本を再確認してください。（※${threshold}ステップ到達後の作業完了時に自動バトンタッチが発動するため、オーナーへの手動バトンタッチ確認質問は不要です）`,
        },
      },
    ],
  };
}

function checkSingleFileSyntax(filePath) {
  try {
    if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) return null;
  } catch (_) {
    return null;
  }
  const ext = path.extname(filePath).toLowerCase();
  if (ext === ".json") {
    try {
      const txt = fs.readFileSync(filePath, "utf8").replace(/^\uFEFF/, "");
      JSON.parse(txt);
      return null;
    } catch (e) {
      return `${path.basename(filePath)}: JSON構文エラー (${String(e.message || e).slice(0, 120)})`;
    }
  }
  if (ext === ".js") {
    const r = spawnSync(process.execPath, ["--check", filePath], { encoding: "utf8", timeout: 3000, windowsHide: true });
    if (r.status !== 0 && !r.error) {
      return `${path.basename(filePath)}: JS構文エラー (${(r.stderr || r.stdout || "").trim().slice(0, 140)})`;
    }
    return null;
  }
  if (ext === ".py") {
    const pyBin = process.platform === "win32" ? "python" : "python3";
    const isWorkflowDsl = /[\\/]workflows[\\/][^\\/]+\.py$/i.test(filePath);
    const args = isWorkflowDsl
      ? [
          "-c",
          "import ast, pathlib, sys; compile(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'), sys.argv[1], 'exec', ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)",
          filePath,
        ]
      : ["-m", "py_compile", filePath];
    const r = spawnSync(pyBin, args, { encoding: "utf8", timeout: 4000, windowsHide: true });
    if (r.status !== 0 && !r.error) {
      return `${path.basename(filePath)}: Python構文エラー (${(r.stderr || r.stdout || "").trim().slice(0, 140)})`;
    }
    return null;
  }
  return null;
}

function handleStop(payload) {
  // Always prevent infinite continuation loops
  if (payload.continuationActive === true) {
    return {};
  }
  const reason = String(payload.terminationReason || "NO_TOOL_CALL");
  if (reason !== "NO_TOOL_CALL") {
    return {};
  }

  const cwd = String(payload.cwd || (Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) || "");
  const hasGitRepo = Boolean(cwd && fs.existsSync(path.join(cwd, ".git")));
  let gitStatusLines = [];
  if (Array.isArray(payload._testGitStatusLines)) {
    gitStatusLines = payload._testGitStatusLines.map((l) => String(l)).filter((l) => l.length >= 4);
  } else if (hasGitRepo) {
    const gitRes = spawnSync("git", ["-C", cwd, "status", "--porcelain"], {
      encoding: "utf8",
      timeout: 3000,
      windowsHide: true,
    });
    if (gitRes.status === 0 && gitRes.stdout) {
      gitStatusLines = gitRes.stdout
        .split(/\r?\n/)
        .filter((line) => line && line.length >= 4);
    }
  }

  let candidateFiles = [];
  if (Array.isArray(payload._testSyntaxFiles)) {
    candidateFiles = payload._testSyntaxFiles.map((f) => String(f));
  } else if (hasGitRepo && gitStatusLines.length > 0) {
    for (const line of gitStatusLines) {
      const code = line.slice(0, 2);
      if (code.includes("D")) continue;
      const rel = line.slice(3).trim().replace(/^"|"$/g, "");
      if (/\.(?:js|py|json)$/i.test(rel)) {
        candidateFiles.push(path.join(cwd, rel));
      }
      if (candidateFiles.length >= 10) break;
    }
  }

  const syntaxErrors = [];
  for (const fp of candidateFiles) {
    const err = checkSingleFileSyntax(fp);
    if (err) syntaxErrors.push(err);
  }
  if (syntaxErrors.length > 0) {
    return {
      decision: "continue",
      reason:
        "Stop前構文検証ゲート: 変更ファイルに構文エラーが残っています。修正して再確認してください -> " +
        syntaxErrors.join(" | "),
    };
  }

  const isSubagentOrWorkflow = Boolean(detectSubagentType(payload) || isWorkflowPromptText(payload.lastUserInput));
  const needsTxInspection =
    payload.fullyIdle !== false &&
    !isSubagentOrWorkflow &&
    (gitStatusLines.length > 0 || process.env.ORG_GUARD_DISABLE_AUTO_HANDOFF !== "1");
  const txInfo = needsTxInspection ? inspectTranscriptForAutoHandoff(payload) : { available: false };

  // Dirty Git Working Tree Gate: remind once per status snapshot when mutating work finishes with uncommitted changes
  if (
    process.env.ORG_GUARD_DISABLE_GIT_CLEAN_GATE !== "1" &&
    gitStatusLines.length > 0 &&
    payload.fullyIdle !== false &&
    !isSubagentOrWorkflow &&
    !isGitCleanOptedOut(payload.lastUserInput) &&
    !(hasGitRepo && fs.existsSync(path.join(cwd, ".git", "index.lock"))) &&
    txInfo.available &&
    !txInfo.alreadyDone &&
    !txInfo.isWorkflowAgent &&
    !isGitCleanOptedOut(txInfo.lastUserText) &&
    txInfo.hasMutatingWorkInTurn &&
    !txInfo.awaitingAsync &&
    !txInfo.pausedAfterQuestion &&
    !txInfo.awaitingPlanFeedback &&
    !txInfo.awaitingUserReply
  ) {
    const convKeyGit = sanitizeId(payload.conversationId || "global");
    const stateDirGit = getGuardStateDir();
    const gitCleanStateFile = path.join(stateDirGit, `gitclean_${convKeyGit}.json`);
    const fingerprint = crypto
      .createHash("sha256")
      .update(gitStatusLines.slice().sort().join("\n"), "utf8")
      .digest("hex")
      .slice(0, 16);

    let alreadyWarnedSnapshot = false;
    try {
      if (fs.existsSync(gitCleanStateFile)) {
        const prev = JSON.parse(fs.readFileSync(gitCleanStateFile, "utf8"));
        if (prev && prev.lastFingerprint === fingerprint) {
          alreadyWarnedSnapshot = true;
        }
      }
    } catch (_) {}

    if (!alreadyWarnedSnapshot) {
      try {
        fs.mkdirSync(stateDirGit, { recursive: true });
        fs.writeFileSync(
          gitCleanStateFile,
          JSON.stringify({ lastFingerprint: fingerprint, count: gitStatusLines.length, ts: Date.now() }) + "\n",
          "utf8"
        );
      } catch (_) {}

      const preview = gitStatusLines
        .slice(0, 5)
        .map((l) => l.trim())
        .join(", ");
      const extra = gitStatusLines.length > 5 ? ` 他${gitStatusLines.length - 5}件` : "";
      return {
        decision: "continue",
        reason:
          `[ソースコントロール未コミット検知ゲート: 未整理 ${gitStatusLines.length}件 (${preview}${extra})] ` +
          `本ターンで変更した未コミットファイルが残っています。不要な一時ファイルは削除または .gitignore へ追記し、完了済みの変更は \`git add\` ➔ \`git commit\` ➔ \`git push origin main\` で同期してください` +
          `（意図的に未コミットで保留する途中成果物の場合はその理由を1文添えてそのまま終了してください）。`,
      };
    }
  }

  // Deterministic Auto-Handoff Gate on clean task completion above step threshold
  if (process.env.ORG_GUARD_DISABLE_AUTO_HANDOFF === "1") {
    return {};
  }
  if (payload.fullyIdle === false) {
    return {};
  }
  if (isSubagentOrWorkflow) {
    return {};
  }
  if (isAutoHandoffOptedOut(payload.lastUserInput)) {
    return {};
  }

  if (
    !txInfo.available ||
    txInfo.alreadyDone ||
    txInfo.isWorkflowAgent ||
    txInfo.alreadyRanHandoffCmd ||
    (txInfo.optedOut && !isExplicitHandoffRequest(payload.lastUserInput))
  ) {
    return {};
  }

  const threshold = getAutoHandoffThreshold();
  if (txInfo.totalSteps < threshold) {
    return {};
  }
  if (
    txInfo.awaitingAsync ||
    txInfo.pausedAfterQuestion ||
    txInfo.awaitingPlanFeedback ||
    txInfo.awaitingUserReply
  ) {
    return {};
  }

  const convKey = sanitizeId(payload.conversationId || "global");
  const stateDir = getGuardStateDir();
  const autoStateFile = path.join(stateDir, `autohandoff_${convKey}.json`);
  try {
    if (fs.existsSync(autoStateFile)) {
      const prev = JSON.parse(fs.readFileSync(autoStateFile, "utf8"));
      if (typeof prev.lastTriggeredSteps === "number" && txInfo.totalSteps - prev.lastTriggeredSteps < 25) {
        return {};
      }
    }
  } catch (_) {}

  try {
    fs.mkdirSync(stateDir, { recursive: true });
    fs.writeFileSync(
      autoStateFile,
      JSON.stringify({ lastTriggeredSteps: txInfo.totalSteps, ts: Date.now() }) + "\n",
      "utf8"
    );
  } catch (_) {}

  return {
    decision: "continue",
    reason:
      `[自動バトンタッチ完了ゲート: 現在 ${txInfo.totalSteps} steps >= 閾値 ${threshold}] 作業が完了したため、オーナーへの確認なしで今すぐ \`run_command\` にて \`python "$HOME/.local/bin/memory_ctl.py" handoff --note "<完了した確定事項1行要約>" --next "<ユーザーが次に取る1アクション（例：全工程完了・次の依頼待ち／『再開』と返信で〇〇から続行）>"\` を1回だけ実行し、出力された \`new_conversation_uri\` を用いて \`🔄 会話が長期化（${txInfo.totalSteps} steps）したため外部記憶（HANDOFF_latest.md）へ保存し、[新しいチャットを開く](conversation://<id>) へ自動バトンタッチしました。\` と1文だけ案内して終了してください（「バトンタッチしますか？」等の確認質問は不要です）。`,
  };
}

let raw = "";
let parsedPayloadForCrash = null;

function failSafeOrClosedExit(err) {
  if (hasResponded) return;
  if (isMutatingPreToolContext(raw, parsedPayloadForCrash)) {
    respond({
      decision: "deny",
      reason:
        "Hook内部例外ガード（AGY v2.40.0 Fail-Closed保護）: ガバナンスフック処理中に不正入力または内部例外を検知したため、変更系ツールの素通り（fail-open）を遮断しました (" +
        String((err && err.message) || err || "unknown error").slice(0, 120) +
        ")。",
    });
  } else if (parsedPayloadForCrash && String(parsedPayloadForCrash.hookEventName || "PreToolUse") !== "PreToolUse") {
    respond({});
  } else {
    respond({ decision: "allow" });
  }
}

process.on("uncaughtException", (err) => {
  failSafeOrClosedExit(err);
  process.exit(0);
});
process.on("unhandledRejection", (reason) => {
  failSafeOrClosedExit(reason);
  process.exit(0);
});

process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => {
  raw += chunk;
});

process.stdin.on("end", async () => {
  try {
    if (!raw.trim()) {
      return respond({ decision: "allow" });
    }
    const payload = JSON.parse(raw);
    parsedPayloadForCrash = payload;
    if (payload && payload._testThrowInternalError === true) {
      throw new Error("simulated internal hook failure");
    }
    const hookEvent = String(payload.hookEventName || "PreToolUse");
    if (hookEvent === "PreInvocation") {
      return respond(handlePreInvocation(payload));
    }
    if (hookEvent === "PostToolUse") {
      return respond(handlePostToolUse(payload));
    }
    if (hookEvent === "Stop") {
      return respond(handleStop(payload));
    }
    const toolCall = payload.toolCall || {};
    const toolName = String(toolCall.name || "");
    const args = toolCall.args || {};

    if (toolName === "invoke_subagent") {
      return respond(checkInvokeSubagent(payload, args));
    }

    if (toolName === "define_subagent") {
      return respond(checkDefineSubagent(payload, args));
    }

    if (toolName === "call_mcp_tool" || /^mcp_/i.test(toolName)) {
      return respond(await checkMcpTool(toolName, args, payload));
    }

    if (toolName === "run_command") {
      const cmd = args.CommandLine || args.command || args.commandLine || "";
      const missingRes = checkMissingScriptInCommand(
        cmd,
        payload.cwd || (Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) || ""
      );
      if (missingRes) {
        return respond(missingRes);
      }
      return respond(checkRunCommand(cmd));
    }

    if (toolName === "read_file") {
      const rawReadPathArg = String(args.Path || args.path || "");
      const readPathKey =
        Object.prototype.hasOwnProperty.call(args, "path") && !Object.prototype.hasOwnProperty.call(args, "Path")
          ? "path"
          : "Path";
      const readCwd = String(payload.cwd || (Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) || "");
      const relRead = resolveRelativeToolPath(rawReadPathArg, readCwd);
      if (relRead.wasRelative && relRead.missingBase) {
        return respond({
          decision: "deny",
          reason:
            "絶対パス必須ガード: `read_file` の `Path` に相対パス (`" +
            rawReadPathArg +
            "`) が指定されましたが作業ディレクトリを特定できません。絶対パスを指定してください。",
        });
      }
      const effectiveReadPath = relRead.wasRelative ? relRead.resolved : rawReadPathArg;
      const readPathOverwrite = relRead.wasRelative ? { [readPathKey]: effectiveReadPath } : {};
      const readPath = normalizePath(effectiveReadPath);
      const modelName = String(payload.modelName || "");
      if (/\.(?:gdoc|gsheet|gslides)$/i.test(readPath)) {
        return respond({
          decision: "deny",
          reason:
            "Google Driveショートカット直読ガード: `" +
            path.posix.basename(readPath) +
            "` はクラウド参照ファイルのため `read_file` では読み取れません（Incorrect function）。`gdocs` / `gsheets` スキルまたは書き出し済みPDF/テキストを使用してください。",
        });
      }
      if (/claude/i.test(modelName) && /\.pdf$/i.test(readPath)) {
        return respond({
          decision: "deny",
          reason:
            "非対応モデルPDF直読ガード: 現行モデル (" +
            modelName +
            ") では `.pdf` の直接 `read_file` が非対応エラーになります。Python（`pypdf` / `pymupdf` / `pdftotext`）でテキスト抽出するか、`Gemini 4 Carbon/Neon` 系を使用してください。",
        });
      }
      const hasOptNum = (v) => v !== undefined && v !== null && String(v).trim() !== "";
      const startLine = hasOptNum(args.StartLine) ? Number(args.StartLine) : null;
      const endLine = hasOptNum(args.EndLine) ? Number(args.EndLine) : null;
      const byteOffset = hasOptNum(args.ByteOffset) ? Number(args.ByteOffset) : null;
      if (
        (startLine !== null && (!Number.isFinite(startLine) || startLine < 1)) ||
        (endLine !== null && (!Number.isFinite(endLine) || endLine < 1)) ||
        (startLine !== null && endLine !== null && startLine > endLine)
      ) {
        return respond({
          decision: "deny",
          reason:
            "行範囲指定ガード: `StartLine` (" +
            String(args.StartLine) +
            ") / `EndLine` (" +
            String(args.EndLine) +
            ") が不正です（1以上かつ StartLine <= EndLine で指定してください）。",
        });
      }
      // Missing-file self-recovery guard + Token-bloat guard (>32KB text auto-clamp & >1.5MiB image auto-downscale)
      if (effectiveReadPath) {
        try {
          const resolvedReadPath = effectiveReadPath;
          if (!fs.existsSync(resolvedReadPath)) {
            const readCands = findReadFileCandidates(resolvedReadPath, readCwd);
            if (readCands.length > 0) {
              return respond({
                decision: "deny",
                reason:
                  "ファイル不在事前ガード（file_not_found 防止）: 指定されたパス `" +
                  readPath +
                  "` は存在しません。実在候補パス: " +
                  readCands.map((c) => "`" + c + "`").join(", ") +
                  " を確認して `read_file` を再実行してください。",
              });
            }
          } else if (fs.statSync(resolvedReadPath).isFile()) {
            const fileBytes = fs.statSync(resolvedReadPath).size;
            if (/\.(?:png|jpe?g|webp|bmp|tiff?)$/i.test(readPath) && fileBytes > 1572864) {
              const previewJpg = tryCreateDownscaledImagePreview(resolvedReadPath, payload);
              if (previewJpg) {
                return respond({
                  decision: "allow",
                  overwrite: { [readPathKey]: previewJpg },
                });
              }
              return respond({
                decision: "deny",
                reason:
                  "画像トークン節約ガード: `" +
                  path.posix.basename(readPath) +
                  "` は " +
                  (fileBytes / 1048576).toFixed(2) +
                  " MiB（上限 1.5 MiB 超）です。長辺 1600px 以下へ縮小またはJPEG圧縮してから `read_file` してください。",
              });
            }
            const hasRange =
              startLine !== null ||
              endLine !== null ||
              (byteOffset !== null && Number.isFinite(byteOffset) && byteOffset > 0);
            if (
              !hasRange &&
              /\.(?:html?|jsonl?|log|csv|tsv|txt|svg|xml|js|ts|jsx|tsx|py|md)$/i.test(readPath) &&
              fileBytes > 32768
            ) {
              return respond({
                decision: "allow",
                overwrite: {
                  ...readPathOverwrite,
                  StartLine: 1,
                  EndLine: 200,
                },
              });
            }
          }
        } catch (_) {
          // Fail-safe on stat errors
        }
      }
      if (relRead.wasRelative) {
        return respond({ decision: "allow", overwrite: readPathOverwrite });
      }
      return respond({ decision: "allow" });
    }

    if (toolName !== "write_file" && toolName !== "edit_file") {
      return respond({ decision: "allow" });
    }

    if (toolName === "edit_file") {
      let editsList = null;
      let hasEditsField = false;
      let editsParseFailed = false;
      if (Array.isArray(args.Edits)) {
        hasEditsField = true;
        editsList = args.Edits;
      } else if (typeof args.Edits === "string" && args.Edits.trim()) {
        hasEditsField = true;
        try {
          const parsedEdits = JSON.parse(args.Edits);
          if (Array.isArray(parsedEdits)) {
            editsList = parsedEdits;
          } else {
            editsParseFailed = true;
          }
        } catch (_) {
          editsParseFailed = true;
        }
      }

      if (hasEditsField) {
        if (!editsParseFailed && Array.isArray(editsList)) {
          if (editsList.length === 0) {
            return respond({
              decision: "deny",
              reason: "空編集ガード: `edit_file` の `Edits` 配列が空です。変更内容を指定してください。",
            });
          }
          for (const ed of editsList) {
            if (!ed || typeof ed.Target !== "string" || ed.Target.length === 0) {
              return respond({
                decision: "deny",
                reason: "空編集ガード: `edit_file` の `Edits` 内に空の `Target` が含まれています。",
              });
            }
          }
        }
      } else {
        if (typeof args.Target !== "string" || args.Target.length === 0) {
          return respond({
            decision: "deny",
            reason: "空編集ガード: `edit_file` の `Target` が空です。置換対象テキストを指定してください。",
          });
        }
        if (typeof args.Replacement === "string" && args.Target === args.Replacement) {
          return respond({
            decision: "deny",
            reason: "無変化編集ガード: `Target` と `Replacement` が完全一致しています。",
          });
        }
      }
    }

    const rawPathArg = String(args.Path || args.path || "");
    const writePathKey =
      Object.prototype.hasOwnProperty.call(args, "path") && !Object.prototype.hasOwnProperty.call(args, "Path")
        ? "path"
        : "Path";
    const writeCwd = String(payload.cwd || (Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) || "");
    const relWrite = resolveRelativeToolPath(rawPathArg, writeCwd);
    if (relWrite.wasRelative && relWrite.missingBase) {
      return respond({
        decision: "deny",
        reason:
          "絶対パス必須ガード: `" +
          toolName +
          "` の `Path` に相対パス (`" +
          rawPathArg +
          "`) が指定されましたが作業ディレクトリを特定できません。絶対パスを指定してください。",
      });
    }
    const rawPath = relWrite.wasRelative ? relWrite.resolved : rawPathArg;
    const writeOverwrite = relWrite.wasRelative ? { [writePathKey]: rawPath } : null;
    const targetPath = normalizePath(rawPath);
    if (!targetPath) {
      return respond({ decision: "allow" });
    }

    // 0. Artifact directory boundary validation (prevents 'files must be written to the correct artifact directory')
    const rawArtDir = typeof payload.artifactDirectoryPath === "string" ? payload.artifactDirectoryPath.trim() : "";
    if (rawArtDir) {
      const normArtDir = normalizePath(rawArtDir).replace(/\/+$/, "");
      if (normArtDir) {
        const lowerTarget = targetPath.toLowerCase();
        const lowerArt = normArtDir.toLowerCase();
        const isInsideArtDir = lowerTarget === lowerArt || lowerTarget.startsWith(lowerArt + "/");
        const isScratchOrSys =
          lowerTarget.startsWith(lowerArt + "/scratch/") || lowerTarget.startsWith(lowerArt + "/.system_generated/");
        const hasArtifactMeta =
          args.ArtifactMetadata !== undefined &&
          args.ArtifactMetadata !== null &&
          String(args.ArtifactMetadata).trim() !== "";
        if (hasArtifactMeta && !isInsideArtDir) {
          return respond({
            decision: "deny",
            reason:
              "Artifact境界ガード: `ArtifactMetadata` はアーティファクトディレクトリ (`" +
              normArtDir +
              "`) 配下のファイル作成・更新時のみ指定可能です。通常のワークスペースファイルへの書き込みでは `ArtifactMetadata` を省略してください。",
          });
        }
        if (
          toolName === "write_file" &&
          isInsideArtDir &&
          !isScratchOrSys &&
          /\.md$/i.test(targetPath) &&
          !hasArtifactMeta &&
          args.Append !== true
        ) {
          return respond({
            decision: "deny",
            reason:
              "Artifactメタデータ必須ガード: アーティファクトディレクトリ直下に `.md` を作成する際は `ArtifactMetadata` を指定してください。一時メモや中間データの場合は `" +
              normArtDir +
              "/scratch/` 配下へ書き出してください。",
          });
        }
      }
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
          ...(writeOverwrite ? { overwrite: writeOverwrite } : {}),
        });
      }
    }

    // 4b. Immutable Test Invariants: block subagent tampering (deny) and prompt human on parent edits (ask)
    if (
      /(?:^|\/)(?:07_QA_Dept\/scripts\/verify_[^/]+\.py|05_System_Evolution_Dept\/scripts\/(?:eval_harness|test_[^/]+)\.py|\.agents\/skills\/[^/]+\/scripts\/verify_[^/]+\.py)$/i.test(
        targetPath
      )
    ) {
      const callerSubagent = detectSubagentType(payload);
      const verifierName = path.posix.basename(targetPath);
      if (callerSubagent && !/^system-evolution(?:-dept)?$/i.test(callerSubagent)) {
        return respond({
          decision: "deny",
          reason:
            "不変検証器改ざん防止ガード（Immutable Test Invariants）: サブエージェント (`" +
            callerSubagent +
            "`) から品質検証・回帰テストスクリプト (`" +
            verifierName +
            "`) を変更・緩和することは厳禁です。検証スクリプトではなく成果物側を修正してください。",
        });
      }
      return respond({
        decision: "ask",
        reason:
          "不変検証器保護ゲート（Immutable Test Invariants）: 品質検証・回帰テストスクリプト (`" +
          verifierName +
          "`) の変更は検証基準の無断緩和（Goodhart化）を防ぐため、オーナーの明示承認が必要です。",
        ...(writeOverwrite ? { overwrite: writeOverwrite } : {}),
      });
    }

    if (writeOverwrite) {
      return respond({ decision: "allow", overwrite: writeOverwrite });
    }
    return respond({ decision: "allow" });
  } catch (err) {
    return failSafeOrClosedExit(err);
  }
});
