"use strict";

const crypto = require("crypto");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");
const { stripQuotedStrings, getGuardStateDir, sanitizeId, unquoteArgString } = require("./shared");
const { detectSubagentType } = require("./subagent_mcp");
const { buildModelGatePreInvocationSteps } = require("./model_gate");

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
  const modelGateSteps = buildModelGatePreInvocationSteps(payload);
  const withModelGate = (extraSteps) => {
    const merged = [...modelGateSteps, ...(Array.isArray(extraSteps) ? extraSteps : [])];
    return merged.length > 0 ? { injectSteps: merged } : {};
  };

  const txInfo = inspectTranscriptForAutoHandoff(payload);
  if (txInfo.available && txInfo.isWorkflowAgent) {
    return {};
  }
  if (txInfo.available && (txInfo.alreadyDone || txInfo.alreadyRanHandoffCmd)) {
    return withModelGate();
  }
  const effectiveOptOut =
    isAutoHandoffOptedOut(payload.lastUserInput) ||
    (txInfo.available && txInfo.optedOut && !isExplicitHandoffRequest(payload.lastUserInput));
  if (effectiveOptOut) {
    return withModelGate();
  }

  const numSteps = Number(payload.initialNumSteps);
  if (!Number.isFinite(numSteps) || numSteps < 25) {
    return withModelGate();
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
    return withModelGate();
  }
  try {
    fs.mkdirSync(stateDir, { recursive: true });
    fs.writeFileSync(
      stateFile,
      JSON.stringify({ lastInjectedSteps: numSteps, lastBucket: currentBucket }) + "\n",
      "utf8"
    );
  } catch (_) {}

  if (currentBucket === "auto_handoff") {
    return withModelGate([
      {
        systemMessage: {
          systemMessage:
            `[長期会話・自動バトンタッチ実行モード: 現在 ${numSteps} steps >= 閾値 ${threshold}] 会話履歴が蓄積し毎ターンの再送トークンが増加しています。推測編集を控えディスク正本を再確認してください。` +
            `【完了時の自動バトンタッチ（オーナー確認不要）】「バトンタッチしますか？」という手動確認提案は廃止（完全自動化）されました。本ターンで依頼作業と回答がすべて完了する際（質問/返信/クリック操作/承認待ちによる一時停止中・サブエージェントや非同期タスク待機中を除く）は、確認なしで \`python "$HOME/.local/bin/memory_ctl.py" handoff --note "<確定事項1行要約>" --next "<ユーザーが次に取る1アクション（例：このまま次の依頼を入力／『再開』と返信で〇〇から続行）>"\` を1回実行し、出力された \`new_conversation_uri\` を用いて回答末尾に \`🔄 会話が長くなったため記録を保存し、[新しいチャットを開く](conversation://<id>) へ引き継ぎました。**リンクをクリックして新チャットを開き、「👉 このチャットで次にすること」に沿って続けてください。**\` と添えて完了してください。`,
        },
      },
    ]);
  }

  return withModelGate([
    {
      systemMessage: {
        systemMessage:
          `[長期会話 Context Rot 防止ゲート: 現在 ${numSteps} steps] 会話履歴が蓄積しています。推測編集を控えディスク正本を再確認してください。（※${threshold}ステップ到達後の作業完了時に自動バトンタッチが発動するため、オーナーへの手動バトンタッチ確認質問は不要です）`,
      },
    },
  ]);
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

