#!/usr/bin/env node
/**
 * Google AdSense Management API v2 CLI Bridge
 *
 * Usage:
 *   node .agents/mcp/adsense-mcp/cli.js status [--live]
 *   node .agents/mcp/adsense-mcp/cli.js auth-setup (--reuse-gemini-notebook | --client-secret <json>) [--write] [--default-account <pub-xxxx>]
 *   node .agents/mcp/adsense-mcp/cli.js login [--write] [--port 0] [--no-open]
 *   node .agents/mcp/adsense-mcp/cli.js accounts
 *   node .agents/mcp/adsense-mcp/cli.js sites [--account <pub-xxxx>]
 *   node .agents/mcp/adsense-mcp/cli.js adclients [--account <pub-xxxx>]
 *   node .agents/mcp/adsense-mcp/cli.js adunits [--account <pub-xxxx>] [--adclient <id>]
 *   node .agents/mcp/adsense-mcp/cli.js adcode [--account <pub-xxxx>] [--adclient <id>] [--adunit <id>] [--adblocking]
 *   node .agents/mcp/adsense-mcp/cli.js report [--date-range LAST_30_DAYS | --start YYYY-MM-DD --end YYYY-MM-DD] [--dimensions DATE] [--metrics ESTIMATED_EARNINGS,PAGE_VIEWS] [--filter DOMAIN_NAME==example.com] [--order -ESTIMATED_EARNINGS] [--limit 100] [--currency JPY]
 *   node .agents/mcp/adsense-mcp/cli.js alerts [--account <pub-xxxx>] [--lang ja]
 *   node .agents/mcp/adsense-mcp/cli.js policy-issues [--account <pub-xxxx>]
 *   node .agents/mcp/adsense-mcp/cli.js payments [--account <pub-xxxx>]
 *   node .agents/mcp/adsense-mcp/cli.js check-ads-txt --url <https://example.com> [--pub <pub-xxxx>]
 */

"use strict";

const {
  saveOAuthClientConfig,
  runOAuthLoginFlow,
  getAdsenseStatus,
  listAdsenseAccounts,
  listAdsenseSites,
  listAdsenseAdClients,
  listAdsenseAdUnits,
  getAdsenseAdCode,
  runAdsenseReport,
  listAdsenseAlerts,
  listAdsensePolicyIssues,
  listAdsensePayments,
  checkAdsenseAdsTxt
} = require("./server.js");

