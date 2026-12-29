"use strict";

const fs = require("fs");
const net = require("net");
const os = require("os");
const path = require("path");
const { normalizePath, getGuardStateDir, sanitizeId, unquoteArgString } = require("./shared");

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
      } catch (_) {}
    }
  }
  return "";
}

function isBuiltinBrowserSubagent(payload) {
  return detectSubagentType(payload) === "browser";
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

  const recentAll = entries.filter((e) => nowMs - e.ts <= 10000);
  if (recentAll.length >= 3) {
    return {
      decision: "deny",
      reason:
        "同時並列サブエージェント上限ガード（最大3並列）: 10秒以内に4本以上の並列起動を検知しました。429・ハング・トークン浪費を防ぐため、最大3並列（重量組版・実装は2並列または順次）に分割してください。",
    };
  }

  try {
    fs.mkdirSync(stateDir, { recursive: true });
    const tag = isClaude && isInherit ? "claude_inherit" : "normal";
    entries.push({ ts: nowMs, tag });
    const content = entries.slice(-20).map((e) => `${e.ts}\t${e.tag}`).join("\n") + "\n";
    fs.writeFileSync(stateFile, content, "utf8");
  } catch (_) {}

  return { decision: "allow" };
}

function checkDefineSubagent(payload, args) {
  const name = String(args.Name || args.name || "").trim();
  if (!name) {
    return { decision: "allow" };
  }
  const lower = name.toLowerCase();
  let existsOnDisk = false;
  const searchRoots = [path.resolve(__dirname, "..", "..", "..", "..")];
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
    } catch (_) {}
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

  let alreadyDefinedInConv = false;
  const rawConvId = String((payload && payload.conversationId) || "").trim();
  if (rawConvId && /^[A-Za-z0-9_.-]{1,128}$/.test(rawConvId)) {
    try {
      const regFile = path.join(getGuardStateDir(), `defined_agents_${sanitizeId(rawConvId)}.json`);
      if (fs.existsSync(regFile)) {
        const regList = JSON.parse(fs.readFileSync(regFile, "utf8"));
        if (Array.isArray(regList) && regList.includes(lower)) {
          alreadyDefinedInConv = true;
        }
      }
    } catch (_) {}
  }
  let txPath = "";
  if (typeof payload.transcriptPath === "string" && payload.transcriptPath.trim()) {
    txPath = payload.transcriptPath.trim();
  } else if (typeof payload.artifactDirectoryPath === "string" && payload.artifactDirectoryPath.trim()) {
    txPath = path.join(payload.artifactDirectoryPath.trim(), ".system_generated", "logs", "transcript.jsonl");
  } else if (payload.conversationId && /^[A-Za-z0-9_.-]{1,128}$/.test(String(payload.conversationId))) {
    const cid = String(payload.conversationId).trim();
    const roots = process.env.AGY_BRAIN_ROOT
      ? [process.env.AGY_BRAIN_ROOT]
      : ["antigravity", "antigravity-ide", "antigravity-cli"].map((p) => path.join(os.homedir(), ".gemini", p, "brain"));
    for (const r of roots) {
      const cand = path.join(r, cid, ".system_generated", "logs", "transcript.jsonl");
      if (fs.existsSync(cand)) {
        txPath = cand;
        break;
      }
    }
  }
  if (txPath && fs.existsSync(txPath)) {
    let rawLines = [];
    try {
      rawLines = fs.readFileSync(txPath, "utf8").split(/\r?\n/);
    } catch (_) {
      rawLines = [];
    }
    let pendingQueue = [];
    for (const rawLn of rawLines) {
      const ln = rawLn.trim();
      if (!ln) continue;
      let ev;
      try {
        ev = JSON.parse(ln);
      } catch (_) {
        continue;
      }
      if (!ev || typeof ev !== "object") continue;
      if (ev.type === "USER_INPUT") {
        pendingQueue = [];
      } else if (ev.type === "PLANNER_RESPONSE") {
        pendingQueue = [];
        if (Array.isArray(ev.tool_calls)) {
          for (const tc of ev.tool_calls) {
            if (!tc || typeof tc !== "object") {
              pendingQueue.push({ isTargetDefine: false });
              continue;
            }
            const tcName = String(tc.name || "");
            const tcArgs = tc.args && typeof tc.args === "object" ? tc.args : {};
            const rawDefName = unquoteArgString(tcArgs.Name || tcArgs.name || "");
            const normDefName = String(rawDefName || "").trim().toLowerCase();
            pendingQueue.push({
              isTargetDefine: tcName === "define_subagent" && normDefName === lower,
            });
          }
        }
      } else if (ev.type === "GENERIC" && pendingQueue.length > 0) {
        const matched = pendingQueue.shift();
        if (matched && matched.isTargetDefine) {
          const st = String(ev.status || "").trim().toUpperCase();
          const c = String(ev.content || "");
          if (
            st === "DONE" &&
            !/tool call denied by pre-tool hook|blocked by pre-tool hook|already exists|^Encountered error in (?:tool|step) execution/im.test(
              c
            )
          ) {
            alreadyDefinedInConv = true;
            break;
          }
        }
      }
    }
  }
  if (alreadyDefinedInConv) {
    return {
      decision: "deny",
      reason:
        "会話内サブエージェント重複定義ガード（already exists 防止）: `" +
        name +
        "` はこの会話内で既に `define_subagent` 定義済みです。再定義せず直接 `invoke_subagent(TypeName=\"" +
        name +
        "\", Role=\"<一意の役割名>\")` を呼び出すか、稼働中の既存サブエージェントへ `send_message` してください。",
    };
  }

  return { decision: "allow" };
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
    } catch (_) {}
  }
  return { active: false, stale: sawStale, port: lastPort };
}

