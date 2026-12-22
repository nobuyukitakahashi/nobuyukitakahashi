#!/usr/bin/env python3
"""
Google AI Media & SDK Capability Radar (ai_capability_radar.py)
===============================================================
Zero-dependency cross-platform CLI (Windows / macOS / Linux) that continuously
detects official Google AI updates for:
- Gemini Live Models API (`v1beta/models`): Nano Banana, Gemini Omni, Veo, TTS, Lyria, Gemini 4
- PyPI `google-genai` SDK releases vs local repo minimum requirements
- Local repo implementation coverage (`banana_image.py`, `gemini_video.py`, `flow_bridge.py`, `sync_pc_env.ps1`)

Classifies detected deltas into:
- Tier 1 (safe deterministic auto-apply): SDK min bump, new GA model IDs, deprecated exclusions
- Tier 2 (branch implementation + QA review): new model families, new API tasks/parameters, UI modes
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys
import urllib.request
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
PYPI_GENAI_URL = "https://pypi.org/pypi/google-genai/json"
NOTEBOOK_DISCOVERY_URLS = (
    "https://notebook.googleapis.com/$discovery/rest?version=v1",
    "https://notebook.googleapis.com/$discovery/rest?version=v1beta",
    "https://notebook.googleapis.com/$discovery/rest?version=v1alpha",
)

MEDIA_FAMILIES: dict[str, tuple[str, ...]] = {
    "nano_banana": ("nano-banana",),
    "omni_video": ("gemini-omni-",),
    "veo_video": ("veo-",),
    "tts": ("-tts",),
    "transcribe_audio": ("transcribe",),
    "live_audio": ("-live",),
    "lyria_music": ("lyria-",),
    "decision": ("gemini-decision-",),
    "gemini_4": ("gemini-4-", "gemini-helium"),
}


def sanitize_text(msg: str) -> str:
    out = re.sub(r"(key=)[^&\s\"']+", r"\1[REDACTED]", str(msg))
    key = os.environ.get("GEMINI_API_KEY", "")
    if key and len(key) >= 8 and key in out:
        out = out.replace(key, "[REDACTED]")
    return out


def find_repo_root(start: Path | None = None) -> Path | None:
    roots = [start or Path(__file__).resolve().parent, Path.cwd()]
    for base in roots:
        for cand in (base, *base.parents):
            if (cand / ".agents" / "scripts" / "banana_image.py").is_file():
                return cand
    env_root = os.environ.get("NOBUYUKI_REPO_ROOT", "").strip()
    if env_root and (Path(env_root) / ".agents").is_dir():
        return Path(env_root).resolve()
    return None


def default_snapshot_path(repo_root: Path | None = None) -> Path:
    root = repo_root or find_repo_root()
    if root:
        return root / "05_System_Evolution_Dept" / "state" / "ai_capability_snapshot.json"
    return Path.home() / ".gemini" / "cache" / "ai_capability_snapshot.json"


def parse_version_tuple(ver: str | None) -> tuple[int, ...]:
    if not ver:
        return (0, 0, 0)
    nums = [int(x) for x in re.findall(r"\d+", str(ver))[:3]]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums)


def classify_models(model_ids: list[str]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {k: [] for k in MEDIA_FAMILIES}
    for raw in sorted(set(model_ids)):
        mid = raw[len("models/"):] if raw.startswith("models/") else raw
        low = mid.lower()
        for fam, needles in MEDIA_FAMILIES.items():
            if any(n in low for n in needles):
                grouped[fam].append(mid)
    return grouped


def fetch_live_gemini_models(api_key: str, timeout_sec: int = 15) -> list[str]:
    url: str | None = f"{GEMINI_API_BASE}/models?pageSize=200"
    models: list[str] = []
    while url:
        req = urllib.request.Request(
            url,
            headers={"x-goog-api-key": api_key, "Accept": "application/json"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for item in data.get("models") or []:
            name = str((item or {}).get("name") or "")
            if name:
                models.append(name[len("models/"):] if name.startswith("models/") else name)
        tok = data.get("nextPageToken")
        url = f"{GEMINI_API_BASE}/models?pageSize=200&pageToken={tok}" if tok else None
    return sorted(set(models))


def fetch_pypi_genai_version(timeout_sec: int = 12) -> str | None:
    req = urllib.request.Request(
        PYPI_GENAI_URL,
        headers={"Accept": "application/json", "User-Agent": "ai-capability-radar/1.0"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    ver = str((data.get("info") or {}).get("version") or "").strip()
    return ver or None


def _collect_discovery_methods(node: dict[str, Any], prefix: str = "") -> list[str]:
    found: list[str] = []
    for m_name, m_obj in (node.get("methods") or {}).items():
        if isinstance(m_obj, dict):
            mid = str(m_obj.get("id") or (f"{prefix}.{m_name}" if prefix else m_name))
            found.append(mid)
    for r_name, r_obj in (node.get("resources") or {}).items():
        if isinstance(r_obj, dict):
            sub_prefix = f"{prefix}.{r_name}" if prefix else r_name
            found.extend(_collect_discovery_methods(r_obj, sub_prefix))
    return sorted(set(found))


def fetch_notebook_discovery_methods(timeout_sec: int = 10) -> tuple[str | None, list[str]]:
    """Probes public Discovery docs for notebook.googleapis.com; returns (version, methods) or (None, [])."""
    for url in NOTEBOOK_DISCOVERY_URLS:
        try:
            req = urllib.request.Request(
                url,
                headers={"Accept": "application/json", "User-Agent": "ai-capability-radar/1.0"},
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                doc = json.loads(resp.read().decode("utf-8"))
            methods = _collect_discovery_methods(doc)
            if methods:
                return str(doc.get("version") or "unknown"), methods
        except Exception:
            continue
    return None, []


def inspect_repo_state(repo_root: Path) -> dict[str, Any]:
    state: dict[str, Any] = {
        "banana_fallback_primary": None,
        "video_default_model": None,
        "tts_default_model": None,
        "transcribe_default_model": None,
        "bgm_default_model": None,
        "decision_default_model": None,
        "min_genai_version": None,
        "flow_default_model_family": None,
        "notebook_capabilities": {},
    }
    banana_py = repo_root / ".agents" / "scripts" / "banana_image.py"
    if banana_py.is_file():
        txt = banana_py.read_text(encoding="utf-8")
        m = re.search(r"FALLBACK_BANANA_CHAIN\s*=\s*\[\s*\"([^\"]+)\"", txt)
        if m:
            state["banana_fallback_primary"] = m.group(1)

    gv_py = repo_root / ".agents" / "skills" / "gemini-video" / "scripts" / "gemini_video.py"
    if gv_py.is_file():
        txt = gv_py.read_text(encoding="utf-8")
        for key, pat in (
            ("video_default_model", r'DEFAULT_VIDEO_MODEL\s*=\s*"([^"]+)"'),
            ("tts_default_model", r'DEFAULT_TTS_MODEL\s*=\s*"([^"]+)"'),
            ("bgm_default_model", r'DEFAULT_BGM_MODEL\s*=\s*"([^"]+)"'),
            ("min_genai_version", r'MIN_GENAI_VERSION_STR\s*=\s*"([^"]+)"'),
        ):
            m = re.search(pat, txt)
            if m:
                state[key] = m.group(1)

    fb_py = repo_root / ".agents" / "skills" / "gemini-video" / "scripts" / "flow_bridge.py"
    if fb_py.is_file():
        txt = fb_py.read_text(encoding="utf-8")
        m = re.search(r'flow_cfg\.setdefault\("model_family",\s*"([^"]+)"\)', txt)
        if m:
            state["flow_default_model_family"] = m.group(1)

    gd_py = repo_root / ".agents" / "scripts" / "gemini_decision.py"
    if gd_py.is_file():
        txt = gd_py.read_text(encoding="utf-8")
        m = re.search(r'DEFAULT_MODEL\s*=\s*"([^"]+)"', txt)
        if m:
            state["decision_default_model"] = m.group(1)

    pa_py = repo_root / ".agents" / "skills" / "audio-meeting-minutes" / "scripts" / "prepare_audio.py"
    if pa_py.is_file():
        txt = pa_py.read_text(encoding="utf-8")
        m = re.search(r'DEFAULT_TRANSCRIBE_MODEL\s*=\s*"([^"]+)"', txt)
        if m:
            state["transcribe_default_model"] = m.group(1)

    nb_cli = repo_root / ".agents" / "mcp" / "gemini-notebook-mcp" / "cli.js"
    nb_py = repo_root / ".agents" / "scripts" / "nb.py"
    nb_combined = ""
    if nb_cli.is_file():
        nb_combined += nb_cli.read_text(encoding="utf-8") + "\n"
    if nb_py.is_file():
        nb_combined += nb_py.read_text(encoding="utf-8") + "\n"
    if nb_combined:
        low_nb = nb_combined.lower()
        state["notebook_capabilities"] = {
            "crud_basic": ("notebook-create" in low_nb or "def create" in low_nb),
            "delete": ("notebook-delete" in low_nb or "source-delete" in low_nb),
            "batch_create": ("batchcreate" in low_nb or "batch-create" in low_nb),
            "query_api": ("notebook-query" in low_nb or "ask-question" in low_nb),
            "audio_overview_api": ("audiooverview" in low_nb or "audio-overview" in low_nb),
        }

    return state


def _pick_latest_ga(models: list[str], prefix: str) -> str | None:
    best: tuple[tuple[int, int, int], str] | None = None
    pat = re.compile(rf"^{re.escape(prefix)}(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:-(.+))?$")
    non_ga_tokens = ("preview", "exp", "alpha", "beta", "rc", "nightly")
    for mid in models:
        m = pat.match(mid.lower())
        if not m:
            continue
        suf = (m.group(4) or "").lower()
        if suf and any(tok in suf for tok in non_ga_tokens):
            continue
        if suf:
            continue
        rank = (int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0))
        if best is None or rank > best[0]:
            best = (rank, mid)
    return best[1] if best else None


def compute_capability_diff(
    prev_snapshot: dict[str, Any],
    live_grouped: dict[str, list[str]],
    pypi_version: str | None,
    repo_state: dict[str, Any],
    notebook_methods: list[str] | None = None,
) -> dict[str, Any]:
    prev_models = prev_snapshot.get("models") or {}
    added: dict[str, list[str]] = {}
    removed: dict[str, list[str]] = {}
    for fam, cur_list in live_grouped.items():
        old_set = set(prev_models.get(fam) or [])
        cur_set = set(cur_list)
        if cur_set - old_set:
            added[fam] = sorted(cur_set - old_set)
        if old_set - cur_set:
            removed[fam] = sorted(old_set - cur_set)

    tier1_actions: list[dict[str, Any]] = []
    tier2_actions: list[dict[str, Any]] = []

    # 1. SDK version drift -> Tier 1 when minor/patch advances beyond repo floor
    repo_min = repo_state.get("min_genai_version") or "3.10.0"
    if pypi_version and parse_version_tuple(pypi_version) > parse_version_tuple(repo_min):
        prev_pypi = prev_snapshot.get("pypi_google_genai_latest")
        if prev_pypi != pypi_version:
            tier1_actions.append(
                {
                    "id": "sdk_upgrade_google_genai",
                    "tier": 1,
                    "summary": f"google-genai SDK {pypi_version} detected (repo min: {repo_min})",
                    "current": repo_min,
                    "latest": pypi_version,
                }
            )

    # 2. Newer GA Nano Banana model -> Tier 1 fallback update + Tier 2 feature audit
    latest_banana = _pick_latest_ga(live_grouped.get("nano_banana") or [], "gemini-nano-banana-")
    if latest_banana and repo_state.get("banana_fallback_primary") and latest_banana != repo_state["banana_fallback_primary"]:
        if parse_version_tuple(latest_banana) > parse_version_tuple(repo_state["banana_fallback_primary"]):
            tier1_actions.append(
                {
                    "id": "banana_primary_update",
                    "tier": 1,
                    "summary": f"Newer Nano Banana GA model '{latest_banana}' available (repo fallback: {repo_state['banana_fallback_primary']})",
                    "current": repo_state["banana_fallback_primary"],
                    "latest": latest_banana,
                }
            )
            tier2_actions.append(
                {
                    "id": "banana_new_features_audit",
                    "tier": 2,
                    "summary": f"Audit ai.google.dev release notes for new parameters/tasks in '{latest_banana}'",
                    "model": latest_banana,
                }
            )

    # 3. Newer Gemini Omni / Veo / TTS / Lyria models
    if added.get("omni_video"):
        tier2_actions.append(
            {
                "id": "omni_video_delta",
                "tier": 2,
                "summary": f"New Gemini Omni video model(s) detected: {', '.join(added['omni_video'])}",
                "models": added["omni_video"],
            }
        )
    if added.get("veo_video"):
        tier2_actions.append(
            {
                "id": "veo_api_delta",
                "tier": 2,
                "summary": f"Veo model(s) appeared on Gemini Developer API: {', '.join(added['veo_video'])}",
                "models": added["veo_video"],
            }
        )
    if added.get("tts"):
        tier2_actions.append(
            {
                "id": "tts_delta",
                "tier": 2,
                "summary": f"New TTS model(s) detected: {', '.join(added['tts'])}",
                "models": added["tts"],
            }
        )
    if added.get("transcribe_audio"):
        tier2_actions.append(
            {
                "id": "transcribe_audio_delta",
                "tier": 2,
                "summary": f"New Gemini Transcribe speech-to-text model(s) detected (audit audio-meeting-minutes): {', '.join(added['transcribe_audio'])}",
                "models": added["transcribe_audio"],
            }
        )
    if added.get("live_audio"):
        tier2_actions.append(
            {
                "id": "live_audio_delta",
                "tier": 2,
                "summary": f"New Gemini Live streaming/translation model(s) detected: {', '.join(added['live_audio'])}",
                "models": added["live_audio"],
            }
        )
    if added.get("lyria_music"):
        tier2_actions.append(
            {
                "id": "lyria_delta",
                "tier": 2,
                "summary": f"New Lyria music model(s) detected: {', '.join(added['lyria_music'])}",
                "models": added["lyria_music"],
            }
        )
    if added.get("decision"):
        tier2_actions.append(
            {
                "id": "decision_delta",
                "tier": 2,
                "summary": f"New Gemini Decision model(s) detected (audit gemini_decision.py): {', '.join(added['decision'])}",
                "models": added["decision"],
            }
        )
    if removed:
        tier1_actions.append(
            {
                "id": "removed_models_cleanup",
                "tier": 1,
                "summary": f"Model(s) removed/sunset from live API: {removed}",
                "removed": removed,
            }
        )

    # 4. Gemini Notebook API discovery deltas & unimplemented capability gaps
    cur_nb_methods = sorted(set(notebook_methods or []))
    prev_nb_methods = set(prev_snapshot.get("notebook_api_methods") or [])
    added_nb_methods = sorted(set(cur_nb_methods) - prev_nb_methods)
    if added_nb_methods:
        tier2_actions.append(
            {
                "id": "gemini_notebook_api_delta",
                "tier": 2,
                "summary": f"New Gemini Notebook API method(s) detected: {', '.join(added_nb_methods)}",
                "methods": added_nb_methods,
            }
        )
    nb_caps = repo_state.get("notebook_capabilities") or {}
    if cur_nb_methods and nb_caps:
        low_methods = " ".join(cur_nb_methods).lower()
        gap_map = [
            ("delete", "delete"),
            ("batchcreate", "batch_create"),
            ("query", "query_api"),
            ("audiooverview", "audio_overview_api"),
        ]
        missing_caps = [cap for needle, cap in gap_map if needle in low_methods and not nb_caps.get(cap)]
        if missing_caps:
            tier2_actions.append(
                {
                    "id": "gemini_notebook_capability_gap",
                    "tier": 2,
                    "summary": f"Gemini Notebook API exposes unimplemented capabilities in cli.js/nb.py: {', '.join(missing_caps)}",
                    "missing_capabilities": missing_caps,
                }
            )

    return {
        "has_changes": bool(added or removed or added_nb_methods or tier1_actions or tier2_actions),
        "added_models": added,
        "removed_models": removed,
        "added_notebook_methods": added_nb_methods,
        "tier1_actions": tier1_actions,
        "tier2_actions": tier2_actions,
    }


def apply_tier1_updates(repo_root: Path, diff: dict[str, Any], dry_run: bool = False) -> list[dict[str, Any]]:
    """Deterministically applies safe Tier 1 constant updates (Nano Banana fallback primary)."""
    applied: list[dict[str, Any]] = []
    for act in diff.get("tier1_actions") or []:
        if act.get("id") == "banana_primary_update":
            latest = str(act["latest"])
            banana_py = repo_root / ".agents" / "scripts" / "banana_image.py"
            if banana_py.is_file():
                txt = banana_py.read_text(encoding="utf-8")
                if f'"{latest}"' not in txt:
                    new_txt = re.sub(
                        r"(FALLBACK_BANANA_CHAIN\s*=\s*\[\r?\n)",
                        rf'\1    "{latest}",\n',
                        txt,
                        count=1,
                    )
                    if new_txt != txt:
                        if not dry_run:
                            banana_py.write_text(new_txt, encoding="utf-8")
                        applied.append(
                            {
                                "action": "banana_primary_update",
                                "file": str(banana_py),
                                "added_model": latest,
                                "dry_run": dry_run,
                            }
                        )
    return applied


def render_markdown_report(result: dict[str, Any]) -> str:
    today = datetime.now().strftime("%Y-%m-%d %H:%M")
    diff = result.get("diff") or {}
    lines = [
        f"# Google AI Media Capability Radar Report ({today})",
        "",
        f"- **Has Changes**: `{diff.get('has_changes')}`",
        f"- **PyPI `google-genai` Latest**: `{result.get('pypi_google_genai_latest')}` (Repo Min: `{(result.get('repo_state') or {}).get('min_genai_version')}`)",
        f"- **Repo Nano Banana Fallback**: `{(result.get('repo_state') or {}).get('banana_fallback_primary')}`",
        f"- **Repo Video / TTS / BGM**: `{(result.get('repo_state') or {}).get('video_default_model')}` / `{(result.get('repo_state') or {}).get('tts_default_model')}` / `{(result.get('repo_state') or {}).get('bgm_default_model')}`",
        "",
        "## Tier 1 Actions (Safe Auto-Apply)",
    ]
    t1 = diff.get("tier1_actions") or []
    if not t1:
        lines.append("- None")
    else:
        for item in t1:
            lines.append(f"- `{item['id']}`: {item['summary']}")
    lines.extend(["", "## Tier 2 Actions (Branch Implementation + QA Review)"])
    t2 = diff.get("tier2_actions") or []
    if not t2:
        lines.append("- None")
    else:
        for item in t2:
            lines.append(f"- `{item['id']}`: {item['summary']}")
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ai_capability_radar.py",
        description="Automated Google AI Media & SDK Capability Delta Detector (Nano Banana / Flow / Veo / Omni / TTS / Lyria)",
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_st = sub.add_parser("status", help="Show current baseline snapshot and repo capability constants")
    p_st.add_argument("--snapshot", default=None)

    p_sc = sub.add_parser("scan", help="Scan live Gemini API models & PyPI google-genai and compute Tier 1/2 deltas")
    p_sc.add_argument("--snapshot", default=None)
    p_sc.add_argument("--save-snapshot", action="store_true", help="Persist live state as new baseline snapshot")
    p_sc.add_argument("--out", default=None, help="Optional Markdown report output path")
    p_sc.add_argument("--offline", action="store_true", help="Skip live network calls (inspect repo & snapshot only)")

    p_ap = sub.add_parser("apply-tier1", help="Apply safe Tier 1 constant updates detected by scan")
    p_ap.add_argument("--snapshot", default=None)
    p_ap.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    repo_root = find_repo_root()
    snap_path = Path(args.snapshot).expanduser().resolve() if args.snapshot else default_snapshot_path(repo_root)
    prev_snapshot: dict[str, Any] = {}
    if snap_path.is_file():
        try:
            prev_snapshot = json.loads(snap_path.read_text(encoding="utf-8"))
        except Exception:
            prev_snapshot = {}

    repo_state = inspect_repo_state(repo_root) if repo_root else {}

    if args.command == "status":
        print(
            json.dumps(
                {
                    "repo_root": str(repo_root) if repo_root else None,
                    "snapshot_path": str(snap_path),
                    "snapshot_exists": snap_path.is_file(),
                    "snapshot_updated_at": prev_snapshot.get("updated_at"),
                    "pypi_google_genai_latest": prev_snapshot.get("pypi_google_genai_latest"),
                    "repo_state": repo_state,
                    "tracked_model_counts": {k: len(v) for k, v in (prev_snapshot.get("models") or {}).items()},
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    warnings: list[str] = []
    live_grouped: dict[str, list[str]] = prev_snapshot.get("models") or {k: [] for k in MEDIA_FAMILIES}
    pypi_ver: str | None = prev_snapshot.get("pypi_google_genai_latest")
    nb_ver: str | None = prev_snapshot.get("notebook_api_version")
    nb_methods: list[str] = list(prev_snapshot.get("notebook_api_methods") or [])

    if not getattr(args, "offline", False):
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if api_key:
            try:
                all_models = fetch_live_gemini_models(api_key)
                live_grouped = classify_models(all_models)
            except Exception as exc:
                warnings.append(f"Gemini models scan error: {sanitize_text(str(exc))}")
        else:
            warnings.append("GEMINI_API_KEY not set; skipped live model listing.")
        try:
            pypi_ver = fetch_pypi_genai_version() or pypi_ver
        except Exception as exc:
            warnings.append(f"PyPI scan error: {sanitize_text(str(exc))}")
        try:
            disc_ver, disc_methods = fetch_notebook_discovery_methods()
            if disc_methods:
                nb_ver = disc_ver
                nb_methods = disc_methods
        except Exception as exc:
            warnings.append(f"Notebook discovery scan error: {sanitize_text(str(exc))}")

    diff = compute_capability_diff(prev_snapshot, live_grouped, pypi_ver, repo_state, notebook_methods=nb_methods)
    result: dict[str, Any] = {
        "status": "OK",
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "snapshot_path": str(snap_path),
        "pypi_google_genai_latest": pypi_ver,
        "notebook_api_version": nb_ver,
        "notebook_api_methods": nb_methods,
        "repo_state": repo_state,
        "models": live_grouped,
        "diff": diff,
        "warnings": warnings,
    }

    if args.command == "scan":
        if args.save_snapshot:
            snap_path.parent.mkdir(parents=True, exist_ok=True)
            snap_payload = {
                "schema_version": 1,
                "updated_at": result["updated_at"],
                "pypi_google_genai_latest": pypi_ver,
                "notebook_api_version": nb_ver,
                "notebook_api_methods": nb_methods,
                "repo_state": repo_state,
                "models": live_grouped,
            }
            snap_path.write_text(json.dumps(snap_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            result["snapshot_saved"] = True
        if args.out:
            out_p = Path(args.out).expanduser().resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(render_markdown_report(result), encoding="utf-8")
            result["report_path"] = str(out_p)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "apply-tier1":
        if not repo_root:
            raise RuntimeError("Repository root could not be located.")
        applied = apply_tier1_updates(repo_root, diff, dry_run=args.dry_run)
        result["applied_tier1"] = applied
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
