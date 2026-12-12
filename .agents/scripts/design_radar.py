#!/usr/bin/env python3
"""
Self-Evolving Design Intelligence Radar (design_radar.py)
=========================================================
Zero-idle-token dynamic design reference & taste-evolution CLI (Win/Mac/Linux).

Solves AI "safe box-fitting" design bias by:
1. Maintaining a local dynamic reference corpus (`~/.gemini/runtime/design-radar/corpus.json`)
   refreshed weekly from top curated galleries (Siteinspire, Godly, Awwwards, SANKOU!,
   MUUUUU.ORG, I/O 3000, Fonts In Use, Are.na, BP&O, Codrops, Mobbin) with automatic
   Zero-Net-Bloat pruning (max 60 active patterns).
2. Recording real project QA 5-axis scores (including Tension & Anti-Template) and user
   critiques into `05_System_Evolution_Dept/state/design_taste_ledger.jsonl`.
3. Dynamically weighting presets, structural motifs, and auto-promoted Anti-Patterns when
   `design_radar.py brief "<query>"` is invoked at Phase 1 of `/design-system`.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

MAX_CORPUS_ENTRIES = 60

SEED_CORPUS: list[dict[str, Any]] = [
    {
        "id": "seed-editorial-bold-01",
        "title": "Asymmetric Full-Bleed Hero with Overlapping Giant Display Type",
        "source": "Siteinspire / Godly",
        "url": "https://www.siteinspire.com",
        "lane": "editorial",
        "preset": "editorial-bold",
        "tags": ["web", "lp", "brand", "editorial", "bold", "asymmetric", "hero", "overlap"],
        "jump_ratio": "6.5x (104px display / 16px body)",
        "grid_ratio": "7:5 asymmetric with 40% negative space",
        "palette": ["#0D0E11", "#F5F3EE", "#FF4D2D"],
        "signature_moves": [
            "Zero card borders; separate chapters solely with 1px hairlines and generous vertical rhythm",
            "Bleed key photography edge-to-edge and overlap display headline with negative margin",
            "Tight display tracking (-0.03em, line-height 0.94) paired with airy 1.75 body copy",
        ],
        "score": 4.8,
        "updated_at": "2026-12-12",
    },
    {
        "id": "seed-jp-magazine-01",
        "title": "Japanese Editorial Hybrid: Vertical Mincho Accent x Horizontal Sans Body",
        "source": "SANKOU! / I/O 3000",
        "url": "https://sankoudesign.com",
        "lane": "editorial",
        "preset": "jp-magazine",
        "tags": ["japanese", "jp", "editorial", "magazine", "brand", "web", "mincho", "vertical"],
        "jump_ratio": "5.2x (78px vertical display / 15px body)",
        "grid_ratio": "8:4 asymmetric with Japanese ma (42% whitespace)",
        "palette": ["#F6F4EF", "#141413", "#B8332A"],
        "signature_moves": [
            "Pair vertical-rl Shippori Mincho section titles with clean horizontal Noto Sans JP copy",
            "Use subtle paper off-white canvas and single vermilion/indigo accent",
            "Break monotony with staggered photo offsets instead of uniform 3-column grids",
        ],
        "score": 4.9,
        "updated_at": "2026-12-12",
    },
    {
        "id": "seed-swiss-poster-01",
        "title": "International Typographic Style: Diagonal Tension & Layered Cutout",
        "source": "Fonts In Use / Are.na",
        "url": "https://fontsinuse.com",
        "lane": "poster",
        "preset": "swiss-poster",
        "tags": ["poster", "print", "swiss", "typography", "thumbnail", "keyvisual", "editorial"],
        "jump_ratio": "7.5x (120pt display / 16pt lead)",
        "grid_ratio": "12-column hairline matrix with diagonal focal axis",
        "palette": ["#F4F1EA", "#111111", "#0047AB"],
        "signature_moves": [
            "Place giant display numeral or title partially behind an alpha-cutout subject layer",
            "Align micro-metadata along razor-thin 1px Swiss rules at page perimeter",
            "Restrict palette to 2 base inks + 1 electric spot color",
        ],
        "score": 4.8,
        "updated_at": "2026-12-12",
    },
    {
        "id": "seed-kinetic-web-01",
        "title": "Editorial Interactive Narrative with Sticky Typographic Anchor",
        "source": "Awwwards / Codrops",
        "url": "https://tympanus.net/codrops",
        "lane": "web",
        "preset": "editorial-bold",
        "tags": ["web", "interactive", "kinetic", "scroll", "awwwards", "codrops", "lp"],
        "jump_ratio": "6.0x (96px hero / 16px body)",
        "grid_ratio": "62:38 golden split with sticky left manifesto",
        "palette": ["#111214", "#EAE7DF", "#C8FF00"],
        "signature_moves": [
            "Pin stark typographic manifesto on left while full-bleed visuals glide on right",
            "Avoid generic rounded pill badges; use uppercase monospace micro-indices (01 / 02 / 03)",
            "Maintain Baseline Widely Available CSS (container queries, subgrid, scroll-driven fallback)",
        ],
        "score": 4.7,
        "updated_at": "2026-12-12",
    },
    {
        "id": "seed-clean-product-ui-01",
        "title": "High-Craft Product UI without Box Clutter",
        "source": "Mobbin / BP&O",
        "url": "https://mobbin.com",
        "lane": "web",
        "preset": "editorial-bold",
        "tags": ["ui", "app", "saas", "dashboard", "product", "mobbin", "minimal"],
        "jump_ratio": "4.0x (56px metric / 14px label)",
        "grid_ratio": "Asymmetric 2-tier focal hierarchy (Hero KPI + compact ledger)",
        "palette": ["#FFFFFF", "#0A0A0A", "#2563EB"],
        "signature_moves": [
            "Replace nested bordered cards with flat tonal surfaces and hairline dividers",
            "Give the single primary metric dramatic typographic scale with tabular-nums",
            "Keep secondary controls quiet until hover/focus to protect visual calm",
        ],
        "score": 4.6,
        "updated_at": "2026-12-12",
    },
]

DEFAULT_ANTI_PATTERNS: list[str] = [
    "Avoid uniform 3-column or 4-column bordered rounded cards stacked back-to-back.",
    "Avoid timid heading-to-body scale ratios below 2.5x on Editorial/LP/Poster work.",
    "Avoid confining every visual neatly inside padded safe boxes with zero edge tension or bleed.",
    "Avoid generic purple-cyan AI neon gradients and heavy glassmorphism blur.",
]


def find_repo_root(start: Path | None = None) -> Path | None:
    roots = [start or Path(__file__).resolve().parent, Path.cwd()]
    for base in roots:
        for cand in (base, *base.parents):
            if (cand / ".agents" / "skills" / "design-system").is_dir():
                return cand
    env_root = os.environ.get("NOBUYUKI_REPO_ROOT", "").strip()
    if env_root and (Path(env_root) / ".agents").is_dir():
        return Path(env_root).resolve()
    return None


def get_corpus_path(custom: str | None = None) -> Path:
    if custom:
        return Path(custom).expanduser().resolve()
    override = os.environ.get("DESIGN_RADAR_CORPUS_PATH", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return Path.home() / ".gemini" / "runtime" / "design-radar" / "corpus.json"


def get_ledger_path(custom: str | None = None, repo_root: Path | None = None) -> Path:
    if custom:
        return Path(custom).expanduser().resolve()
    root = repo_root or find_repo_root()
    if root:
        return root / "05_System_Evolution_Dept" / "state" / "design_taste_ledger.jsonl"
    return Path.home() / ".gemini" / "runtime" / "design-radar" / "design_taste_ledger.jsonl"


def load_or_init_corpus(corpus_path: Path) -> dict[str, Any]:
    if corpus_path.is_file():
        try:
            data = json.loads(corpus_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("entries"), list):
                return data
        except Exception:
            pass
    corpus = {
        "schema_version": 1,
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "entries": list(SEED_CORPUS),
    }
    try:
        corpus_path.parent.mkdir(parents=True, exist_ok=True)
        corpus_path.write_text(json.dumps(corpus, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass
    return corpus


def load_ledger(ledger_path: Path) -> list[dict[str, Any]]:
    if not ledger_path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in ledger_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                rows.append(obj)
        except json.JSONDecodeError:
            continue
    return rows


def compute_taste_profile(ledger_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Computes dynamic preset weights and promoted anti-patterns from real project feedback."""
    preset_scores: dict[str, list[float]] = {}
    liked_notes: list[str] = []
    avoid_notes: list[str] = list(DEFAULT_ANTI_PATTERNS)

    for row in ledger_rows:
        preset = str(row.get("preset") or "").strip()
        tension = float(row.get("tension_score") or 0)
        overall = float(row.get("overall_score") or 0)
        if preset and (tension > 0 or overall > 0):
            norm = (tension / 5.0) * 0.6 + (overall / 25.0) * 0.4
            preset_scores.setdefault(preset, []).append(norm)
        for lk in row.get("liked") or []:
            s = str(lk).strip()
            if s and s not in liked_notes:
                liked_notes.append(s)
        for av in row.get("avoid") or []:
            s = str(av).strip()
            if s and s not in avoid_notes:
                avoid_notes.append(s)

    preset_weights: dict[str, float] = {}
    for p, vals in preset_scores.items():
        avg = sum(vals) / len(vals)
        # Scale around 1.0 (0.6x for low tension, up to 1.4x for high-scoring presets)
        preset_weights[p] = round(0.6 + avg * 0.8, 3)

    return {
        "feedback_count": len(ledger_rows),
        "preset_weights": preset_weights,
        "liked_patterns": liked_notes[-8:],
        "anti_patterns": avoid_notes[-10:],
    }


