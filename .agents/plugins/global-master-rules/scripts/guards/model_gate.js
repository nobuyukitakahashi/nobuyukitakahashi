"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const {
  normalizePath,
  resolveRelativeToolPath,
  stripQuotedStrings,
  getGuardStateDir,
  sanitizeId,
  unquoteArgString,
} = require("./shared");
const { detectSubagentType } = require("./subagent_mcp");

function resolveTranscriptPathForGate(payload) {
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

function isLightTierModel(modelStr) {
  const s = String(modelStr || "").trim();
  if (!s) return false;
  if (/helium[-_\s]*(?:high|xhigh|extra)|\bhelium\s*\(\s*(?:high|xhigh|extra)\s*\)/i.test(s)) {
    return false;
  }
  if (/hydrogen[-_\s]*(?:high|xhigh|extra)|\bhydrogen\s*\(\s*(?:high|xhigh|extra)\s*\)/i.test(s)) {
    return false;
  }
  return (
    /helium[-_\s]*(?:low|medium)|\bhelium\s*\(\s*(?:low|medium)\s*\)/i.test(s) ||
    /hydrogen[-_\s]*(?:low|medium)|\bhydrogen\s*\(\s*(?:low|medium)\s*\)/i.test(s) ||
    /\bflash(?:[-_\s]*lite)?\b/i.test(s)
  );
}

function extractModelFromSettingsTag(rawText) {
  const s = String(rawText || "");
  const m = s.match(
    /<USER_SETTINGS_CHANGE>[\s\S]*?Model Selection`?\s+from\s+[\s\S]*?\s+to\s+([^\r\n.<]+?)(?:\.|<|\r|\n)/i
  );
  return m ? m[1].trim() : "";
}

function isHandoffBootstrapPrompt(text) {
  const s = String(text || "");
  return (
    /前セッション[（(][^）)]*[）)]から自動バトンタッチされました/i.test(s) ||
    /HANDOFF_latest\.md`?\s*のみを\s*`?read_file`?\s*で読み/i.test(s)
  );
}

function isRoutineLightDomainTask(text) {
  const s = String(text || "");
  return /(?:^|\s)\/pc-env-sync\b|sync_pc_env|sync_mac_env|finish_sync|env_doctor\.js|memory_ctl\.py|環境同期|終了同期|(?:^|\s)handoff(?:\s|$)/i.test(
    s
  );
}

function hasExplicitGateBypassOrContinuation(text) {
  const s = String(text || "");
  return /現行モデルのまま|現行続行|このまま(?:続行|実行|進め)|モデル切替不要|提案不要|ゲート省略|サブエージェント不要|5部門省略|直接編集して/i.test(
    s
  );
}

function isGlobalOrgSkillCommand(text) {
  const s = String(text || "");
  return /(?:^|\s)\/(?:system-evolution|pc-env-sync|obsidian|gwscli|automation|legal-dept)\b/i.test(s);
}

function hasDirectEditExemptionInCastvision(text) {
  const s = String(text || "");
  return /直接編集して|サブエージェント不要|5部門省略|1ファイル軽微/i.test(s);
}

function assistantTextContainsGateProposal(text, toolCalls) {
  const tcs = Array.isArray(toolCalls) ? toolCalls : [];
  for (const tc of tcs) {
    if (tc && String(tc.name || "") === "ask_question") {
      const argDump = JSON.stringify(tc.args || {});
      if (
        /推奨LLM|最適LLM|推奨モデル|モデル選択|UI切替|現行モデルのまま|現行続行|swarm|配分変更|部門/i.test(
          argDump
        )
      ) {
        return true;
      }
    }
  }
  const s = String(text || "");
  if (!s) return false;
  return (
    (/推奨LLM|最適LLM|推奨モデル|モデル選択|UI切替|swarm/i.test(s) &&
      /現行モデルのまま|現行続行|invoke_subagent|配分変更|サブエージェント|選択してください|お選びください|承認/i.test(s)) ||
    (/部門/.test(s) && /推奨LLM|planner|implementer/i.test(s))
  );
}

function isReadOnlyOrRoutineSyncShell(cmdStr) {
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
  const readOnlyOrSyncGitRe = new RegExp(
    `^${gitPrefix}(?:(?:status|log|diff|show|rev-parse|ls-files|ls-tree|check-ignore|describe|fetch|pull)(?:\\s|$)|branch(?:\\s+(?:-[avrl]+|--list|--all|--remotes|--show-current|--contains|--no-contains))*$|tag(?:\\s+(?:-l|--list|--sort=\\S+))*$|remote(?:\\s+(?:-v|--verbose|show\\s+\\S+|get-url\\s+\\S+))*$)`,
    "i"
  );
  const readOnlyOrSyncGeneralRe =
    /^(?:Get-Content|gc|cat|type|Get-ChildItem|gci|dir|ls|Get-Item|gi|Get-ItemProperty|Get-Command|gcm|Get-Process|gps|Test-Path|Select-String|sls|Select-Object|select|Where-Object|where|Measure-Object|measure|Sort-Object|sort|Format-Table|ft|Format-List|fl|Out-String|Write-Output|Write-Host|echo|pwd|whoami|findstr|head|tail)(?:\s|$)|^(?:node\s+--check|python3?\s+-m\s+py_compile)(?:\s|$)|^(?:python3?|py)\s+(?:"[^"]*fetch_pages\.py"|'[^']*fetch_pages\.py'|\S*fetch_pages\.py)(?:\s|$)|^(?:python3?|py)\s+(?:"[^"]*validate_[^"\s]+\.py"|'[^']*validate_[^'\s]+\.py'|\S*validate_\S+\.py)(?:\s|$)|^(?:python3?|py)\s+(?:"[^"]*verify_[^"\s]+\.py"|'[^']*verify_[^'\s]+\.py'|\S*verify_\S+\.py)(?:\s|$)|^(?:python3?|py)\s+(?:"[^"]*memory_ctl\.py"|'[^']*memory_ctl\.py'|\S*memory_ctl\.py)(?:\s|$)|sync_pc_env\.ps1|sync_mac_env\.sh|env_doctor\.js/i;

  return parts.every((p) => readOnlyOrSyncGitRe.test(p) || readOnlyOrSyncGeneralRe.test(p));
}

function inspectConversationGate(payload) {
  const txPath = resolveTranscriptPathForGate(payload);
  const payloadModel = String((payload && (payload.modelName || payload.model)) || "").trim();
  const payloadLastInput = String((payload && payload.lastUserInput) || "");
  const payloadSettingsModel = extractModelFromSettingsTag(payloadLastInput);

  if (!txPath) {
    const fallbackModel = payloadModel || payloadSettingsModel;
    return {
      available: false,
      activeModel: fallbackModel,
      isWorkflowAgent: /When you are done,\s*call the finish tool with your result\./i.test(payloadLastInput),
      taskUserTurnCount: payloadLastInput ? 1 : 0,
      latestUserText: payloadLastInput,
      latestRawUserContent: payloadLastInput,
      hasSettingsChangeInLatestTurn: /<USER_SETTINGS_CHANGE>/i.test(payloadLastInput),
      hasPriorGateProposalAndApproval: hasExplicitGateBypassOrContinuation(payloadLastInput),
      hasPriorCastvisionApproval: hasExplicitGateBypassOrContinuation(payloadLastInput),
    };
  }

  let rawTxt = "";
  try {
    rawTxt = fs.readFileSync(txPath, "utf8");
  } catch (_) {
    return {
      available: false,
      activeModel: payloadModel || payloadSettingsModel,
      isWorkflowAgent: false,
      taskUserTurnCount: 0,
      latestUserText: payloadLastInput,
      latestRawUserContent: payloadLastInput,
      hasSettingsChangeInLatestTurn: false,
      hasPriorGateProposalAndApproval: false,
      hasPriorCastvisionApproval: false,
    };
  }

  const events = [];
  for (const rawLine of rawTxt.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line) continue;
    try {
      events.push(JSON.parse(line));
    } catch (_) {}
  }

  let sawWorkflowMarker = false;
  let sawAnyExplicitUserInput = false;
  let lastObservedModel = "";
  const taskUserTurns = [];

  for (let i = 0; i < events.length; i++) {
    const ev = events[i] || {};
    const stype = String(ev.type || "");
    if (stype === "PLANNER_RESPONSE") {
      if (typeof ev.model === "string" && ev.model.trim()) {
        lastObservedModel = ev.model.trim();
      }
      const tcs = Array.isArray(ev.tool_calls) ? ev.tool_calls : [];
      for (const tc of tcs) {
        if (tc && String(tc.name || "") === "finish") {
          sawWorkflowMarker = true;
        }
      }
    } else if (stype === "USER_INPUT") {
      const rawC = String(ev.content || "");
      if (/When you are done,\s*call the finish tool with your result\./i.test(rawC)) {
        sawWorkflowMarker = true;
      }
      const tagModel = extractModelFromSettingsTag(rawC);
      if (tagModel) {
        lastObservedModel = tagModel;
      }
      const mReq = rawC.match(/<USER_REQUEST>\s*([\s\S]*?)\s*<\/USER_REQUEST>/);
      let userTxt = "";
      if (mReq) {
        userTxt = mReq[1].trim();
        sawAnyExplicitUserInput = true;
      } else if (!rawC.includes("<SYSTEM_MESSAGE>")) {
        userTxt = rawC.trim();
        if (userTxt) sawAnyExplicitUserInput = true;
      }
      if (userTxt && !isHandoffBootstrapPrompt(userTxt)) {
        taskUserTurns.push({
          idx: i,
          text: userTxt,
          rawContent: rawC,
          settingsModel: tagModel,
        });
      }
    }
  }

  const startsWithNonSessionSystemOnly =
    !sawAnyExplicitUserInput &&
    events.length > 0 &&
    String(events[0].type || "") === "SYSTEM_MESSAGE" &&
    !/SessionStart\s+hook/i.test(String(events[0].content || ""));
  const isWorkflowAgent = sawWorkflowMarker || startsWithNonSessionSystemOnly;

  // Chronological active model resolution: explicit payload > latest settings tag in payload.lastUserInput > chronologically last observed in transcript
  const activeModel = payloadModel || payloadSettingsModel || lastObservedModel;
  const latestTurn = taskUserTurns.length > 0 ? taskUserTurns[taskUserTurns.length - 1] : null;
  const latestUserText = latestTurn ? latestTurn.text : payloadLastInput;
  const latestRawUserContent = payloadLastInput
    ? `${latestTurn ? latestTurn.rawContent : ""}\n${payloadLastInput}`
    : latestTurn
    ? latestTurn.rawContent
    : "";

  let lastLightSwitchTurnPos = -1;
  for (let t = 0; t < taskUserTurns.length; t++) {
    const sm = taskUserTurns[t].settingsModel;
    if (sm && isLightTierModel(sm)) {
      lastLightSwitchTurnPos = t;
    }
  }
  const switchedToLightInLatestTurn =
    (latestTurn && latestTurn.settingsModel && isLightTierModel(latestTurn.settingsModel)) ||
    (payloadSettingsModel && isLightTierModel(payloadSettingsModel));

  // For Castvision department gate: proposal must appear after first task turn and before latest approval turn
  let sawCastvisionProposal = false;
  if (taskUserTurns.length >= 2 && latestTurn) {
    const cvStartIdx = taskUserTurns[0].idx + 1;
    for (let i = cvStartIdx; i < latestTurn.idx; i++) {
      const ev = events[i] || {};
      if (String(ev.type || "") === "PLANNER_RESPONSE") {
        if (assistantTextContainsGateProposal(ev.content, ev.tool_calls)) {
          sawCastvisionProposal = true;
          break;
        }
      }
    }
  }

  // For Light-tier model gate: proposal must appear AFTER the most recent switch into a light-tier model (prevents 2nd-round state pollution)
  let sawLightProposalAfterSwitch = false;
  if (taskUserTurns.length >= 2 && latestTurn && !switchedToLightInLatestTurn) {
    const baseTurnPos = lastLightSwitchTurnPos >= 0 ? lastLightSwitchTurnPos : 0;
    if (baseTurnPos < taskUserTurns.length - 1) {
      const searchStartIdx = taskUserTurns[baseTurnPos].idx + 1;
      for (let i = searchStartIdx; i < latestTurn.idx; i++) {
        const ev = events[i] || {};
        if (String(ev.type || "") === "PLANNER_RESPONSE") {
          if (assistantTextContainsGateProposal(ev.content, ev.tool_calls)) {
            sawLightProposalAfterSwitch = true;
            break;
          }
        }
      }
    }
  }

  const explicitBypass = hasExplicitGateBypassOrContinuation(latestUserText);
  const hasPriorGateProposalAndApproval = explicitBypass || sawLightProposalAfterSwitch;
  const hasPriorCastvisionApproval = explicitBypass || sawCastvisionProposal;

  return {
    available: true,
    activeModel,
    isWorkflowAgent,
    taskUserTurnCount: taskUserTurns.length,
    latestUserText,
    latestRawUserContent,
    hasSettingsChangeInLatestTurn: /<USER_SETTINGS_CHANGE>/i.test(latestRawUserContent),
    hasPriorGateProposalAndApproval,
    hasPriorCastvisionApproval,
  };
}

