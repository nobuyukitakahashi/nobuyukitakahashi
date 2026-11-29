#!/usr/bin/env node
/**
 * Google Ads API (v26 REST) CLI Bridge
 *
 * Usage:
 *   node .agents/mcp/google-ads-mcp/cli.js status [--live]
 *   node .agents/mcp/google-ads-mcp/cli.js auth-setup (--reuse-gemini-notebook | --client-secret <json>) [--customer-id 4228013006] [--login-customer-id <mcc>] [--max-daily-budget 10000] [--api-version v26]
 *   node .agents/mcp/google-ads-mcp/cli.js login [--port 0] [--no-open] [--timeout 240]
 *   node .agents/mcp/google-ads-mcp/cli.js accounts [--no-details]
 *   node .agents/mcp/google-ads-mcp/cli.js gaql --query "SELECT campaign.id, campaign.name FROM campaign LIMIT 20" [--customer-id <id>]
 *   node .agents/mcp/google-ads-mcp/cli.js campaigns [--customer-id <id>] [--date-range LAST_30_DAYS] [--include-removed]
 *   node .agents/mcp/google-ads-mcp/cli.js youtube-report [--date-range LAST_30_DAYS | --start YYYY-MM-DD --end YYYY-MM-DD] [--breakdown campaign|adgroup|date|device]
 *   node .agents/mcp/google-ads-mcp/cli.js adgroups [--campaign-id <id>]
 *   node .agents/mcp/google-ads-mcp/cli.js ads [--campaign-id <id>]
 *   node .agents/mcp/google-ads-mcp/cli.js set-campaign-status --campaign-id <id> --status ENABLED|PAUSED [--validate-only]
 *   node .agents/mcp/google-ads-mcp/cli.js set-adgroup-status --adgroup-id <id> --status ENABLED|PAUSED [--validate-only]
 *   node .agents/mcp/google-ads-mcp/cli.js update-budget (--campaign-id <id> | --budget-rn <rn>) --daily-budget <JPY> [--validate-only]
 *   node .agents/mcp/google-ads-mcp/cli.js create-youtube-campaign --name "<title>" --daily-budget <JPY> [--adgroup-name "<ag>"] [--target-cpa <JPY>] [--validate-only]
 *   node .agents/mcp/google-ads-mcp/cli.js set-limits [--max-daily-budget <JPY>] [--customer-id <id>] [--api-version v26]
 */

"use strict";