def query_design_brief(
    query: str,
    corpus: dict[str, Any],
    taste: dict[str, Any],
    lane: str | None = None,
    top_k: int = 3,
) -> dict[str, Any]:
    tokens = {t.lower() for t in re.findall(r"[A-Za-z0-9_+#-]+|[\u3040-\u30ff\u4e00-\u9fff]{2,}", query or "")}
    weights = taste.get("preset_weights") or {}
    scored: list[tuple[float, dict[str, Any]]] = []

    for entry in corpus.get("entries") or []:
        if lane and lane != "all" and entry.get("lane") != lane:
            if not (lane == "editorial" and entry.get("lane") in ("editorial", "poster", "web")):
                continue
        base_score = float(entry.get("score") or 4.0)
        preset = str(entry.get("preset") or "")
        preset_mult = float(weights.get(preset, 1.0))

        haystack = " ".join(
            [
                str(entry.get("title") or ""),
                str(entry.get("source") or ""),
                str(entry.get("lane") or ""),
                preset,
                " ".join(str(t) for t in (entry.get("tags") or [])),
                " ".join(str(m) for m in (entry.get("signature_moves") or [])),
            ]
        ).lower()
        overlap = sum(1 for tok in tokens if tok in haystack)
        lane_bonus = 1.2 if (lane and entry.get("lane") == lane) else 0.0
        final = round((base_score + overlap * 1.5 + lane_bonus) * preset_mult, 3)
        scored.append((final, entry))

    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [dict(item, match_score=sc) for sc, item in scored[: max(1, top_k)]]
    return {
        "query": query,
        "lane": lane or "all",
        "corpus_updated_at": corpus.get("updated_at"),
        "corpus_size": len(corpus.get("entries") or []),
        "taste_feedback_count": taste.get("feedback_count", 0),
        "preset_weights": weights,
        "recommendations": selected,
        "promoted_liked_patterns": taste.get("liked_patterns") or [],
        "active_anti_patterns": taste.get("anti_patterns") or DEFAULT_ANTI_PATTERNS,
    }


