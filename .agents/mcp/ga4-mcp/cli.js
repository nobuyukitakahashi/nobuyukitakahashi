#!/usr/bin/env node
"use strict";

/**
 * Google Analytics 4 (GA4) Direct CLI Bridge
 * Works identically on Local PC (Windows/macOS) and Remote Agents (Linux VM).
 */

const fs = require("fs");
const path = require("path");
const { TOOLS_DEFINITION, handleToolCall, setupAuth } = require("./server");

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

function parseBool(val, defVal) {
  if (val === undefined) return defVal;
  const s = String(val).toLowerCase().trim();
  if (s === "true" || s === "1" || s === "yes") return true;
  if (s === "false" || s === "0" || s === "no") return false;
  return defVal;
}

function parseCsv(val) {
  if (!val) return undefined;
  return String(val)
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

function parseJsonArg(val, label) {
  if (!val) return undefined;
  try {
    return JSON.parse(val);
  } catch (err) {
    console.error(`Invalid JSON for --${label}: ${err.message}`);
    process.exit(1);
  }
}

function printUsage() {
  console.log(`Google Analytics 4 (GA4) Official API CLI

Usage:
  node .agents/mcp/ga4-mcp/cli.js auth-setup --key <service-account.json> [--default-property <PROPERTY_ID>]
  node .agents/mcp/ga4-mcp/cli.js status [--live]
  node .agents/mcp/ga4-mcp/cli.js properties [--page-size 200]
  node .agents/mcp/ga4-mcp/cli.js report [--property <ID>] [--start 28daysAgo] [--end yesterday] [--dimensions pagePath] [--metrics activeUsers,sessions,screenPageViews] [--limit 50] [--order-bys '<JSON>'] [--dimension-filter '<JSON>']
  node .agents/mcp/ga4-mcp/cli.js realtime [--property <ID>] [--dimensions unifiedScreenName] [--metrics activeUsers] [--limit 25]
  node .agents/mcp/ga4-mcp/cli.js metadata [--property <ID>] [--filter <keyword>] [--limit 50]
  node .agents/mcp/ga4-mcp/cli.js tools
  node .agents/mcp/ga4-mcp/cli.js call <tool_name> [--json '<JSON>' | --json-file <file.json>]
`);
}

async function main() {
  const parsed = parseArgs(process.argv.slice(2));
  const subcmd = parsed._[0];

  if (!subcmd || subcmd === "help" || parsed.help) {
    printUsage();
    process.exit(0);
  }

  let res;
  try {
    switch (subcmd) {
      case "tools": {
        res = {
          ok: true,
          count: TOOLS_DEFINITION.length,
          tools: TOOLS_DEFINITION.map((t) => ({ name: t.name, description: t.description }))
        };
        break;
      }
      case "auth-setup": {
        res = setupAuth({
          keyPath: parsed.key || parsed["key-file"] || parsed._[1],
          defaultPropertyId: parsed["default-property"] || parsed.property
        });
        break;
      }
      case "status": {
        res = await handleToolCall("get_ga4_status", {
          live: parseBool(parsed.live, false)
        });
        break;
      }
      case "properties": {
        res = await handleToolCall("list_ga4_properties", {
          page_size: parsed["page-size"] ? Number(parsed["page-size"]) : undefined
        });
        break;
      }
      case "report": {
        res = await handleToolCall("run_ga4_report", {
          property_id: parsed.property || parsed["property-id"],
          start_date: parsed.start || parsed["start-date"],
          end_date: parsed.end || parsed["end-date"],
          date_ranges: parseJsonArg(parsed["date-ranges"], "date-ranges"),
          dimensions: parseCsv(parsed.dimensions),
          metrics: parseCsv(parsed.metrics),
          dimension_filter: parseJsonArg(parsed["dimension-filter"], "dimension-filter"),
          metric_filter: parseJsonArg(parsed["metric-filter"], "metric-filter"),
          order_bys: parseJsonArg(parsed["order-bys"], "order-bys"),
          limit: parsed.limit ? Number(parsed.limit) : undefined,
          offset: parsed.offset ? Number(parsed.offset) : undefined,
          keep_empty_rows: parseBool(parsed["keep-empty-rows"], undefined),
          return_property_quota: parseBool(parsed.quota, undefined)
        });
        break;
      }
      case "realtime": {
        res = await handleToolCall("run_ga4_realtime_report", {
          property_id: parsed.property || parsed["property-id"],
          dimensions: parseCsv(parsed.dimensions),
          metrics: parseCsv(parsed.metrics),
          limit: parsed.limit ? Number(parsed.limit) : undefined
        });
        break;
      }
      case "metadata": {
        res = await handleToolCall("get_ga4_metadata", {
          property_id: parsed.property || parsed["property-id"],
          filter: parsed.filter || parsed._[1],
          limit: parsed.limit ? Number(parsed.limit) : undefined
        });
        break;
      }
      case "call": {
        const toolName = parsed._[1] || parsed.tool;
        if (!toolName) throw new Error("Tool name is required for `call`");
        const toolArgs = parsed["json-file"]
          ? JSON.parse(fs.readFileSync(path.resolve(parsed["json-file"]), "utf8").replace(/^\uFEFF/, ""))
          : parseJsonArg(parsed.json, "json") || {};
        res = await handleToolCall(toolName, toolArgs);
        break;
      }
      default: {
        if (TOOLS_DEFINITION.some((t) => t.name === subcmd)) {
          const toolArgs = parsed["json-file"]
            ? JSON.parse(fs.readFileSync(path.resolve(parsed["json-file"]), "utf8").replace(/^\uFEFF/, ""))
            : parseJsonArg(parsed.json, "json") || {};
          res = await handleToolCall(subcmd, toolArgs);
        } else {
          console.error(`Unknown subcommand: ${subcmd}`);
          printUsage();
          process.exit(1);
        }
      }
    }
  } catch (err) {
    res = { ok: false, error: String(err && err.message ? err.message : err) };
  }

  console.log(JSON.stringify(res, null, 2));
  process.exit(res && res.ok === false ? 1 : 0);
}

main();