const {
  saveOAuthClientConfig,
  runOAuthLoginFlow,
  getGoogleAdsStatus,
  listGoogleAdsAccounts,
  queryGoogleAdsGaql,
  listGoogleAdsCampaigns,
  getYoutubeAdsReport,
  listGoogleAdsAdGroups,
  listGoogleAdsAds,
  setCampaignStatus,
  setAdGroupStatus,
  updateCampaignBudget,
  createYoutubeDemandGenCampaign,
  setSafetyLimits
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

function parseBool(val, defaultVal = false) {
  if (val === undefined) return defaultVal;
  const s = String(val).toLowerCase().trim();
  if (s === "true" || s === "1" || s === "yes") return true;
  if (s === "false" || s === "0" || s === "no") return false;
  return defaultVal;
}

function printUsage() {
  console.log(`Google Ads API (v26 REST) CLI Bridge
Usage:
  node .agents/mcp/google-ads-mcp/cli.js status [--live]
  node .agents/mcp/google-ads-mcp/cli.js auth-setup (--reuse-gemini-notebook | --client-secret <json>) [--customer-id 4228013006] [--max-daily-budget 10000]
  node .agents/mcp/google-ads-mcp/cli.js login [--port 0] [--no-open] [--timeout 240]
  node .agents/mcp/google-ads-mcp/cli.js accounts [--no-details]
  node .agents/mcp/google-ads-mcp/cli.js gaql --query "<GAQL>" [--customer-id <id>]
  node .agents/mcp/google-ads-mcp/cli.js campaigns [--customer-id <id>] [--date-range LAST_30_DAYS]
  node .agents/mcp/google-ads-mcp/cli.js youtube-report [--date-range LAST_30_DAYS | --start YYYY-MM-DD --end YYYY-MM-DD] [--breakdown campaign|adgroup|date|device]
  node .agents/mcp/google-ads-mcp/cli.js adgroups [--campaign-id <id>]
  node .agents/mcp/google-ads-mcp/cli.js ads [--campaign-id <id>]
  node .agents/mcp/google-ads-mcp/cli.js set-campaign-status --campaign-id <id> --status ENABLED|PAUSED [--validate-only]
  node .agents/mcp/google-ads-mcp/cli.js set-adgroup-status --adgroup-id <id> --status ENABLED|PAUSED [--validate-only]
  node .agents/mcp/google-ads-mcp/cli.js update-budget (--campaign-id <id> | --budget-rn <rn>) --daily-budget <JPY> [--validate-only]
  node .agents/mcp/google-ads-mcp/cli.js create-youtube-campaign --name "<title>" --daily-budget <JPY> [--adgroup-name "<ag>"] [--target-cpa <JPY>] [--validate-only]
  node .agents/mcp/google-ads-mcp/cli.js set-limits [--max-daily-budget <JPY>] [--customer-id <id>] [--api-version v26]`);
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
      res = await getGoogleAdsStatus({
        live_check: parseBool(parsed.live || parsed["live-check"], false)
      });
      break;

    case "auth-setup":
      res = saveOAuthClientConfig({
        client_secret_path: parsed["client-secret"] || parsed.file,
        client_id: parsed["client-id"],
        client_secret: parsed.secret,
        project_id: parsed.project || parsed["project-id"],
        customer_id: parsed["customer-id"] || parsed.customer,
        login_customer_id: parsed["login-customer-id"],
        max_daily_budget: parsed["max-daily-budget"] !== undefined ? Number(parsed["max-daily-budget"]) : undefined,
        api_version: parsed["api-version"],
        reuse_gemini_notebook: parseBool(parsed["reuse-gemini-notebook"], false)
      });
      break;

    case "login":
      res = await runOAuthLoginFlow({
        port: parsed.port ? Number(parsed.port) : 0,
        open_browser: !parseBool(parsed["no-open"], false),
        timeout_ms: (parsed.timeout ? Number(parsed.timeout) : 240) * 1000
      });
      break;

    case "accounts":
      res = await listGoogleAdsAccounts({
        include_details: !parseBool(parsed["no-details"], false)
      });
      break;

    case "gaql":
      res = await queryGoogleAdsGaql({
        customer_id: parsed["customer-id"] || parsed.customer,
        query: parsed.query || parsed._[1],
        page_size: parsed["page-size"] ? Number(parsed["page-size"]) : 100,
        page_token: parsed["page-token"],
        login_customer_id: parsed["login-customer-id"]
      });
      break;

    case "campaigns":
      res = await listGoogleAdsCampaigns({
        customer_id: parsed["customer-id"] || parsed.customer,
        include_removed: parseBool(parsed["include-removed"], false),
        date_range: parsed["date-range"] || "LAST_30_DAYS",
        login_customer_id: parsed["login-customer-id"]
      });
      break;

    case "youtube-report":
      res = await getYoutubeAdsReport({
        customer_id: parsed["customer-id"] || parsed.customer,
        date_range: parsed["date-range"] || "LAST_30_DAYS",
        start_date: parsed.start,
        end_date: parsed.end,
        breakdown: parsed.breakdown || "campaign",
        limit: parsed.limit ? Number(parsed.limit) : 100,
        login_customer_id: parsed["login-customer-id"]
      });
      break;

    case "adgroups":
      res = await listGoogleAdsAdGroups({
        customer_id: parsed["customer-id"] || parsed.customer,
        campaign_id: parsed["campaign-id"],
        include_removed: parseBool(parsed["include-removed"], false),
        login_customer_id: parsed["login-customer-id"]
      });
      break;

    case "ads":
      res = await listGoogleAdsAds({
        customer_id: parsed["customer-id"] || parsed.customer,
        campaign_id: parsed["campaign-id"],
        login_customer_id: parsed["login-customer-id"]
      });
      break;

    case "set-campaign-status":
      res = await setCampaignStatus({
        customer_id: parsed["customer-id"] || parsed.customer,
        campaign_id: parsed["campaign-id"],
        status: parsed.status,
        validate_only: parseBool(parsed["validate-only"], false),
        login_customer_id: parsed["login-customer-id"]
      });
      break;

    case "set-adgroup-status":
      res = await setAdGroupStatus({
        customer_id: parsed["customer-id"] || parsed.customer,
        adgroup_id: parsed["adgroup-id"],
        status: parsed.status,
        validate_only: parseBool(parsed["validate-only"], false),
        login_customer_id: parsed["login-customer-id"]
      });
      break;

    case "update-budget":
      res = await updateCampaignBudget({
        customer_id: parsed["customer-id"] || parsed.customer,
        campaign_id: parsed["campaign-id"],
        budget_resource_name: parsed["budget-rn"],
        daily_budget: Number(parsed["daily-budget"]),
        validate_only: parseBool(parsed["validate-only"], false),
        login_customer_id: parsed["login-customer-id"]
      });
      break;

    case "create-youtube-campaign":
      res = await createYoutubeDemandGenCampaign({
        customer_id: parsed["customer-id"] || parsed.customer,
        name: parsed.name,
        daily_budget: Number(parsed["daily-budget"]),
        target_cpa: parsed["target-cpa"] !== undefined ? Number(parsed["target-cpa"]) : undefined,
        adgroup_name: parsed["adgroup-name"],
        youtube_in_stream: parsed["in-stream"] !== undefined ? parseBool(parsed["in-stream"], true) : true,
        youtube_in_feed: parsed["in-feed"] !== undefined ? parseBool(parsed["in-feed"], true) : true,
        youtube_shorts: parsed.shorts !== undefined ? parseBool(parsed.shorts, true) : true,
        validate_only: parseBool(parsed["validate-only"], false),
        login_customer_id: parsed["login-customer-id"]
      });
      break;

    case "set-limits":
      res = setSafetyLimits({
        max_daily_budget: parsed["max-daily-budget"] !== undefined ? Number(parsed["max-daily-budget"]) : undefined,
        default_customer_id: parsed["customer-id"] || parsed.customer,
        login_customer_id: parsed["login-customer-id"],
        api_version: parsed["api-version"]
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
