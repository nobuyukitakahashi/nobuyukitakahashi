"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const { normalizePath, stripQuotedStrings } = require("./shared");

function checkRunCommand(rawCmd) {
  const cmd = String(rawCmd || "");
  if (!cmd.trim()) {
    return { decision: "allow" };
  }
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
        "PowerShell 5.1構文ガード: 裸の `&&` / `||` は Windows PowerShell 5.1 で構文エラーになります。FIX: `cmd1; if ($LASTEXITCODE -eq 0) { cmd2 }`（または `;` 区切り）を使用してください。",
    };
  }

  // 5b. Block shell redirection (> / >> / Out-File) writing directly into code/doc files (UTF-16/SJIS corruption risk)
  const codeDocExt = /\.(?:md|json|py|js|ts|jsx|tsx|ps1|sh|html|css|yml|yaml|xml|svg)$/i;
  const redirOpRe = /(?:^|[\s;|&])(?:1?>>?)/g;
  let m;
  while ((m = redirOpRe.exec(bare)) !== null) {
    const pos = m.index + m[0].length;
    const rest = cmd.slice(pos).replace(/^\s+/, "");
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
        "Windows未導入コマンドガード: このWindows環境には `rg` (ripgrep) が導入されていません。FIX: `Select-String -Path <path> -Pattern \"<pat>\"` または `git grep \"<pat>\"` を使用してください。",
    };
  }

  // 5d. Block unbounded `Get-ChildItem -Recurse` (without -Depth) on workspace root or cloud/home root directories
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
          ti++;
        } else if (tok.startsWith("-")) {
          continue;
        } else {
          pathArgs.push(tok);
        }
      }

      let isUnsafe = pathArgs.length === 0;
      for (const pa of pathArgs) {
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
            "仮想FSハング防止ガード: Google Drive / OneDrive / ルート直下での `-Depth` 指定なし `Get-ChildItem -Recurse`（`-r` / `dir` / `ls` 含む）はタイムアウトの原因になります。FIX: `Get-ChildItem -LiteralPath \"<対象サブフォルダ>\" -Depth 2 -File` または `git ls-files \"<path>\"` を使用してください。",
        };
      }
    }
  }

  // 5f. Block unbounded `Get-Content` / `gc` / `cat` / `type` dumping >32KB text files into stdout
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
      } catch (_) {}
    }
  }

  // 5e. Block fragile inline code invocations in Windows PowerShell 5.1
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
          " が検出されました。FIX（そのまま貼り付け可）: `@'\\nimport json, sys\\n# code here\\n'@ | python -`（単一引用ヒアストリング標準入力渡し）、またはサイズ/BOM/構文確認は `python 07_QA_Dept/scripts/verify_org.py --inspect-files <path>` を使用してください。",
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
          " が検出されました。FIX: `@'\\n...\\n'@ | node -`（単一引用ヒアストリング標準入力渡し）または `.js` スクリプト実行を使用してください。",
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

  // 5g. Block known invalid gwscli flags
  if (/\bgwscli\s+tasks\s+complete_task\b/i.test(cmd) && /(?:^|\s)--taskListId(?:=|\s|$)/i.test(cmd)) {
    return {
      decision: "deny",
      reason:
        "gwscli無効フラグ防止ガード: `gwscli tasks complete_task` には `--taskListId` フラグは存在しません（`--taskId` のみ有効）。実行前に `gwscli tasks complete_task --schema` で定義を確認してください。",
    };
  }

  // 5h. Block interactive `gwscli auth setup` / `gwscli auth login`
  if (/\bgwscli\s+auth\s+(?:setup|login)\b/i.test(bare)) {
    return {
      decision: "deny",
      reason:
        "gwscli対話認証デッドロック防止ガード: `gwscli auth setup` / `login` はブラウザ同意が必要なためエージェントの `run_command` から実行できません。未認証時は `gwscli/references/gwscli-commands-and-setup.md` §3 の人間用手順を案内してください。",
    };
  }

  // 5i. Block After Effects synchronous JSX `renderQueue.render(`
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

module.exports = {
  checkRunCommand,
  findScriptCandidates,
  checkMissingScriptInCommand,
};