function parseArgs(argv) {
  const args = { _: [], filter: [] };
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i];
    if (token.startsWith("--")) {
      const key = token.slice(2);
      const next = argv[i + 1];
      if (next !== undefined && !next.startsWith("--")) {
        if (key === "filter") args.filter.push(next);
        else args[key] = next;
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

function parseBool(val, defaultVal = false) {
  if (val === undefined) return defaultVal;
  const s = String(val).toLowerCase().trim();
  if (s === "true" || s === "1" || s === "yes") return true;
  if (s === "false" || s === "0" || s === "no") return false;
  return defaultVal;
}

function parseList(val, fallback) {
  if (!val) return fallback;
  return String(val).split(",").map((s) => s.trim()).filter(Boolean);
}

function printUsage() {
  console.log(`Google AdSense Management API v2 CLI Bridge
Usage:
  node .agents/mcp/adsense-mcp/cli.js status [--live]
  node .agents/mcp/adsense-mcp/cli.js auth-setup (--reuse-gemini-notebook | --client-secret <json>) [--write] [--default-account <pub-xxxx>]
  node .agents/mcp/adsense-mcp/cli.js login [--write] [--port 0] [--no-open]
  node .agents/mcp/adsense-mcp/cli.js accounts
  node .agents/mcp/adsense-mcp/cli.js sites [--account <pub-xxxx>]
  node .agents/mcp/adsense-mcp/cli.js adclients [--account <pub-xxxx>]
  node .agents/mcp/adsense-mcp/cli.js adunits [--account <pub-xxxx>] [--adclient <id>]
  node .agents/mcp/adsense-mcp/cli.js adcode [--account <pub-xxxx>] [--adclient <id>] [--adunit <id>] [--adblocking]
  node .agents/mcp/adsense-mcp/cli.js report [--date-range LAST_30_DAYS | --start YYYY-MM-DD --end YYYY-MM-DD] [--dimensions DATE] [--metrics ESTIMATED_EARNINGS,PAGE_VIEWS] [--filter expr] [--order -ESTIMATED_EARNINGS] [--limit 100] [--currency JPY]
  node .agents/mcp/adsense-mcp/cli.js alerts [--account <pub-xxxx>] [--lang ja]
  node .agents/mcp/adsense-mcp/cli.js policy-issues [--account <pub-xxxx>]
  node .agents/mcp/adsense-mcp/cli.js payments [--account <pub-xxxx>]
  node .agents/mcp/adsense-mcp/cli.js check-ads-txt --url <https://example.com> [--pub <pub-xxxx>]`);
}

async function main() {
  const parsed = parseArgs(process.argv.slice(2));
  const subcmd = parsed._[0];

  if (!subcmd || subcmd === "help" || parsed.help) {
    printUsage();
    process.exit(0);
  }

  let res;
  switch (subcmd) {
    case "status":
      res = await getAdsenseStatus({
        live_check: parseBool(parsed.live || parsed["live-check"], false)
      });
      break;

    case "auth-setup":
      res = saveOAuthClientConfig({
        client_secret_path: parsed["client-secret"] || parsed.file,
        client_id: parsed["client-id"],
        client_secret: parsed.secret,
        project_id: parsed.project || parsed["project-id"],
        default_account: parsed["default-account"] || parsed.account,
        write_access: parsed.write !== undefined ? parseBool(parsed.write, false) : undefined,
        reuse_gemini_notebook: parseBool(parsed["reuse-gemini-notebook"], false)
      });
      break;

    case "login":
      res = await runOAuthLoginFlow({
        write_access: parsed.write !== undefined ? parseBool(parsed.write, false) : undefined,
        port: parsed.port ? Number(parsed.port) : 0,
        open_browser: !parseBool(parsed["no-open"], false),
        timeout_ms: (parsed.timeout ? Number(parsed.timeout) : 180) * 1000
      });
      break;

    case "accounts":
      res = await listAdsenseAccounts({
        page_size: parsed["page-size"] ? Number(parsed["page-size"]) : 50,
        page_token: parsed["page-token"]
      });
      break;

    case "sites":
      res = await listAdsenseSites({
        account: parsed.account,
        page_size: parsed["page-size"] ? Number(parsed["page-size"]) : 100,
        page_token: parsed["page-token"]
      });
      break;

    case "adclients":
      res = await listAdsenseAdClients({
        account: parsed.account,
        page_size: parsed["page-size"] ? Number(parsed["page-size"]) : 50,
        page_token: parsed["page-token"]
      });
      break;

    case "adunits":
      res = await listAdsenseAdUnits({
        account: parsed.account,
        adclient: parsed.adclient,
        page_size: parsed["page-size"] ? Number(parsed["page-size"]) : 100,
        page_token: parsed["page-token"]
      });
      break;

    case "adcode":
      res = await getAdsenseAdCode({
        account: parsed.account,
        adclient: parsed.adclient,
        adunit: parsed.adunit,
        include_adblocking_tag: parseBool(parsed.adblocking, false)
      });
      break;

    case "report":
      res = await runAdsenseReport({
        account: parsed.account,
        date_range: parsed["date-range"],
        start_date: parsed.start,
        end_date: parsed.end,
        dimensions: parseList(parsed.dimensions, ["DATE"]),
        metrics: parseList(parsed.metrics, ["ESTIMATED_EARNINGS", "PAGE_VIEWS", "IMPRESSIONS", "CLICKS", "PAGE_VIEWS_RPM", "PAGE_VIEWS_CTR"]),
        filters: parsed.filter,
        order_by: parseList(parsed.order || parsed["order-by"], []),
        limit: parsed.limit ? Number(parsed.limit) : 100,
        currency_code: parsed.currency,
        reporting_time_zone: parsed.tz || "ACCOUNT_TIME_ZONE"
      });
      break;

    case "alerts":
      res = await listAdsenseAlerts({
        account: parsed.account,
        language_code: parsed.lang || "ja"
      });
      break;

    case "policy-issues":
      res = await listAdsensePolicyIssues({
        account: parsed.account,
        page_size: parsed["page-size"] ? Number(parsed["page-size"]) : 100,
        page_token: parsed["page-token"]
      });
      break;

    case "payments":
      res = await listAdsensePayments({ account: parsed.account });
      break;

    case "check-ads-txt":
      res = await checkAdsenseAdsTxt({
        site_url: parsed.url || parsed._[1],
        account: parsed.account,
        publisher_id: parsed.pub || parsed["publisher-id"]
      });
      break;

    default:
      console.error(`Unknown subcommand: ${subcmd}`);
      printUsage();
      process.exit(1);
  }

  console.log(JSON.stringify(res, null, 2));
  if (res && res.ok === false) process.exit(1);
}

main().catch((err) => {
  console.error(JSON.stringify({ ok: false, error: String(err.message || err) }, null, 2));
  process.exit(1);
});