function inspectUnmonitoredSubagentsOnStop(payload) {
  if (process.env.ORG_GUARD_DISABLE_SUBAGENT_WATCHDOG === "1") {
    return null;
  }
  const txPath = resolveTranscriptFilePath(payload);
  if (!txPath) return null;
  let rawTxt = "";
  try {
    rawTxt = fs.readFileSync(txPath, "utf8");
  } catch (_) {
    return null;
  }

  const events = [];
  for (const rawLine of rawTxt.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    try {
      events.push(JSON.parse(line));
    } catch (_) {}
  }
  if (events.length === 0) return null;

  if (
    events[0] &&
    String(events[0].type || "") === "SYSTEM_MESSAGE" &&
    String(events[0].source || "") !== "SYSTEM_SDK"
  ) {
    return null;
  }

  const inFlightSubagents = new Map();
  const scheduleTaskIds = new Set();
  const turnDelegatedSubagents = new Set();
  let turnSchedules = [];
  let turnAskedUser = false;
  let turnLastAssistantText = "";
  let lastWakeIdx = -1;
  let lastWakeIsWatchdog = false;
  let pendingQueue = [];

  for (let i = 0; i < events.length; i++) {
    const ev = events[i] || {};
    const stype = String(ev.type || "");
    const ssource = String(ev.source || "");
    const rawContent = String(ev.content || "");

    const isInjectedHookMsg =
      stype === "SYSTEM_MESSAGE" &&
      (ssource === "SYSTEM_SDK" || /system message was injected by a PreInvocation hook/i.test(rawContent));

    if (stype === "USER_INPUT" || (stype === "SYSTEM_MESSAGE" && !isInjectedHookMsg)) {
      if (stype === "USER_INPUT" && isWorkflowPromptText(rawContent)) {
        return null;
      }
      lastWakeIdx = i;
      pendingQueue = [];
      turnDelegatedSubagents.clear();
      turnSchedules = [];
      turnAskedUser = false;
      turnLastAssistantText = "";
      lastWakeIsWatchdog = false;

      if (stype === "SYSTEM_MESSAGE") {
        const senderMatch = rawContent.match(/\[Message\][^\r\n]*\bsender=([^\s\r\n]+)/);
        const rawSender = senderMatch && senderMatch[1] ? senderMatch[1].trim() : "";
        if (rawSender) {
          if (scheduleTaskIds.has(rawSender)) {
            lastWakeIsWatchdog = true;
          } else if (!rawSender.includes("/task-")) {
            const baseSender = rawSender.includes("/") ? rawSender.split("/")[0] : rawSender;
            inFlightSubagents.delete(baseSender);
          }
        }
        if (/ウォッチドッグ発火|watchdog/i.test(rawContent)) {
          lastWakeIsWatchdog = true;
        }
      }
      continue;
    }

    if (stype === "PLANNER_RESPONSE") {
      pendingQueue = [];
      const tcs = Array.isArray(ev.tool_calls) ? ev.tool_calls : [];
      if (tcs.length === 0 && rawContent.trim()) {
        turnLastAssistantText = rawContent.trim();
      }
      for (const tc of tcs) {
        if (!tc || typeof tc !== "object") {
          pendingQueue.push({ idx: i, name: "", args: {} });
          continue;
        }
        const tname = String(tc.name || "");
        if (tname === "finish") {
          return null;
        }
        const targs = tc.args && typeof tc.args === "object" ? tc.args : {};
        if (tname === "ask_question") {
          turnAskedUser = true;
        }
        pendingQueue.push({ idx: i, name: tname, args: targs });
      }
      continue;
    }

    if (stype === "GENERIC" && pendingQueue.length > 0) {
      const matched = pendingQueue.shift();
      if (!matched || !matched.name) continue;
      const st = String(ev.status || "").trim().toUpperCase();
      const isErr =
        /tool call denied by pre-tool hook|blocked by pre-tool hook|^Encountered error in (?:tool|step) execution/im.test(
          rawContent
        );
      if (isErr) continue;

      if (matched.name === "invoke_subagent" && st === "DONE") {
        const cidMatch =
          rawContent.match(/"conversationId"\s*:\s*"([A-Za-z0-9_.-]+)"/) ||
          rawContent.match(/Conversation ID:\s*([A-Za-z0-9_.-]+)/i);
        if (cidMatch && cidMatch[1]) {
          const subId = cidMatch[1];
          inFlightSubagents.set(subId, { stepIdx: i });
          if (i > lastWakeIdx) {
            turnDelegatedSubagents.add(subId);
          }
        }
      } else if (matched.name === "send_message" && st === "DONE") {
        const msgMatch = rawContent.match(/Message sent to\s+"?([A-Za-z0-9_.-]+)"?/i);
        const fallbackRecipient = unquoteArgString(matched.args.Recipient || matched.args.recipient || "").trim();
        const subId = (msgMatch && msgMatch[1]) || fallbackRecipient;
        if (subId && /^[A-Za-z0-9_.-]{4,128}$/.test(subId)) {
          inFlightSubagents.set(subId, { stepIdx: i });
          if (i > lastWakeIdx) {
            turnDelegatedSubagents.add(subId);
          }
        }
      } else if (matched.name === "manage_subagents" && st === "DONE") {
        const act = unquoteArgString(matched.args.Action || matched.args.action || "").trim().toLowerCase();
        if (act === "kill_all") {
          inFlightSubagents.clear();
          turnDelegatedSubagents.clear();
        } else if (act === "kill") {
          let ids = matched.args.ConversationIds || matched.args.conversationIds || [];
          if (typeof ids === "string") {
            try {
              ids = JSON.parse(unquoteArgString(ids));
            } catch (_) {
              ids = [];
            }
          }
          if (Array.isArray(ids)) {
            for (const rawId of ids) {
              const cid = unquoteArgString(rawId).trim();
              if (cid) {
                inFlightSubagents.delete(cid);
                turnDelegatedSubagents.delete(cid);
              }
            }
          }
        }
      } else if (matched.name === "schedule" && (st === "RUNNING" || st === "DONE")) {
        const tidMatch = rawContent.match(/task id:\s*([^\s\r\n]+)/i);
        if (tidMatch && tidMatch[1]) {
          scheduleTaskIds.add(tidMatch[1].trim());
        }
        if (i > lastWakeIdx) {
          const rawDur = unquoteArgString(matched.args.DurationSeconds ?? matched.args.durationSeconds ?? "");
          const dur = rawDur === "" ? NaN : Number(rawDur);
          const cond = unquoteArgString(matched.args.TimerCondition ?? matched.args.timerCondition ?? "never").trim();
          if (Number.isFinite(dur) && dur > 0 && dur <= 300) {
            turnSchedules.push({ dur, cond });
          }
        }
      }
    }
  }

  const mustMonitorIds = new Set(turnDelegatedSubagents);
  if (lastWakeIsWatchdog && inFlightSubagents.size > 0 && !turnAskedUser) {
    const askingHumanRe =
      /[?？]\s*$|ご指示ください|選択してください|選んでください|承認をお願い|ご承認|ご返信ください|お知らせください/;
    if (!askingHumanRe.test(turnLastAssistantText.slice(-300))) {
      for (const activeId of inFlightSubagents.keys()) {
        mustMonitorIds.add(activeId);
      }
    }
  }

  if (mustMonitorIds.size === 0) {
    return null;
  }

  const isIdCovered = (subId) => {
    for (const sch of turnSchedules) {
      const cLower = sch.cond.toLowerCase();
      if (sch.cond === subId || cLower === "never") return true;
      if (cLower === "any" && mustMonitorIds.size === 1) return true;
    }
    return false;
  };

  const uncoveredIds = [...mustMonitorIds].filter((id) => !isIdCovered(id));
  if (uncoveredIds.length === 0) {
    return null;
  }

  const convKey = sanitizeId(payload.conversationId || "global");
  const stateDir = getGuardStateDir();
  const wdStateFile = path.join(stateDir, `watchdog_stop_${convKey}.json`);
  try {
    if (fs.existsSync(wdStateFile)) {
      const prev = JSON.parse(fs.readFileSync(wdStateFile, "utf8"));
      if (prev && typeof prev.lastWakeIdx === "number" && prev.lastWakeIdx === lastWakeIdx) {
        return null;
      }
    }
  } catch (_) {}

  try {
    fs.mkdirSync(stateDir, { recursive: true });
    fs.writeFileSync(
      wdStateFile,
      JSON.stringify({ lastWakeIdx, uncoveredIds, ts: Date.now() }) + "\n",
      "utf8"
    );
  } catch (_) {}

  const scheduleHints = uncoveredIds
    .map(
      (id) =>
        `schedule(DurationSeconds=180, TimerCondition="${id}", Prompt="ウォッチドッグ発火: サブエージェント ${id} から3分間応答がありません。直ちに manage_subagents と transcript.jsonl を確認し、ハングしていれば強制復旧してください。")`
    )
    .join(" / ");

  return {
    decision: "continue",
    reason:
      `[サブエージェント無監視放置防止ゲート（ハード強制）] サブエージェント (${uncoveredIds.join(", ")}) を起動・再開しましたが、死活監視タイマー (\`schedule\`) が未設定のままターンを終了しようとしています。無音ハング放置を防止するため、今すぐ ${scheduleHints} を呼び出してから待機に入ってください（ユーザーへの重複報告は不要です）。`,
  };
}