async function checkMcpTool(toolName, args, payload) {
  const serverName = String(args.ServerName || args.serverName || "").trim();
  const subToolName = String(args.ToolName || args.toolName || "").trim();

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

function updateLoopDetectionState(payload, postToolName, errStr) {
  const rawConvId = String((payload && payload.conversationId) || "").trim();
  if (!rawConvId) return 0;
  const stateDir = getGuardStateDir();
  const loopFile = path.join(stateDir, `loop_${sanitizeId(rawConvId)}.json`);
  if (!errStr) {
    try {
      if (fs.existsSync(loopFile)) fs.unlinkSync(loopFile);
    } catch (_) {}
    return 0;
  }
  const nowMs =
    typeof payload._testNowMs === "number" && Number.isFinite(payload._testNowMs)
      ? payload._testNowMs
      : Date.now();
  const normErr = errStr
    .replace(/[0-9a-f]{8}-[0-9a-f-]{27}/gi, "<uuid>")
    .replace(/\d+/g, "#")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 140);
  const sig = `${postToolName || "unknown"}::${normErr}`;
  let count = 1;
  try {
    if (fs.existsSync(loopFile)) {
      const prev = JSON.parse(fs.readFileSync(loopFile, "utf8"));
      if (prev && prev.sig === sig && typeof prev.ts === "number" && nowMs - prev.ts >= 0 && nowMs - prev.ts <= 300000) {
        count = Number(prev.count || 1) + 1;
      }
    }
    fs.mkdirSync(stateDir, { recursive: true });
    fs.writeFileSync(loopFile, JSON.stringify({ sig, count, ts: nowMs }) + "\n", "utf8");
  } catch (_) {}
  return count;
}

function withLoopPrefix(guideText, loopCount) {
  if (loopCount >= 2) {
    return (
      `[Hook空転遮断ガード（同一エラー ${loopCount}回連続）] 同じ失敗が繰り返されています。直前と同一の引数・手法での再試行を即時禁止します。\n` +
      guideText
    );
  }
  return guideText;
}