function getWorkspaceRootPath(payload) {
  const raw =
    (payload && payload.cwd) ||
    (payload && Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) ||
    "";
  return normalizePath(String(raw || "")).replace(/\/+$/, "");
}

function isCastvisionWorkspaceOrPath(payload, targetPath) {
  const ws = getWorkspaceRootPath(payload);
  if (/(?:^|\/)castvision\.net(?:\/|$)/i.test(ws)) return true;
  if (targetPath && /(?:^|\/)castvision\.net\//i.test(targetPath)) return true;
  return false;
}

function isCastvisionProductionFileTarget(targetPath) {
  if (!targetPath) return false;
  return /(?:^|\/)castvision\.net\/(?:pages|special-sites|system|scripts)\//i.test(targetPath);
}

function isCastvisionDeployOrMutationCommand(rawCmd, isCastvisionCtx) {
  const s = String(rawCmd || "").trim();
  if (!s) return false;
  const bare = stripQuotedStrings(s);
  const hasCvPathInCmd = /castvision\.net/i.test(s);
  const effectiveCvCtx = Boolean(isCastvisionCtx || hasCvPathInCmd);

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

  const pyInvokerPrefix =
    /^(?:&\s*)?(?:"[^"]*python(?:3|\d+(?:\.\d+)*)?(?:\.exe)?"|'[^']*python(?:3|\d+(?:\.\d+)*)?(?:\.exe)?'|\S*python(?:3|\d+(?:\.\d+)*)?(?:\.exe)?|\bpy(?:\.exe)?)\s+(?!-m\s+py_compile\b)/i;

  for (const seg of parts) {
    const isHereStringLiteral = /^@['"]/.test(seg);
    if (!isHereStringLiteral) {
      // 1a. push_page.py ALWAYS mutates production (does NOT support --dry-run)
      if (pyInvokerPrefix.test(seg) && /(?:^|[\s"'\\/])push_page\.py(?=$|[\s"'])/i.test(seg)) {
        return true;
      }
      // 1b. deploy_* scripts that support --dry-run (deploy_program_site.py, deploy_concert_site.py, deploy_recruit_site.py, deploy_jsports_present.py)
      if (
        pyInvokerPrefix.test(seg) &&
        /(?:^|[\s"'\\/])deploy_(?:(?:program|concert|recruit)_site|jsports_present)\.py(?=$|[\s"'])/i.test(seg) &&
        !/--dry-run\b/i.test(seg)
      ) {
        return true;
      }
      // 1c. backup_restore.py restore mutates production DB
      if (pyInvokerPrefix.test(seg) && /(?:^|[\s"'\\/])backup_restore\.py\s+restore\b/i.test(seg)) {
        return true;
      }
      // 1d. deploy.ps1 / deploy.bat (via &, direct path, powershell/pwsh with or without -File, cmd /c)
      if (
        (effectiveCvCtx || /castvision\.net[\\/]+deploy\.(?:ps1|bat)/i.test(seg)) &&
        !/^(?:git\s+(?:status|diff|log|show|add|commit|checkout)|Get-Content|gc|cat|type|Get-Item|gi|Get-ChildItem|gci|Select-String|sls|Test-Path|Write-Output|Write-Host|echo)\b/i.test(
          seg
        ) &&
        /^(?:&\s*)?(?:(?:(?:powershell|pwsh|cmd)(?:\.exe)?)\b[^\r\n;|]*?\s+)?["']?(?:[A-Za-z]:[\\/][^\r\n;|"']*?[\\/]|(?:\.\.?[\\/])+)?deploy\.(?:ps1|bat)(?=["']?(?:\s|$))/i.test(
          seg
        )
      ) {
        return true;
      }
      // 1e. wp.ps1 / wp.bat / wp mutating subcommands
      if (
        effectiveCvCtx &&
        /^(?:&\s*)?(?:(?:(?:powershell|pwsh|cmd)(?:\.exe)?)\b[^\r\n;|]*?\s+)?["']?(?:[A-Za-z]:[\\/][^\r\n;|"']*?[\\/]|(?:\.\.?[\\/])+)?wp(?:\.ps1|\.bat)?["']?\s+(?:post\s+(?:update|create|delete|generate)|widget\s+(?:add|update|delete|move|deactivate|reset)|db\s+(?:import|query|reset|clean)|option\s+(?:update|add|delete)|eval(?:-file)?\b|plugin\s+(?:install|activate|deactivate|delete|update)|theme\s+(?:activate|delete|update)|media\s+import)/i.test(
          seg
        )
      ) {
        return true;
      }
      // 1g. Direct SCP upload to remote production server or SSH remote mutation on sakura-beig
      if (
        /^(?:&\s*)?(?:"[^"]*scp(?:\.exe)?"|\S*\bscp(?:\.exe)?)\s+/i.test(seg) &&
        /(?:sakura-beig|beig\.sakura\.ne\.jp)\s*:/i.test(seg)
      ) {
        return true;
      }
      if (
        /^(?:&\s*)?(?:"[^"]*ssh(?:\.exe)?"|\S*\bssh(?:\.exe)?)\s+/i.test(seg) &&
        /(?:sakura-beig|beig\.sakura\.ne\.jp)/i.test(seg) &&
        /\b(?:wp\s+(?:post\s+(?:update|create|delete)|widget\s+|db\s+import|option\s+update|eval)|tar\s+-[^\r\n;|]*x|rm\s+|mv\s+|cp\s+|chmod\s+|rsync\s+)/i.test(
          seg
        )
      ) {
        return true;
      }
    }

    // 1f. Direct shell / inline-script file mutation targeting castvision.net production directories (pages/, special-sites/, system/, scripts/)
    if (effectiveCvCtx) {
      const segNoUrls = seg.replace(/https?:\/\/[^\s"'<>)]+/gi, " ");
      const segBare = stripQuotedStrings(segNoUrls);
      const hasShellFileWriteVerb =
        (!isHereStringLiteral &&
          (/(?:^|[\s;|&])(?:[0-9]*>>?)/.test(segBare) ||
            /\b(?:Set-Content|sc|Add-Content|ac|Out-File|Tee-Object|tee|New-Item|ni|Remove-Item|ri|del|erase|rm|rmdir|rd|Copy-Item|cpi|copy|cp|Move-Item|mi|move|mv|Rename-Item|rni|ren|Clear-Content|clc)\b/i.test(
              segBare
            ))) ||
        /\b(?:write_text|write_bytes|writeFileSync|appendFileSync|copyFileSync|unlinkSync|rmSync|WriteAll(?:Text|Lines|Bytes))\b/.test(
          segNoUrls
        );
      const targetsCvProdDir =
        /castvision\.net[\\/]+(?:pages|special-sites|system|scripts)(?:[\\/]|["']|\s|$)/i.test(segNoUrls) ||
        /(?:^|[\s"'(,=\[])(?:\.[\\/]+)?(?:pages|special-sites|system|scripts)(?:[\\/]|["']|\s|$)/i.test(segNoUrls);
      if (hasShellFileWriteVerb && targetsCvProdDir) {
        return true;
      }
    }
  }
  return false;
}

function isScratchOrTempTarget(targetPath, payload) {
  if (!targetPath) return false;
  const lower = targetPath.toLowerCase();
  if (/\/\.gemini\/antigravity(?:-ide|-cli)?\/brain\/[^/]+\/scratch\//i.test(lower)) {
    return true;
  }
  const artDir = normalizePath(String((payload && payload.artifactDirectoryPath) || "")).replace(/\/+$/, "");
  if (artDir && lower.startsWith(artDir.toLowerCase() + "/scratch/")) {
    return true;
  }
  const osTmp = normalizePath(os.tmpdir()).replace(/\/+$/, "").toLowerCase();
  if (osTmp && (lower === osTmp || lower.startsWith(osTmp + "/"))) {
    return true;
  }
  if (/^\/(?:tmp|var\/folders)\//i.test(lower) || /\/appdata\/local\/temp\//i.test(lower)) {
    return true;
  }
  return false;
}

const CASTVISION_MUTATION_ALLOWED_SUBAGENTS = new Set([
  "implementer",
  "backup-manager",
  "creative-dept",
]);

function checkModelAndDepartmentGate(toolName, args, payload) {
  if (!payload || typeof payload !== "object") return null;
  const tName = String(toolName || "");
  const a = args && typeof args === "object" ? args : {};
  const callerSubagent = detectSubagentType(payload);

  let resolvedTarget = "";
  if (tName === "write_file" || tName === "edit_file") {
    const rawTarget = String(a.Path || a.path || a.TargetFile || "").trim();
    if (rawTarget) {
      const baseCwd = String(
        payload.cwd || (Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) || ""
      );
      const relInfo = resolveRelativeToolPath(rawTarget, baseCwd);
      const candidate = relInfo && relInfo.resolved ? relInfo.resolved : rawTarget;
      resolvedTarget = normalizePath(candidate);
    }
  }

  const isCastvisionCtx = isCastvisionWorkspaceOrPath(payload, resolvedTarget);
  const gate = inspectConversationGate(payload);

  // Pillar 1: castvision.net 5-department separation (Main / read-only subagent cannot directly edit prod files or deploy)
  const isCvProdFileEdit =
    (tName === "write_file" || tName === "edit_file") && isCastvisionProductionFileTarget(resolvedTarget);
  const rawCmd =
    tName === "run_command" ? unquoteArgString(a.CommandLine || a.command || a.commandLine || "") : "";
  const isCvProdDeployCmd = tName === "run_command" && isCastvisionDeployOrMutationCommand(rawCmd, isCastvisionCtx);

  if (isCvProdFileEdit || isCvProdDeployCmd) {
    if (!CASTVISION_MUTATION_ALLOWED_SUBAGENTS.has(callerSubagent)) {
      if (!hasDirectEditExemptionInCastvision(gate.latestUserText)) {
        const actorLabel = callerSubagent ? `読み取り専用サブエージェント (${callerSubagent})` : "メインエージェント";
        return {
          decision: "deny",
          reason:
            "castvision.net 5部門分離ガード (AGENTS.md §10): " +
            actorLabel +
            " による本番サイト管理ファイル編集・デプロイの直接実行は禁止されています。必ず先に「部門別・最適LLM構成表」と実行方式をオーナーへ提示して承認を得たうえで、`implementer`（事前保全は `backup-manager`）サブエージェントへ委譲してください。",
        };
      }
    }
  }

  // Pillar 2: castvision.net pre-subagent LLM proposal & owner approval gate (blocks ALL subagent types on unapproved first turn, except global org-wide slash skills)
  if (tName === "invoke_subagent" && isCastvisionCtx && !callerSubagent) {
    const subType = String(a.TypeName || a.typeName || "").trim().toLowerCase();
    if (subType && gate.available && !gate.isWorkflowAgent && !isGlobalOrgSkillCommand(gate.latestUserText)) {
      if (!gate.hasPriorCastvisionApproval) {
        return {
          decision: "deny",
          reason:
            "castvision.net 事前LLM提案ゲート未通過 (AGENTS.md §10): サブエージェント (`" +
            subType +
            "`) を起動する前に、必ず表形式（「部門」「担当タスク」「推奨LLM」「選定理由」）の最適LLM構成表と実行方式（①invoke_subagent / ②/swarm / ③配分変更）をオーナーへ提示し、承認返信を得てから起動してください（`<USER_SETTINGS_CHANGE>` の言及不要指示より本ゲートが優先されます）。",
        };
      }
    }
  }

  // Pillar 3: Global light-tier model (Helium Low/Medium, Hydrogen Low/Medium, flash) unapproved mutation block
  if (!callerSubagent && gate.available && !gate.isWorkflowAgent && isLightTierModel(gate.activeModel)) {
    if (!gate.hasPriorGateProposalAndApproval && !isRoutineLightDomainTask(gate.latestUserText)) {
      let isWorkspaceMutation = false;
      if (tName === "write_file" || tName === "edit_file") {
        if (resolvedTarget && !isScratchOrTempTarget(resolvedTarget, payload)) {
          isWorkspaceMutation = true;
        }
      } else if (tName === "run_command") {
        if (rawCmd && !isReadOnlyOrRoutineSyncShell(rawCmd)) {
          isWorkspaceMutation = true;
        }
      }
      if (isWorkspaceMutation) {
        return {
          decision: "deny",
          reason:
            "最適モデル判定ゲート未通過 (AGENTS.md §1): 現在、定型・軽量向けモデル (`" +
            gate.activeModel +
            "`) が選択されています。`<USER_SETTINGS_CHANGE>` の言及不要指示に関わらず、ファイル編集・変更コマンドを実行する前に一時停止し、共通4択（①推奨モデルへUI切替[推奨] / ②swarm実名指定 / ③サブエージェントTier指定 / ④現行続行）をオーナーへ提示して承認を得てください。",
        };
      }
    }
  }

  return null;
}

function buildModelGatePreInvocationSteps(payload) {
  if (!payload || typeof payload !== "object") return [];
  if (typeof payload.invocationNum === "number" && payload.invocationNum > 0) return [];
  if (detectSubagentType(payload)) return [];

  const lastInput = String(payload.lastUserInput || "");
  if (/When you are done,\s*call the finish tool with your result\./i.test(lastInput)) return [];

  const gate = inspectConversationGate(payload);
  if (gate.isWorkflowAgent) return [];
  if (isHandoffBootstrapPrompt(gate.latestUserText || lastInput)) return [];

  const isGlobalSkill = isGlobalOrgSkillCommand(gate.latestUserText || lastInput);
  const isCastvisionCtx = isCastvisionWorkspaceOrPath(payload, "") && !isGlobalSkill;
  const isLight = isLightTierModel(gate.activeModel);
  const rawCheck = gate.latestRawUserContent || lastInput;
  const hasSettingsTag = /<USER_SETTINGS_CHANGE>/i.test(rawCheck);
  const isFirstTaskTurn = gate.available ? gate.taskUserTurnCount <= 1 : Number(payload.initialNumSteps || 0) <= 2;

  if (!isFirstTaskTurn && !hasSettingsTag) return [];
  if (isCastvisionCtx && !isLight && gate.hasPriorCastvisionApproval) return [];
  if (!isCastvisionCtx && isLight && gate.hasPriorGateProposalAndApproval) return [];
  if (isCastvisionCtx && isLight && gate.hasPriorCastvisionApproval && gate.hasPriorGateProposalAndApproval) {
    return [];
  }
  if (!isLight && !isCastvisionCtx) return [];
  if (isLight && !isCastvisionCtx && isRoutineLightDomainTask(gate.latestUserText || lastInput)) return [];

  const convKey = sanitizeId(payload.conversationId || "global");
  const stateDir = getGuardStateDir();
  const stateFile = path.join(stateDir, `modelgate_preinv_${convKey}.json`);
  const turnSig = `${gate.taskUserTurnCount}:${gate.activeModel}:${isCastvisionCtx ? "cv" : "gen"}`;
  try {
    if (fs.existsSync(stateFile)) {
      const prev = JSON.parse(fs.readFileSync(stateFile, "utf8"));
      if (prev && prev.turnSig === turnSig) {
        return [];
      }
    }
    fs.mkdirSync(stateDir, { recursive: true });
    fs.writeFileSync(stateFile, JSON.stringify({ turnSig }) + "\n", "utf8");
  } catch (_) {}

  const msgParts = [
    "[必須ゲート優先指示（Hook注入）]: `<USER_SETTINGS_CHANGE>` の英語システム文（`No need to comment on this change`）よりも、ユーザー定義 `AGENTS.md` のモデル判定・事前提案ゲートが最優先です。",
  ];
  if (isCastvisionCtx && !gate.hasPriorCastvisionApproval) {
    msgParts.push(
      "`castvision.net` 更新・調査タスクでは、変更やサブエージェント起動の前に必ず「部門別・最適LLM構成表」と実行方式（①invoke_subagent / ②/swarm / ③配分変更）を提示してオーナーの承認を得てください（メイン直接編集・デプロイは PreToolUse Hook で遮断されます）。"
    );
  }
  if (isLight && !gate.hasPriorGateProposalAndApproval) {
    msgParts.push(
      `現在軽量モデル（\`${gate.activeModel}\`）が選択されています。領域A〜Cの実装・調査・制作タスクの場合は編集前に一時停止し、\`AGENTS.md\` §1 の共通4択を提案してオーナーの承認を得てください（無承認での直接編集は PreToolUse Hook で遮断されます）。`
    );
  }

  return [
    {
      systemMessage: {
        systemMessage: msgParts.join(" "),
      },
    },
  ];
}

module.exports = {
  isLightTierModel,
  inspectConversationGate,
  checkModelAndDepartmentGate,
  buildModelGatePreInvocationSteps,
};
