#!/usr/bin/env node
/**
 * Adobe Express Hybrid Bridge CLI for Antigravity (AGY)
 * Zero external npm dependencies.
 */

const fs = require("fs");
const { ensureLocalhostSsl } = require("./lib/ssl-manager.js");
const {
  setupRuntime,
  doctor,
  getBridgeStatus,
  startBridge,
  stopBridge,
  inspectScene,
  setText,
  addText,
  addShape,
  modifyNodes,
  placeMedia,
  exportRendition,
  generateBrowserBrief
} = require("./server.js");

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i];
    if (token.startsWith("--")) {
      const key = token.slice(2);
      const next = argv[i + 1];
      if (next !== undefined && !next.startsWith("--")) {
        args[key] = next;
        i++;
      } else {
        args[key] = "true";
      }
    } else {
      args._.push(token);
    }
  }
  return args;
}

function parseBool(val, defaultVal) {
  if (val === undefined) return defaultVal;
  const s = String(val).toLowerCase().trim();
  if (s === "true" || s === "1" || s === "yes") return true;
  if (s === "false" || s === "0" || s === "no") return false;
  return defaultVal;
}

function parseJsonArg(rawOrFile) {
  if (!rawOrFile) return null;
  if (fs.existsSync(rawOrFile)) {
    return JSON.parse(fs.readFileSync(rawOrFile, "utf8"));
  }
  return JSON.parse(rawOrFile);
}

