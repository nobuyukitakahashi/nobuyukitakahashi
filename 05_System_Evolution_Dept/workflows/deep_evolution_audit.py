# Dynamic Workflow for JIN Self-Evolution v2.1 (run_workflow)
# Invoked via run_workflow(ScriptPath=".../05_System_Evolution_Dept/workflows/deep_evolution_audit.py", Args={...})
# Token-saving delta-first architecture: consumes compact `delta_digest` (<2KB) instead of full 90KB state dumps,
# and optionally skips redundant web fan-out when `skip_if_no_delta=True` and zero external/internal delta exists.

import json

raw_sensor = args.get("sensor_summary", {})
compact_sensor = (
    raw_sensor.get("delta_digest", raw_sensor)
    if isinstance(raw_sensor, dict) and "delta_digest" in raw_sensor and "trajectory" not in raw_sensor
    else raw_sensor
)
sensor_summary = json.dumps(compact_sensor, ensure_ascii=False)
rejected_summary = json.dumps(args.get("rejected_proposals", []), ensure_ascii=False)
skip_if_no_delta = bool(args.get("skip_if_no_delta", False))

has_delta = True
if isinstance(raw_sensor, dict):
    dd = raw_sensor.get("delta_digest") if isinstance(raw_sensor.get("delta_digest"), dict) else raw_sensor
    if dd.get("has_actionable_delta") is False and not raw_sensor.get("trajectory_hotspots"):
        has_delta = False