def ingest_entries(corpus_path: Path, new_entries: list[dict[str, Any]]) -> dict[str, Any]:
    """Merges newly crawled gallery patterns and prunes stale/low-score items (Zero-Net-Bloat)."""
    corpus = load_or_init_corpus(corpus_path)
    by_id: dict[str, dict[str, Any]] = {
        str(e.get("id")): e for e in (corpus.get("entries") or []) if e.get("id")
    }
    added = 0
    updated = 0
    today = datetime.now().strftime("%Y-%m-%d")

    for raw in new_entries:
        if not isinstance(raw, dict) or not raw.get("title"):
            continue
        title_str = str(raw["title"]).strip()
        ascii_slug = re.sub(r"[^a-z0-9]+", "-", title_str.lower()).strip("-")[:48]
        fallback_id = ascii_slug or f"entry-{hashlib.sha1(title_str.encode('utf-8')).hexdigest()[:12]}"
        eid = str(raw.get("id") or fallback_id).strip() or fallback_id
        entry = {
            "id": eid,
            "title": title_str,
            "source": str(raw.get("source") or "Curated Gallery").strip(),
            "url": str(raw.get("url") or "").strip(),
            "lane": str(raw.get("lane") or "editorial").strip().lower(),
            "preset": str(raw.get("preset") or "editorial-bold").strip(),
            "tags": [str(t).strip().lower() for t in (raw.get("tags") or []) if str(t).strip()],
            "jump_ratio": str(raw.get("jump_ratio") or "5.0x+").strip(),
            "grid_ratio": str(raw.get("grid_ratio") or "Asymmetric 7:5").strip(),
            "palette": [str(c).strip() for c in (raw.get("palette") or []) if str(c).strip()],
            "signature_moves": [str(m).strip() for m in (raw.get("signature_moves") or []) if str(m).strip()],
            "score": float(raw.get("score") or 4.5),
            "updated_at": str(raw.get("updated_at") or today),
        }
        if eid in by_id:
            updated += 1
        else:
            added += 1
        by_id[eid] = entry

    all_entries = list(by_id.values())
    all_entries.sort(key=lambda e: (float(e.get("score") or 0), str(e.get("updated_at") or "")), reverse=True)
    pruned = max(0, len(all_entries) - MAX_CORPUS_ENTRIES)
    kept = all_entries[:MAX_CORPUS_ENTRIES]

    corpus["updated_at"] = datetime.now().isoformat(timespec="seconds")
    corpus["entries"] = kept
    corpus_path.parent.mkdir(parents=True, exist_ok=True)
    corpus_path.write_text(json.dumps(corpus, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "status": "INGESTED",
        "added": added,
        "updated": updated,
        "pruned": pruned,
        "total_entries": len(kept),
        "corpus_path": str(corpus_path),
    }


def record_feedback(
    ledger_path: Path,
    project: str,
    preset: str,
    tension_score: int,
    overall_score: int,
    liked: list[str] | None = None,
    avoid: list[str] | None = None,
    notes: str = "",
) -> dict[str, Any]:
    if not (1 <= tension_score <= 5):
        raise ValueError(f"--tension must be 1..5 (got {tension_score}).")
    if not (1 <= overall_score <= 25):
        raise ValueError(f"--overall must be 1..25 (got {overall_score}).")
    entry = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "project": project.strip(),
        "preset": preset.strip(),
        "tension_score": tension_score,
        "overall_score": overall_score,
        "liked": [x.strip() for x in (liked or []) if x.strip()],
        "avoid": [x.strip() for x in (avoid or []) if x.strip()],
        "notes": notes.strip(),
    }
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with ledger_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    rows = load_ledger(ledger_path)
    return {
        "status": "RECORDED",
        "ledger_path": str(ledger_path),
        "entry": entry,
        "taste_profile": compute_taste_profile(rows),
    }