async function main() {
  const parsed = parseArgs(process.argv.slice(2));
  const subcmd = parsed._[0];

  if (!subcmd || subcmd === "help" || parsed.help) {
    console.log(`Usage:
  node .agents/mcp/adobe-express-mcp/cli.js doctor
  node .agents/mcp/adobe-express-mcp/cli.js ssl-setup [--trust] [--force]
  node .agents/mcp/adobe-express-mcp/cli.js setup [--force-install]
  node .agents/mcp/adobe-express-mcp/cli.js start [--foreground] [--no-addon-server]
  node .agents/mcp/adobe-express-mcp/cli.js status
  node .agents/mcp/adobe-express-mcp/cli.js stop
  node .agents/mcp/adobe-express-mcp/cli.js inspect [--max-depth 8]
  node .agents/mcp/adobe-express-mcp/cli.js set-text --index <n>|--id <id>|--match "<str>" --text "<new>" [--size <pt>] [--color "#RRGGBB"] [--font "<PostScriptName>"]
  node .agents/mcp/adobe-express-mcp/cli.js set-text --updates <updates.json | json_array>
  node .agents/mcp/adobe-express-mcp/cli.js add-text --text "<str>" [--x 40] [--y 40] [--size 48] [--color "#111111"] [--font "<PostScriptName>"]
  node .agents/mcp/adobe-express-mcp/cli.js add-shape [--type rectangle|ellipse] [--x 40] [--y 40] [--width 300] [--height 160] [--fill "#5258E4"]
  node .agents/mcp/adobe-express-mcp/cli.js place-media --file <image_or_video> [--mode auto|sandbox|ui] [--x 0] [--y 0] [--width 512]
  node .agents/mcp/adobe-express-mcp/cli.js modify --id <nodeId> [--x <n>] [--y <n>] [--opacity <0..1>] [--delete]
  node .agents/mcp/adobe-express-mcp/cli.js export --out <output.png|jpg|pdf|mp4> [--format png] [--range currentPage|entireDocument]
  node .agents/mcp/adobe-express-mcp/cli.js browser-brief [--template "<query>"] [--resize "<target>"] [--ai "<action1,action2>"] [--out <brief.md>]`);
    process.exit(0);
  }

  let res;
  switch (subcmd) {
    case "doctor":
      res = await doctor();
      break;
    case "ssl-setup":
      res = ensureLocalhostSsl({
        installTrustStore: parseBool(parsed.trust, false),
        forceRegenerate: parseBool(parsed.force, false)
      });
      break;
    case "setup":
      res = setupRuntime({
        forceInstall: parseBool(parsed["force-install"], false),
        verifyBuild: parseBool(parsed["verify-build"], true)
      });
      break;
    case "start":
      res = await startBridge({
        startAddonServer: !parseBool(parsed["no-addon-server"], false)
      });
      break;
    case "status":
      res = await getBridgeStatus();
      break;
    case "stop":
      res = await stopBridge();
      break;
    case "inspect":
      res = await inspectScene({
        maxDepth: parsed["max-depth"] !== undefined ? Number(parsed["max-depth"]) : 8,
        includeTextStyles: parseBool(parsed.styles, true)
      });
      break;
    case "set-text":
      if (parsed.updates) {
        const list = parseJsonArg(parsed.updates);
        res = await setText({ updates: Array.isArray(list) ? list : [list] });
      } else {
        res = await setText({
          id: parsed.id,
          textIndex: parsed.index !== undefined ? Number(parsed.index) : undefined,
          matchText: parsed.match,
          regex: parsed.regex,
          text: parsed.text,
          replaceSubstring: parseBool(parsed["replace-substring"], false),
          fontSize: parsed.size !== undefined ? Number(parsed.size) : undefined,
          colorHex: parsed.color,
          fontPostscriptName: parsed.font,
          x: parsed.x !== undefined ? Number(parsed.x) : undefined,
          y: parsed.y !== undefined ? Number(parsed.y) : undefined,
          opacity: parsed.opacity !== undefined ? Number(parsed.opacity) : undefined
        });
      }
      break;
    case "add-text":
      res = await addText({
        text: parsed.text || "New Text",
        x: parsed.x !== undefined ? Number(parsed.x) : undefined,
        y: parsed.y !== undefined ? Number(parsed.y) : undefined,
        fontSize: parsed.size !== undefined ? Number(parsed.size) : undefined,
        colorHex: parsed.color,
        fontPostscriptName: parsed.font,
        tag: parsed.tag
      });
      break;
    case "add-shape":
      res = await addShape({
        shapeType: parsed.type || "rectangle",
        x: parsed.x !== undefined ? Number(parsed.x) : undefined,
        y: parsed.y !== undefined ? Number(parsed.y) : undefined,
        width: parsed.width !== undefined ? Number(parsed.width) : undefined,
        height: parsed.height !== undefined ? Number(parsed.height) : undefined,
        fillHex: parsed.fill,
        strokeHex: parsed.stroke,
        strokeWidth: parsed["stroke-width"] !== undefined ? Number(parsed["stroke-width"]) : undefined,
        opacity: parsed.opacity !== undefined ? Number(parsed.opacity) : undefined,
        tag: parsed.tag
      });
      break;
    case "place-media":
      res = await placeMedia({
        filePath: parsed.file || parsed.path,
        mode: parsed.mode || "auto",
        x: parsed.x !== undefined ? Number(parsed.x) : undefined,
        y: parsed.y !== undefined ? Number(parsed.y) : undefined,
        width: parsed.width !== undefined ? Number(parsed.width) : undefined,
        height: parsed.height !== undefined ? Number(parsed.height) : undefined,
        title: parsed.title,
        tag: parsed.tag
      });
      break;
    case "modify":
      if (parsed.ops) {
        const list = parseJsonArg(parsed.ops);
        res = await modifyNodes({ operations: Array.isArray(list) ? list : [list] });
      } else {
        res = await modifyNodes({
          id: parsed.id,
          action: parseBool(parsed.delete, false) ? "delete" : "update",
          x: parsed.x !== undefined ? Number(parsed.x) : undefined,
          y: parsed.y !== undefined ? Number(parsed.y) : undefined,
          opacity: parsed.opacity !== undefined ? Number(parsed.opacity) : undefined,
          locked: parsed.locked !== undefined ? parseBool(parsed.locked, false) : undefined,
          rotationDegrees: parsed.rotate !== undefined ? Number(parsed.rotate) : undefined
        });
      }
      break;
    case "export":
      res = await exportRendition({
        outputPath: parsed.out || parsed.output,
        format: parsed.format,
        range: parsed.range || "currentPage",
        intent: parsed.intent || "export"
      });
      break;
    case "browser-brief":
      res = generateBrowserBrief({
        templateQuery: parsed.template || "",
        resizeTarget: parsed.resize || "",
        aiActions: parsed.ai ? String(parsed.ai).split(",").map((s) => s.trim()).filter(Boolean) : [],
        outputPath: parsed.out || null
      });
      break;
    default:
      res = { ok: false, error: `Unknown subcommand: ${subcmd}` };
  }

  console.log(JSON.stringify(res, null, 2));
  if (subcmd === "start" && res && res.ok && parseBool(parsed.foreground, false)) {
    const cleanup = async () => {
      try {
        await stopBridge();
      } catch (_) {}
      process.exit(0);
    };
    process.on("SIGINT", cleanup);
    process.on("SIGTERM", cleanup);
    setInterval(async () => {
      try {
        const st = await getBridgeStatus();
        if (!st || !st.daemonRunning) {
          process.exit(0);
        }
      } catch (_) {
        process.exit(0);
      }
    }, 2000);
    return;
  }
  process.exit(res && res.ok === false ? 1 : 0);
}

main().catch((err) => {
  console.error(JSON.stringify({ ok: false, error: err.message }, null, 2));
  process.exit(1);
});
