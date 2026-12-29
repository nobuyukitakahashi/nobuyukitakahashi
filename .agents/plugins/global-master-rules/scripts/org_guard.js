#!/usr/bin/env node
/**
 * Antigravity Lifecycle Hook: Organization Governance Guard (Thin Fail-Closed Dispatcher)
 * Domain modules under ./guards/:
 * - shared.js        : Path normalization, quote stripping, state dir & ID sanitizers
 * - ps_command.js    : PowerShell 5.1 & Windows shell safety, missing-script recovery
 * - fs_io.js         : Single-source editing, delivery subfolder, read_file clamping/resize, immutable test guard
 * - subagent_mcp.js  : Subagent burst/quota caps, Chrome DevTools/AE MCP guards, PostToolUse recovery guides
 * - handoff_stop.js  : Context-rot PreInvocation, Stop syntax check, dirty Git gate & autonomous handoff
 */
"use strict";

let hasResponded = false;
function respond(obj) {
  if (hasResponded) return;
  hasResponded = true;
  process.stdout.write(JSON.stringify(obj) + "\n");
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

    const { checkRunCommand, checkMissingScriptInCommand } = require("./guards/ps_command");
    const { handleReadFile, handleWriteOrEditFile } = require("./guards/fs_io");
    const { checkInvokeSubagent, checkDefineSubagent, checkMcpTool, handlePostToolUse } = require("./guards/subagent_mcp");
    const { handlePreInvocation, handleStop } = require("./guards/handoff_stop");
    const { checkModelAndDepartmentGate } = require("./guards/model_gate");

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
      const gateRes = checkModelAndDepartmentGate(toolName, args, payload);
      if (gateRes) return respond(gateRes);
      return respond(checkInvokeSubagent(payload, args));
    }
    if (toolName === "define_subagent") {
      return respond(checkDefineSubagent(payload, args));
    }
    if (toolName === "call_mcp_tool" || /^mcp_/i.test(toolName)) {
      return respond(await checkMcpTool(toolName, args, payload));
    }
    if (toolName === "run_command") {
      const gateRes = checkModelAndDepartmentGate(toolName, args, payload);
      if (gateRes) return respond(gateRes);
      const cmd = args.CommandLine || args.command || args.commandLine || "";
      const missingRes = checkMissingScriptInCommand(
        cmd,
        payload.cwd || (Array.isArray(payload.workspacePaths) && payload.workspacePaths[0]) || ""
      );
      if (missingRes) {
        return respond(missingRes);
      }
      return respond(checkRunCommand(cmd, args));
    }
    if (toolName === "read_file") {
      return respond(handleReadFile(args, payload));
    }
    if (toolName === "write_file" || toolName === "edit_file") {
      const gateRes = checkModelAndDepartmentGate(toolName, args, payload);
      if (gateRes) return respond(gateRes);
      return respond(handleWriteOrEditFile(toolName, args, payload));
    }
    return respond({ decision: "allow" });
  } catch (err) {
    return failSafeOrClosedExit(err);
  }
});