def render_brief_markdown(brief: dict[str, Any]) -> str:
    lines = [
        f"# Design Radar Dynamic Brief: `{brief['query']}`",
        "",
        f"- **Lane**: `{brief['lane']}` / **Corpus Entries**: `{brief['corpus_size']}` / **Taste Feedback Count**: `{brief['taste_feedback_count']}`",
        "",
        "## Recommended High-Tension Reference Patterns",
    ]
    for idx, rec in enumerate(brief.get("recommendations") or [], start=1):
        lines.extend(
            [
                f"### {idx}. {rec['title']} (`{rec['preset']}` | {rec['source']})",
                f"- **Jump Ratio**: {rec['jump_ratio']} / **Grid**: {rec['grid_ratio']}",
                f"- **Palette**: `{', '.join(rec.get('palette') or [])}`",
                f"- **Reference**: {rec.get('url') or rec['source']}",
            ]
        )
        for mv in rec.get("signature_moves") or []:
            lines.append(f"  - {mv}")
    lines.extend(["", "## Active Anti-Patterns (Strictly Forbidden)"])
    for ap in brief.get("active_anti_patterns") or []:
        lines.append(f"- {ap}")
    if brief.get("promoted_liked_patterns"):
        lines.extend(["", "## User-Approved Winning Moves (Promoted from Taste Ledger)"])
        for lk in brief["promoted_liked_patterns"]:
            lines.append(f"- {lk}")
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="design_radar.py",
        description="Self-Evolving Design Intelligence CLI (Zero-Idle-Token Reference Corpus + Taste Ledger).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_st = sub.add_parser("status", help="Show dynamic design corpus and Taste Ledger status")
    p_st.add_argument("--corpus", default=None)
    p_st.add_argument("--ledger", default=None)

    p_br = sub.add_parser("brief", help="Fetch weighted high-tension design references for a project")
    p_br.add_argument("query", help="Design brief keywords (e.g., 'japanese brand lp bold editorial')")
    p_br.add_argument("--lane", choices=["all", "editorial", "web", "print", "poster"], default="editorial")
    p_br.add_argument("--top", type=int, default=3)
    p_br.add_argument("--corpus", default=None)
    p_br.add_argument("--ledger", default=None)
    p_br.add_argument("--out", default=None, help="Optional Markdown brief output path")
    p_br.add_argument("--json", action="store_true", help="Print JSON instead of Markdown")

    p_in = sub.add_parser("ingest", help="Ingest newly crawled curated design patterns JSON into dynamic corpus")
    p_in.add_argument("--json-file", required=True, help="Path to JSON array of pattern entries")
    p_in.add_argument("--corpus", default=None)

    p_fb = sub.add_parser("feedback", help="Record 5-axis QA / user taste feedback into Taste Ledger")
    p_fb.add_argument("--project", required=True)
    p_fb.add_argument("--preset", required=True)
    p_fb.add_argument("--tension", type=int, required=True, help="Axis 5 Tension & Anti-Template score (1-5)")
    p_fb.add_argument("--overall", type=int, required=True, help="Total 5-axis QA score (1-25)")
    p_fb.add_argument("--liked", action="append", default=[], help="Winning visual move to promote")
    p_fb.add_argument("--avoid", action="append", default=[], help="Weak/generic move to ban as Anti-Pattern")
    p_fb.add_argument("--notes", default="")
    p_fb.add_argument("--ledger", default=None)

    p_ev = sub.add_parser("evolve-summary", help="Summarize Taste Ledger trends for weekly design evolution")
    p_ev.add_argument("--corpus", default=None)
    p_ev.add_argument("--ledger", default=None)
    p_ev.add_argument("--out", default=None)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    corpus_path = get_corpus_path(getattr(args, "corpus", None))
    ledger_path = get_ledger_path(getattr(args, "ledger", None))

    if args.command == "status":
        corpus = load_or_init_corpus(corpus_path)
        rows = load_ledger(ledger_path)
        print(
            json.dumps(
                {
                    "corpus_path": str(corpus_path),
                    "corpus_entries": len(corpus.get("entries") or []),
                    "corpus_updated_at": corpus.get("updated_at"),
                    "ledger_path": str(ledger_path),
                    "taste_profile": compute_taste_profile(rows),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "brief":
        corpus = load_or_init_corpus(corpus_path)
        taste = compute_taste_profile(load_ledger(ledger_path))
        brief = query_design_brief(args.query, corpus, taste, lane=args.lane, top_k=args.top)
        md = render_brief_markdown(brief)
        if args.out:
            out_p = Path(args.out).expanduser().resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(md, encoding="utf-8")
        if args.json:
            print(json.dumps(brief, ensure_ascii=False, indent=2))
        else:
            print(md)
        return 0

    if args.command == "ingest":
        raw = json.loads(Path(args.json_file).read_text(encoding="utf-8"))
        entries = raw if isinstance(raw, list) else (raw.get("entries") or [])
        res = ingest_entries(corpus_path, entries)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.command == "feedback":
        res = record_feedback(
            ledger_path=ledger_path,
            project=args.project,
            preset=args.preset,
            tension_score=args.tension,
            overall_score=args.overall,
            liked=args.liked,
            avoid=args.avoid,
            notes=args.notes,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.command == "evolve-summary":
        corpus = load_or_init_corpus(corpus_path)
        taste = compute_taste_profile(load_ledger(ledger_path))
        payload = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "corpus_size": len(corpus.get("entries") or []),
            "taste_profile": taste,
        }
        if args.out:
            out_p = Path(args.out).expanduser().resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