const CACHED_SECRET_REGEXES = [
  [/([?&](?:code|state|token|key|api_key|secret|password|access_token|refresh_token)=)[^&\s"']+/gi, "$1[REDACTED]"],
  [/\b(AIza[0-9A-Za-z\-_]{20,}|ya29\.[0-9A-Za-z\-_]+|1\/\/[0-9A-Za-z\-_]+|sk-[0-9A-Za-z\-_]{16,}|gh[pousr]_[0-9A-Za-z]{20,}|xox[baprs]-[0-9A-Za-z\-]{16,})\b/g, "[REDACTED_TOKEN]"],
  [/\b(Bearer\s+)[A-Za-z0-9\-._~+/]{20,}=*/gi, "$1[REDACTED]"],
  [/\b((?:ELEVENLABS|GEMINI|GOOGLE|OPENAI|ANTHROPIC|KLING)_[A-Z0-9_]*(?:KEY|TOKEN|SECRET)\s*[:=]\s*)[^\s"';]+/gi, "$1[REDACTED]"],
];

function redactSecretsCached(text) {
  let out = String(text || "");
  if (!out) return "";
  for (const [re, repl] of CACHED_SECRET_REGEXES) {
    out = out.replace(re, repl);
  }
  return out;
}

function recordDefinedSubagentInState(payload, rawAgentName) {
  const rawConvId = String((payload && payload.conversationId) || "").trim();
  const norm = String(rawAgentName || "").trim().toLowerCase();
  if (!rawConvId || !norm || !/^[A-Za-z0-9_.-]{1,128}$/.test(rawConvId)) return;
  try {
    const stateDir = getGuardStateDir();
    const regFile = path.join(stateDir, `defined_agents_${sanitizeId(rawConvId)}.json`);
    let list = [];
    if (fs.existsSync(regFile)) {
      const parsed = JSON.parse(fs.readFileSync(regFile, "utf8"));
      if (Array.isArray(parsed)) list = parsed;
    }
    if (!list.includes(norm)) {
      list.push(norm);
      fs.mkdirSync(stateDir, { recursive: true });
      fs.writeFileSync(regFile, JSON.stringify(list.slice(-64)) + "\n", "utf8");
    }
  } catch (_) {}
}

function handlePostToolUse(payload) {
  const rawErrStr = String(payload.error || "");
  const errStr = rawErrStr ? redactSecretsCached(rawErrStr) : "";
  const postToolName = String((payload.toolCall && payload.toolCall.name) || "");
  const postArgs = (payload.toolCall && payload.toolCall.args) || {};
  if (!errStr) {
    updateLoopDetectionState(payload, postToolName, "");
    if (postToolName === "define_subagent") {
      recordDefinedSubagentInState(payload, postArgs.Name || postArgs.name || "");
    }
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
  const loopCount = updateLoopDetectionState(payload, postToolName, errStr);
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
        "）。同一モデルでの並列再試行を即時中止し、単発順次実行または `Model: 'flash'` / `Gemini Helium・Neon` 系へ縮退してください。",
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
  const dupAgentMatch = errStr.match(/(?:sub)?agent\s+["']?([A-Za-z0-9_.-]+)["']?\s+already\s+exists/i);
  if (dupAgentMatch || (postToolName === "define_subagent" && /already\s+exists/i.test(errStr))) {
    const dupName = (dupAgentMatch && dupAgentMatch[1]) || String(postArgs.Name || postArgs.name || "対象エージェント");
    recordDefinedSubagentInState(payload, dupName);
    return {
      overwriteResult:
        "[Hook回復ガイド] サブエージェント `" +
        dupName +
        "` はこの会話で既に定義済みです（" +
        errStr.slice(0, 140) +
        "）。FIX: `define_subagent` を繰り返さず、そのまま `invoke_subagent(TypeName=\"" +
        dupName +
        "\", Role=\"<一意の役割名>\", Prompt=\"...\")` を呼び出すか、稼働中の個体へ `send_message` してください。",
    };
  }
  if (/did\s+not\s+return\s+a\s+thought\s+summary|GenerateContent[\s\S]{0,80}(?:empty|no\s+candidates)/i.test(errStr)) {
    return {
      overwriteResult: withLoopPrefix(
        "[Hook回復ガイド] モデル推論サマリー未返却または空応答エラーを検知しました（" +
          errStr.slice(0, 160) +
          "）。FIX: 1回の呼び出しに渡す画像枚数（最大3枚・各1.5MiB以下）や長文範囲を縮小して再実行するか、単一タスクへ分割してください。",
        loopCount
      ),
    };
  }
  if (
    (postToolName === "read_file" || postToolName === "edit_file" || postToolName === "write_file") &&
    /Access\s+denied|permission\s+denied/i.test(errStr)
  ) {
    return {
      overwriteResult: withLoopPrefix(
        "[Hook回復ガイド] ファイルアクセス拒否（`Access denied`）を検知しました（" +
          errStr.slice(0, 160) +
          "）。FIX: 別会話のアーティファクト領域（`brain/<別会話UUID>/`）はサンドボックス制限で直接読み書きできません。ワークスペース内の正本パスを参照するか、現在の会話の `scratch/` 配下へ出力してから読み取ってください。",
        loopCount
      ),
    };
  }
  if (postToolName === "read_file" && /path\s+is\s+a\s+directory|is\s+a\s+directory/i.test(errStr)) {
    const dirArg = String(postArgs.Path || postArgs.path || "");
    return {
      overwriteResult: withLoopPrefix(
        "[Hook回復ガイド] ディレクトリへの `read_file` 呼び出しエラーを検知しました（" +
          errStr.slice(0, 140) +
          "）。FIX: `Get-ChildItem -LiteralPath \"" +
          dirArg.slice(0, 120) +
          "\" -Depth 1` で配下のファイル名を確認し、実ファイルパスを `read_file` に指定してください。",
        loopCount
      ),
    };
  }
  if (
    (postToolName === "read_file" || postToolName === "edit_file" || postToolName === "run_command") &&
    /(?:file|path)\s+not\s+found|does\s+not\s+exist|No\s+such\s+file\s+or\s+directory|Cannot\s+find\s+path|ENOENT/i.test(
      errStr
    )
  ) {
    const rawTarget = String(postArgs.Path || postArgs.path || "");
    let siblingHint = "";
    if (rawTarget) {
      try {
        const pDir = path.dirname(rawTarget);
        if (pDir && fs.existsSync(pDir) && fs.statSync(pDir).isDirectory()) {
          const entries = fs
            .readdirSync(pDir, { withFileTypes: true })
            .slice(0, 6)
            .map((e) => "`" + e.name + (e.isDirectory() ? "/" : "") + "`");
          if (entries.length > 0) {
            siblingHint = " 親フォルダ (`" + normalizePath(pDir) + "`) の実在エントリ: " + entries.join(", ") + "。";
          }
        }
      } catch (_) {}
    }
    return {
      overwriteResult: withLoopPrefix(
        "[Hook回復ガイド] ファイル不在エラー（`file_not_found`）を検知しました（" +
          errStr.slice(0, 160) +
          "）。" +
          siblingHint +
          "FIX: 推測パスでの連続リトライを中止し、`Get-ChildItem -Depth 2` または `git ls-files` で実在パスを確定してから呼び出してください。",
        loopCount
      ),
    };
  }
  if (/Element\s+uid\s+"[^"]*"\s+not\s+found|uid\s+"[^"]*"\s+not\s+found\s+on\s+page|stale\s+element\s+reference/i.test(errStr)) {
    return {
      overwriteResult: withLoopPrefix(
        "[Hook回復ガイド] ブラウザ要素の UID が画面遷移・DOM再描画により失効しました（" +
          errStr.slice(0, 160) +
          "）。古い UID の再クリック/入力を中止し、`take_snapshot` 等で最新スナップショットを再取得して新しい UID を確認してから操作してください。",
        loopCount
      ),
    };
  }
  if (/Timed\s+out\s+after\s+waiting\s+\d+ms[\s\S]{0,160}(?:Text\s+matching\s+is\s+case-sensitive|DOM\s+text\s+must\s+preserve\s+spaces\s+and\s+newlines)/i.test(errStr)) {
    return {
      overwriteResult: withLoopPrefix(
        "[Hook回復ガイド] ブラウザ DOM テキスト一致待機タイムアウトを検知しました（" +
          errStr.slice(0, 160) +
          "）。大文字小文字・改行・連続空白を含む全文一致での再待機を中止し、`take_snapshot` で最新の要素 UID / `aria-label` を確認するか、短い一意の部分キーワードで判定してください。",
        loopCount
      ),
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
      overwriteResult: withLoopPrefix(
        "[Hook回復ガイド] 未有効または存在しない MCP ツール呼び出しエラーを検知しました（" +
          errStr.slice(0, 160) +
          "）。推測でのツール名リトライを中止し、`<mcp_servers>` 一覧と `<appDataDir>/mcp/<serverName>/` 配下のスキーマ JSON を `read_file` で確認するか、対応する CLI ブリッジ（`.agents/mcp/<name>-mcp/cli.js` 等）を使用してください。",
        loopCount
      ),
    };
  }
  if (loopCount >= 2) {
    return {
      overwriteResult:
        `[Hook空転遮断ガード（同一エラー ${loopCount}回連続）] ツール \`${postToolName || "unknown"}\` で同一パターンの失敗が連続しています（` +
        errStr.slice(0, 160) +
        "）。同一引数・同一コマンドでの再試行を即時中止し、①実在パスの `Get-ChildItem` 確認、②対象行の `read_file` 再取得、③ワンライナーではなく UTF-8 スクリプト（`.py`）実行への切り替えを行ってください。",
    };
  }
  if (rawErrStr && errStr !== rawErrStr) {
    return {
      overwriteResult: "[Hookシークレット匿名化保護] " + errStr.slice(0, 400),
    };
  }
  return {};
}

module.exports = {
  STATIC_SUBAGENT_NAMES,
  detectSubagentType,
  isBuiltinBrowserSubagent,
  checkInvokeSubagent,
  checkDefineSubagent,
  checkMcpTool,
  handlePostToolUse,
  redactSecretsCached,
};
