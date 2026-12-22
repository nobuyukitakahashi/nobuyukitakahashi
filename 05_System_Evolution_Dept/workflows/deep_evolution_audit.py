# Dynamic Workflow for JIN Self-Evolution v2.0 (run_workflow)
# Invoked via run_workflow(ScriptPath=".../05_System_Evolution_Dept/workflows/deep_evolution_audit.py", Args={...})

import json

sensor_summary = json.dumps(args.get("sensor_summary", {}), ensure_ascii=False)
rejected_summary = json.dumps(args.get("rejected_proposals", []), ensure_ascii=False)

phase("1. Parallel Upstream & Competitor Harness Research")

research_tasks = [
    {
        "role": "AGY, Google AI & Workspace Official Ecosystem Analyst",
        "prompt": (
            "Analyze the latest Google Antigravity, Google AI / DeepMind / Gemini / Labs / Marketing products (filtered high-signal blog.google + deepmind.google feeds), "
            "and Google Workspace official AI/CLI/MCP ecosystem updates based on this sensor diff:\n"
            f"{sensor_summary}\n\n"
            "Search antigravity.google docs, developers.googleblog.com, deepmind.google/blog/, and the high-signal `blog_google_added` / `blog_google_latest` URLs "
            "(each pre-mapped with `matched_skills`). Greedily extract concrete technical learnings while ignoring PR fluff:\n"
            "1) New official Antigravity features/commands/hooks/SDK/Orchestrator/Swarm capabilities, AI plan/quota benefits, and Marketplace plugins.\n"
            "2) New Gemini API / Models / Labs / Marketing capabilities (e.g., Interactions API `system_input` cache-preserving updates, "
            "Gemini Transcribe / Live audio models, Nano Banana / Google Flow / Veo / Lyria media tools, NotebookLM, Chrome Skills, "
            "Workspace x Adobe integrations, GA4 / Google Ads / AdSense AI tools) and specify exactly how each mapped JIN skill (`matched_skills`) or CLI script should adopt them.\n"
            "3) New Google Workspace official integrations (gwscli updates, *mcp.googleapis.com official MCP servers).\n"
            "4) Native Supersession: which custom workarounds or verbose rules in JIN can now be replaced or simplified by official tools.\n"
            "Return concise, factual, implementation-ready bullet points in Japanese (no speculation; verify model IDs/APIs)."
        ),
    },
    {
        "role": "Claude Code Harness Benchmark Researcher",
        "prompt": (
            "Search the web for the latest 2026 Anthropic Claude Code and Agent Harness engineering best practices "
            "(Lifecycle Hooks, Context Rot prevention / Auto-compact protection, Immutable Test Invariants, Memory discipline, Subagent isolation).\n"
            "Extract ONLY concrete mechanisms that can be deterministically translated onto Antigravity's real primitives "
            "(PreToolUse/PostToolUse/SessionStart/Stop hooks, Progressive Disclosure skills, run_workflow, workspace='share').\n"
            "Return concise bullet points in Japanese."
        ),
    },
    {
        "role": "Cursor & Codex Harness Benchmark Researcher",
        "prompt": (
            "Search the web for the latest 2026 Cursor (Scoped Rules, Background Agents, Automations, Bugbot Autofix), "
            "OpenAI Codex CLI (AGENTS.md, Self-Harness, Trajectory Mining, Regression Evals), and broader Harness Engineering "
            "(deterministic Hook guardrails, test-tampering prevention, long-horizon context degradation defenses).\n"
            "Extract ONLY high-ROI mechanisms translatable to Antigravity without bloating always-on rules.\n"
            "Return concise bullet points in Japanese."
        ),
    },
    {
        "role": "JIN Trajectory & Dormancy Analyst",
        "prompt": (
            "Analyze JIN's internal trajectory mining & context budget metrics from this sensor payload:\n"
            f"{sensor_summary}\n\n"
            "Identify:\n"
            "1) Top recurring command/tool failure or hang patterns that can be prevented via script/hook/skill fixes.\n"
            "2) Dormant skills or verbose frontmatter/rules that are candidates for consolidation or references/ extraction.\n"
            "Return concise bullet points in Japanese."
        ),
    },
]

findings = await parallel(
    research_tasks,
    lambda item: agent(
        item["prompt"],
        schema={"type": "string"},
        role=item["role"],
        model="flash",
    ),
)

phase("2. Zero-Net-Bloat Meta-Evaluation & Proposal Synthesis")

proposal_schema = {
    "type": "object",
    "properties": {
        "executive_summary": {"type": "string"},
        "subtraction_candidates": {
            "type": "array",
            "items": {"type": "string"},
        },
        "proposals": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "tier": {"type": "string", "enum": ["Tier 0", "Tier 1", "Tier 2"]},
                    "title": {"type": "string"},
                    "source_axis": {"type": "string"},
                    "target_files": {"type": "array", "items": {"type": "string"}},
                    "token_budget_impact": {"type": "string"},
                    "rationale_and_design": {"type": "string"},
                },
                "required": ["id", "tier", "title", "source_axis", "target_files", "token_budget_impact", "rationale_and_design"],
            },
        },
    },
    "required": ["executive_summary", "subtraction_candidates", "proposals"],
}

synthesis = await agent(
    "You are JIN's Meta-Harness Architect (05_System_Evolution_Dept).\n"
    "Synthesize the 4 research reports below into a strict, high-ROI improvement plan.\n\n"
    "RULES:\n"
    "1) NEVER re-propose items listed in rejected_proposals unless revisit_when is met:\n"
    f"{rejected_summary}\n"
    "2) ZERO-NET-BLOAT LAW: Always-on rules have a 20,000-token aggregate budget (target <= 38,500B). "
    "Any proposal that adds bytes to AGENTS.md must specify an equal/greater subtraction or move details into skill references/.\n"
    "3) GREEDY SKILL ADOPTION WITHOUT BLOAT: Proactively adopt high-ROI upstream capabilities from `deepmind.google` / `blog.google` / `developers.googleblog.com` / AGY docs "
    "into deterministic scripts (`.py`/`.js`) or skill `references/` (Tier 1) so JIN continuously upgrades its capabilities at zero always-on token cost.\n"
    "4) Classify strictly: Tier 0 (state/link/archive), Tier 1 (skill/script/non-breaking hook), Tier 2 (core AGENTS.md / safety cap / skill removal).\n"
    "5) Output maximum 5 highest-ROI proposals in Japanese.\n\n"
    f"--- Report 1 (AGY Official) ---\n{findings[0]}\n\n"
    f"--- Report 2 (Claude Code) ---\n{findings[1]}\n\n"
    f"--- Report 3 (Cursor & Codex) ---\n{findings[2]}\n\n"
    f"--- Report 4 (JIN Internal Trajectory) ---\n{findings[3]}\n",
    schema=proposal_schema,
    role="Meta-Harness Synthesizer",
    model="inherit",
)

print(json.dumps(synthesis, ensure_ascii=False, indent=2))