function handleStop(payload) {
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
    const gitRes = spawnSync("git", ["-c", "core.fsmonitor=false", "--no-optional-locks", "-C", cwd, "status", "--porcelain"], {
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
  if (!isSubagentOrWorkflow) {
    const watchdogRes = inspectUnmonitoredSubagentsOnStop(payload);
    if (watchdogRes) {
      return watchdogRes;
    }
  }
  const needsTxInspection =
    payload.fullyIdle !== false &&
    !isSubagentOrWorkflow &&
    (gitStatusLines.length > 0 || process.env.ORG_GUARD_DISABLE_AUTO_HANDOFF !== "1");
  const txInfo = needsTxInspection ? inspectTranscriptForAutoHandoff(payload) : { available: false };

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
      `[自動バトンタッチ完了ゲート: 現在 ${txInfo.totalSteps} steps >= 閾値 ${threshold}] 作業が完了したため、オーナーへの確認なしで今すぐ \`run_command\` にて \`python "$HOME/.local/bin/memory_ctl.py" handoff --note "<完了した確定事項1行要約>" --next "<ユーザーが次に取る1アクション（例：このまま次の依頼を入力／『再開』と返信で〇〇から続行）>"\` を1回だけ実行し、出力された \`new_conversation_uri\` を用いて \`🔄 会話が長くなったため記録を保存し、[新しいチャットを開く](conversation://<id>) へ引き継ぎました。**リンクをクリックして新チャットを開き、「👉 このチャットで次にすること」に沿って続けてください。**\` と添えて終了してください（「バトンタッチしますか？」等の確認質問は不要です）。`,
  };
}

module.exports = {
  DEFAULT_AUTO_HANDOFF_STEPS,
  getAutoHandoffThreshold,
  isReadOnlyShellCommand,
  inspectTranscriptForAutoHandoff,
  inspectUnmonitoredSubagentsOnStop,
  handlePreInvocation,
  checkSingleFileSyntax,
  handleStop,
};