if skip_if_no_delta and not has_delta:
    print(
        json.dumps(
            {
                "skipped_web_fanout": True,
                "executive_summary": "外部32フィード（5ピラー）＋AGY公式＋内部軌跡に新規差分がないため、4並列LLM検索をスキップしてトークン消費をゼロに抑制しました（[OPTIMAL: 変更なし]）。",
                "subtraction_candidates": [],
                "proposals": [],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
else:
    phase("1. Parallel 4-Pillar Upstream, Competitor Harness, Eval/Design/Blender & Trajectory Research")

    research_tasks = [
        {
            "role": "AGY, Google AI & Workspace Official Ecosystem Analyst",
            "prompt": (
                "Analyze the latest Google Antigravity, Google AI / DeepMind / Gemini / Labs / Marketing products "
                "(filtered high-signal blog.google + deepmind.google feeds), and Google Workspace official AI/CLI/MCP updates from this compact delta:\n"
                f"{sensor_summary}\n\n"
                "Focus ONLY on new/changed items (avoid re-summarizing unchanged baseline features to save tokens):\n"
                "1) New Antigravity features/commands/hooks/SDK/Orchestrator/Swarm capabilities and Marketplace plugins.\n"
                "2) New Gemini API / Models / Media tools (Interactions API, Transcribe / Live, Decision, Nano Banana, Veo / Flow, Lyria, NotebookLM) mapped via `matched_skills`.\n"
                "3) New Google Workspace official integrations (gwscli, *mcp.googleapis.com).\n"
                "4) Native Supersession: custom JIN workarounds/rules now replaceable by native AGY features.\n"
                "Return concise, factual, implementation-ready bullet points in Japanese."
            ),
        },
        {
            "role": "Rival Harnesses & Protocols Researcher (Claude / Grok / Codex / Cursor / Factory)",
            "prompt": (
                "Using `external_learning_added` (pillar='harness') in this delta plus targeted web verification:\n"
                f"{sensor_summary}\n\n"
                "Investigate concrete harness mechanisms across:\n"
                "1) Anthropic Claude Code (Lifecycle Hooks, Context Rot prevention, Auto-compact protection, Subagent isolation).\n"
                "2) xAI Grok Build (`xai-org/grok-build` Rust OSS harness, Plan-Search-Build loop, permission boundaries) & Agent Client Protocol (`agentclientprotocol.com` ACP).\n"
                "3) OpenAI Codex CLI (`openai/codex`, Map & Gates, deterministic CI/security backpressure) & Cursor (Dynamic Context Discovery, Bugbot).\n"
                "4) Software Factories & Harness Architecture: Cognition Devin, Factory.ai (Agent Readiness), Sourcegraph Amp, OpenHands, LangChain DeepAgents, Martin Fowler (Guides & Sensors), HumanLayer `12-Factor Agents`.\n"
                "Extract ONLY deterministic, token-efficient mechanisms translatable to JIN scripts/hooks/references without bloating always-on AGENTS.md.\n"
                "Return concise bullet points in Japanese."
            ),
        },
        {
            "role": "Accuracy Evals, Design/Creative Craft & Blender 5.x Researcher",
            "prompt": (
                "Using `external_learning_added` (pillars: 'accuracy_eval', 'design_craft', 'blender_nodes', 'creative_craft') in this delta plus targeted web verification:\n"
                f"{sensor_summary}\n\n"
                "Extract concrete, deterministic upgrades & production-ready craft techniques across 4 specialized domains:\n"
                "1) Accuracy & Eval Engineering: Hamel Husain (`hamel.dev` Error Analysis), Eugene Yan (`eugeneyan.com`), Terminal-Bench (`tbench.ai`), τ-bench, UK AISI Inspect AI, Promptfoo — deterministic completion gates & anti-hallucination verifiers.\n"
                "2) Design Engineering & Anti-Slop Craft: Vercel Web Interface Guidelines (`vercel-labs/agent-skills`), Rauno Freiberg (`interfaces.rauno.me`), Emil Kowalski (`emilkowalski/skills`, <350ms motion/spring physics), Linear Method, Impeccable (`impeccable.style` 0-token slop detectors). (NEVER execute untrusted `skills.sh` npx installers; extract pure audit rules into `design_radar.py` / `verify_layout_geometry.py`).\n"
                "3) Blender 5.x Procedural Node Engineering: `code.blender.org`, `nodebpy`, `NodeToPython`, `MolecularNodes` — Geometry/Shader/Compositor node code-generation patterns (SDF, Volume Grid, XPBD, Gaussian Splatting) for `inspect_node_trees.py` & `procedural-nodes-5x.md`.\n"
                "4) Creative Craft & Visual Expression (`creative_craft`: Codrops WebGL/WebGPU, Maxime Heckel Shaders/Lighting, Sakugablog Animation/Camera Studies, Stash Media Motion Direction, Simon Schreibt Game Art Tricks, RealTimeVFX, CG Channel, BlenderNation) — distill concrete visual/motion/shader/VFX/3DCG techniques directly reusable in `design-system`, `blender`, `moho`, `aftereffects`, `davinci` (strictly skip generic news or job posts).\n"
                "Return concise bullet points in Japanese."
            ),
        },
        {
            "role": "JIN Trajectory, Token-Waste & Dormancy Analyst",
            "prompt": (
                "Analyze JIN's internal trajectory mining & context budget metrics from this sensor payload:\n"
                f"{sensor_summary}\n\n"
                "Identify:\n"
                "1) Recurring command/tool failure, retry loop, or token-waste patterns preventable via 0-token deterministic scripts/hooks.\n"
                "2) Dormant skills or verbose frontmatter/rules/ledgers eligible for consolidation or `references/` extraction.\n"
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
        "Synthesize the 4 research reports below into a strict, high-ROI, token-frugal improvement plan.\n\n"
        "RULES:\n"
        "1) NEVER re-propose items listed in rejected_proposals unless revisit_when is met:\n"
        f"{rejected_summary}\n"
        "2) ZERO-NET-BLOAT & TOKEN FRUGALITY LAW: Always-on rules have a strict target <= 38,500B (<= 12,000 tokens). "
        "Prefer encoding new learnings into 0-idle-token deterministic scripts (`check_upstream_radar.py`, `design_radar.py audit-craft`, `verify_layout_geometry.py`, `inspect_node_trees.py`) or lazy-loaded skill `references/` (Tier 1). "
        "Any byte added to AGENTS.md must specify an equal/greater subtraction.\n"
        "3) SUPPLY-CHAIN SAFETY: Never import external agent skills via blind `npx skills add`; extract audited rules into JIN's own scripts/references.\n"
        "4) Classify strictly: Tier 0 (state/link/archive), Tier 1 (skill reference/script/non-breaking hook), Tier 2 (core AGENTS.md / safety cap / skill removal).\n"
        "5) Output maximum 5 highest-ROI proposals in Japanese.\n\n"
        f"--- Report 1 (AGY & Google Official) ---\n{findings[0]}\n\n"
        f"--- Report 2 (Rival Harnesses: Claude / Grok Build / ACP / Codex / Cursor / Factory) ---\n{findings[1]}\n\n"
        f"--- Report 3 (Accuracy Evals / Design Engineering / Blender 5.x Nodes) ---\n{findings[2]}\n\n"
        f"--- Report 4 (JIN Internal Trajectory & Token Frugality) ---\n{findings[3]}\n",
        schema=proposal_schema,
        role="Meta-Harness Synthesizer",
        model="inherit",
    )

    print(json.dumps(synthesis, ensure_ascii=False, indent=2))
