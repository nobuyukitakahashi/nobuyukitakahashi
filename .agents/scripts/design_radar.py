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
import html
import json
import os
from pathlib import Path
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import urllib.request
from urllib.parse import quote, urlsplit
import xml.etree.ElementTree as ET
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

MAX_CORPUS_ENTRIES = 60
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

JP_GALLERY_FEEDS: dict[str, str] = {
    "io3000": "https://io3000.com/feed/",
    "muuuuu": "https://muuuuu.org/feed",
}
SANKOU_BASE_URL = "https://sankoudesign.com"

GALLERY_SKIP_DOMAINS: tuple[str, ...] = (
    "sankoudesign.com",
    "81-web.com",
    "io3000.com",
    "muuuuu.org",
    "quoitworks.com",
    "wixstudio-agency.com",
    "unmatchedstyle.com",
    "typekit.net",
    "fontawesome.com",
    "googlesyndication.com",
    "doubleclick.net",
    "gstatic.com",
    "youtube.com",
    "youtu.be",
    "twitter.com",
    "x.com",
    "facebook.com",
    "instagram.com",
    "pinterest.com",
    "hatena.ne.jp",
    "b.hatena.ne.jp",
    "line.me",
    "google.com",
    "wordpress.org",
    "feedly.com",
)

SERIF_FONT_RE = re.compile(
    r"(?:\bmincho\b|(?<!sans-)\bserif\b|明朝|\bshippori\b|\byu\s*mincho\b|\bhiragino\s*mincho\b|\bnoto\s*serif\b)",
    re.IGNORECASE,
)

CSS_DNA_PROBE_JS = r"""
(function() {
  function rgbToHex(rgb) {
    if (!rgb) return null;
    const m = rgb.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([0-9.]+))?\)/);
    if (!m) return null;
    if (m[4] !== undefined && parseFloat(m[4]) < 0.15) return null;
    const r = parseInt(m[1], 10), g = parseInt(m[2], 10), b = parseInt(m[3], 10);
    return '#' + [r, g, b].map(x => x.toString(16).padStart(2, '0')).join('').toUpperCase();
  }
  const dna = {
    headingPx: 0,
    headingWidthPx: 0,
    logoWidthPx: 0,
    sectionPadYPx: 0,
    whitespaceRatio: 0,
    bodyPx: 16,
    jumpRatio: 0,
    headingFont: '',
    bodyFont: '',
    letterSpacingEm: 0,
    lineHeightRatio: 0,
    hasVerticalRl: false,
    sharpCornerRatio: 1.0,
    asymSplitRatio: '',
    palette: [],
    colorDistribution: []
  };
  const colors = new Map();
  function addColor(c, weight) {
    const h = rgbToHex(c);
    if (h) colors.set(h, (colors.get(h) || 0) + weight);
  }
  if (!document.body) return;
  const bodyCs = window.getComputedStyle(document.body);
  addColor(bodyCs.backgroundColor, 55);
  addColor(bodyCs.color, 35);
  dna.bodyFont = (bodyCs.fontFamily || '').split(',').slice(0, 2).join(', ').replace(/["']/g, '').replace(/\s+/g, ' ').trim();

  const bodySizes = [];
  const sectionPads = [];
  let sharpBoxes = 0, totalBoxes = 0;
  const skipTags = new Set(['script', 'style', 'noscript', 'svg', 'path', 'meta', 'link', 'head']);

  const logoCand = document.querySelector('[class*="logo" i], [id*="logo" i], header img, header svg, nav img, nav svg');
  if (logoCand) {
    const lr = logoCand.getBoundingClientRect();
    if (lr.width >= 16 && lr.width <= 640) dna.logoWidthPx = Math.round(lr.width);
  }

  document.body.querySelectorAll('*').forEach((el) => {
    const tag = el.tagName.toLowerCase();
    if (skipTags.has(tag) || el.closest('svg')) return;
    const r = el.getBoundingClientRect();
    if (r.width < 10 || r.height < 10) return;
    const cs = window.getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity || '1') < 0.05) return;
    if (cs.writingMode && cs.writingMode.includes('vertical')) dna.hasVerticalRl = true;
    addColor(cs.backgroundColor, Math.min(24, (r.width * r.height) / 45000));
    addColor(cs.color, 2);

    if ((tag === 'section' || tag === 'main') && r.width >= 600 && r.height >= 120) {
      const pt = parseFloat(cs.paddingTop) || 0;
      const pb = parseFloat(cs.paddingBottom) || 0;
      const avgP = (pt + pb) * 0.5;
      if (avgP >= 16 && avgP <= 320) sectionPads.push(avgP);
    }

    const txt = (el.textContent || '').trim();
    const fs = parseFloat(cs.fontSize) || 0;
    if (txt && fs > dna.headingPx && fs <= 260 && (tag === 'h1' || tag === 'h2' || fs >= 32)) {
      dna.headingPx = Math.round(fs);
      dna.headingWidthPx = Math.round(r.width);
      dna.headingFont = (cs.fontFamily || '').split(',').slice(0, 2).join(', ').replace(/["']/g, '').replace(/\s+/g, ' ').trim();
      const ls = parseFloat(cs.letterSpacing);
      dna.letterSpacingEm = (!Number.isNaN(ls) && fs > 0) ? +(ls / fs).toFixed(3) : 0;
      const lh = parseFloat(cs.lineHeight);
      dna.lineHeightRatio = (!Number.isNaN(lh) && fs > 0) ? +(lh / fs).toFixed(2) : 0;
    }
    if ((tag === 'p' || tag === 'li') && txt.length >= 12 && fs >= 11 && fs <= 22) {
      bodySizes.push(fs);
    }
    if ((tag === 'div' || tag === 'section' || tag === 'article') && r.width >= 160 && r.height >= 80) {
      const bw = parseFloat(cs.borderTopWidth) || 0;
      const bg = rgbToHex(cs.backgroundColor);
      if (bw >= 1 || bg) {
        totalBoxes++;
        const br = parseFloat(cs.borderTopLeftRadius) || 0;
        if (br <= 2) sharpBoxes++;
      }
    }
    if (!dna.asymSplitRatio && (cs.display === 'grid' || cs.display === 'flex') && el.children.length === 2 && r.width >= 700) {
      const w1 = el.children[0].getBoundingClientRect().width;
      const w2 = el.children[1].getBoundingClientRect().width;
      if (w1 > 100 && w2 > 100 && Math.abs(w1 - w2) / (w1 + w2) >= 0.12) {
        const p1 = Math.round((w1 / (w1 + w2)) * 10);
        if (p1 >= 1 && p1 <= 9 && p1 !== 5) {
          dna.asymSplitRatio = p1 + ':' + (10 - p1);
        }
      }
    }
  });
  if (bodySizes.length > 0) {
    bodySizes.sort((a, b) => a - b);
    dna.bodyPx = Math.round(bodySizes[Math.floor(bodySizes.length / 2)]);
  }
  if (dna.headingPx > 0 && dna.bodyPx > 0) {
    dna.jumpRatio = +(dna.headingPx / dna.bodyPx).toFixed(2);
  }
  if (totalBoxes > 0) {
    dna.sharpCornerRatio = +(sharpBoxes / totalBoxes).toFixed(2);
  }
  if (sectionPads.length > 0) {
    sectionPads.sort((a, b) => a - b);
    dna.sectionPadYPx = Math.round(sectionPads[Math.floor(sectionPads.length / 2)]);
  }
  const vw = Math.max(320, window.innerWidth || 1440);
  const vh = Math.max(320, window.innerHeight || 900);
  let emptyPts = 0, totalPts = 0;
  for (let gy = 0; gy < 10; gy++) {
    const sy = Math.round(((gy + 0.5) / 10) * vh);
    for (let gx = 0; gx < 12; gx++) {
      const sx = Math.round(((gx + 0.5) / 12) * vw);
      const hit = document.elementFromPoint(sx, sy);
      if (!hit) continue;
      totalPts++;
      const hTag = hit.tagName.toLowerCase();
      let busy = hTag === 'img' || hTag === 'svg' || hTag === 'video' || hTag === 'button' || Boolean(hit.closest('svg, button, a.btn, a.cta'));
      if (!busy) {
        for (let c = hit.firstChild; c; c = c.nextSibling) {
          if (c.nodeType === Node.TEXT_NODE && (c.nodeValue || '').trim()) {
            const rg = document.createRange();
            rg.selectNodeContents(c);
            const rects = rg.getClientRects();
            for (let ri = 0; ri < rects.length; ri++) {
              const rr = rects[ri];
              if (sx >= rr.left - 4 && sx <= rr.right + 4 && sy >= rr.top - 4 && sy <= rr.bottom + 4) {
                busy = true;
                break;
              }
            }
            if (busy) break;
          }
        }
      }
      if (!busy) emptyPts++;
    }
  }
  if (totalPts > 0) {
    dna.whitespaceRatio = +(emptyPts / totalPts).toFixed(3);
  }
  const sortedColors = Array.from(colors.entries()).sort((a, b) => b[1] - a[1]);
  const totalWeight = sortedColors.reduce((acc, e) => acc + e[1], 0) || 1;
  dna.palette = sortedColors.slice(0, 4).map(e => e[0]);
  dna.colorDistribution = sortedColors.slice(0, 4).map(e => ({ hex: e[0], share: +(e[1] / totalWeight).toFixed(3) }));
  const s = document.createElement('script');
  s.id = '__DESIGN_DNA_REPORT__';
  s.type = 'application/json';
  s.textContent = JSON.stringify(dna);
  document.body.appendChild(s);
})();
"""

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
            "gallery_url": str(raw.get("gallery_url") or "").strip(),
            "lane": str(raw.get("lane") or "editorial").strip().lower(),
            "preset": str(raw.get("preset") or "editorial-bold").strip(),
            "tags": [str(t).strip().lower() for t in (raw.get("tags") or []) if str(t).strip()],
            "jump_ratio": str(raw.get("jump_ratio") or "5.0x+").strip(),
            "grid_ratio": str(raw.get("grid_ratio") or "Asymmetric 7:5").strip(),
            "palette": [str(c).strip() for c in (raw.get("palette") or []) if str(c).strip()],
            "signature_moves": [str(m).strip() for m in (raw.get("signature_moves") or []) if str(m).strip()],
            "css_dna": raw.get("css_dna") if isinstance(raw.get("css_dna"), dict) else None,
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


def _build_ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    cafile = os.environ.get("SSL_CERT_FILE")
    if not cafile:
        try:
            import certifi  # type: ignore[import-not-found]
            cafile = certifi.where()
        except Exception:
            cafile = None
    if cafile and Path(cafile).is_file():
        ctx.load_verify_locations(cafile=cafile)
    return ctx


def fetch_url_text(url: str, timeout: int = 12, strict: bool = False) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_build_ssl_context()) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as exc:
        if strict:
            raise
        curl_bin = shutil.which("curl")
        if curl_bin:
            proc = subprocess.run(
                [curl_bin, "-fsSL", "--max-time", str(timeout), "-A", USER_AGENT, url],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout + 5,
            )
            if proc.returncode == 0 and proc.stdout:
                return proc.stdout
        raise exc


def find_headless_browser() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for cand in candidates:
        if os.path.exists(cand):
            return cand
    for cmd in ("msedge", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(cmd)
        if found:
            return found
    return None


def is_skipped_gallery_domain(href: str) -> bool:
    """Check hostname boundary against GALLERY_SKIP_DOMAINS without false positives on *x.com or query params."""
    try:
        host = (urlsplit(href).hostname or "").lower().strip(".")
    except Exception:
        return True
    if not host:
        return True
    return any(host == dom or host.endswith("." + dom) for dom in GALLERY_SKIP_DOMAINS)


def is_valid_css_dna(dna: dict[str, Any] | None) -> bool:
    """Return True only when CSS DNA probe captured real font/color/typography metrics (not an empty shell)."""
    if not isinstance(dna, dict):
        return False
    has_font = bool(str(dna.get("headingFont") or "").strip() or str(dna.get("bodyFont") or "").strip())
    has_palette = any(str(c).startswith("#") for c in (dna.get("palette") or []))
    has_size = int(dna.get("headingPx") or 0) > 0 or int(dna.get("bodyPx") or 0) > 0
    return bool(has_font and has_palette and has_size)


def extract_external_site_from_html(detail_html: str, title: str = "") -> str:
    """Resolve the showcased external website URL from a gallery entry HTML snippet or detail page."""
    anchors = re.findall(r'<a[^>]+href=["\'](https?://[^"\'#\s]+)["\'][^>]*>([\s\S]*?)</a>', detail_html or "", re.IGNORECASE)
    candidates: list[tuple[int, str]] = []
    norm_title = re.sub(r"\s+", "", (title or "").lower())

    for raw_href, inner_html in anchors:
        href = html.unescape(raw_href).strip()
        if is_skipped_gallery_domain(href):
            continue
        anchor_txt = html.unescape(re.sub(r"<[^>]+>", " ", inner_html or ""))
        anchor_clean = re.sub(r"\s+", "", anchor_txt.lower())
        priority = 1
        if norm_title and anchor_clean and (norm_title in anchor_clean or anchor_clean in norm_title):
            priority = 10
        elif "<img" in (inner_html or "").lower():
            priority = 5
        candidates.append((priority, href))

    if not candidates:
        return ""
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


def parse_sankou_listing_html(
    html_text: str,
    limit: int = 4,
    category_tags: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Parse SANKOU! (sankoudesign.com) top/category/search HTML cards into external site candidates."""
    body = re.split(r"<footer\b", html_text or "", maxsplit=1, flags=re.IGNORECASE)[0]
    parsed: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    base_cats = [str(c).strip() for c in (category_tags or []) if str(c).strip()]

    for m_li in re.finditer(r"<li\b[^>]*>([\s\S]*?)</li>", body, flags=re.IGNORECASE):
        chunk = m_li.group(1)
        m_gal = re.search(
            r'href=["\'](https?://(?:www\.)?sankoudesign\.com/web/[^"\'#\s]+)["\']',
            chunk,
            flags=re.IGNORECASE,
        )
        if not m_gal:
            continue
        gallery_url = html.unescape(m_gal.group(1)).strip()

        site_url = ""
        title = ""
        m_more = re.search(
            r'class=["\']site_more[^"\']*["\'][^>]*>[\s\S]*?<p>\s*<a[^>]+href=["\'](https?://[^"\'#\s]+)["\'][^>]*>([\s\S]*?)</a>',
            chunk,
            flags=re.IGNORECASE,
        )
        if m_more:
            cand_url = html.unescape(m_more.group(1)).strip()
            if not is_skipped_gallery_domain(cand_url):
                site_url = cand_url
                title = html.unescape(re.sub(r"<[^>]+>", " ", m_more.group(2))).strip()

        if not site_url:
            m_fig = re.search(
                r'<figure\b[^>]*>[\s\S]*?<a[^>]+href=["\'](https?://[^"\'#\s]+)["\'][^>]*>([\s\S]*?)</a>',
                chunk,
                flags=re.IGNORECASE,
            )
            if m_fig:
                cand_url = html.unescape(m_fig.group(1)).strip()
                if not is_skipped_gallery_domain(cand_url):
                    site_url = cand_url
                    m_alt = re.search(r'alt=["\']([^"\']+)["\']', m_fig.group(2), flags=re.IGNORECASE)
                    if m_alt:
                        title = html.unescape(m_alt.group(1)).strip()

        title = re.sub(r"\s+", " ", title).strip()
        if not site_url or not title or site_url in seen_urls:
            continue
        seen_urls.add(site_url)

        m_fav = re.search(r'data-favoritecount=["\'](\d+)["\']', chunk, flags=re.IGNORECASE)
        fav_count = int(m_fav.group(1)) if m_fav else 0
        cats = list(base_cats) if base_cats else ["sankou-curated"]
        if fav_count >= 5:
            cats.append(f"sankou-fav-{fav_count}")

        parsed.append(
            {
                "source_id": "sankou",
                "source_label": "SANKOU!",
                "lane": "web",
                "title": title,
                "gallery_url": gallery_url,
                "site_url": site_url,
                "categories": cats,
                "favorites": fav_count,
            }
        )
        if len(parsed) >= max(1, limit):
            break

    return parsed


def resolve_sankou_study_url(target: str = "", force_category: bool = False) -> tuple[str, list[str], bool]:
    """Resolve a SANKOU! category slug, Japanese search keyword, or direct SANKOU! URL."""
    q = (target or "").strip()
    if not q:
        return f"{SANKOU_BASE_URL}/", ["sankou-latest"], False
    if q.startswith(("https://", "http://")):
        host = (urlsplit(q).hostname or "").lower().strip(".")
        if host != "sankoudesign.com" and not host.endswith(".sankoudesign.com"):
            raise ValueError(f"SANKOU! direct URL must be on sankoudesign.com (got {q})")
        slug_m = re.search(r"/category/([^/?#]+)/?", q)
        tags = [slug_m.group(1)] if slug_m else ["sankou-direct"]
        return q, tags, False
    clean_slug = q.strip("/").lower()
    if force_category or re.fullmatch(r"[a-z0-9][a-z0-9-]*", clean_slug):
        can_fallback = not force_category
        return f"{SANKOU_BASE_URL}/category/{clean_slug}/", [clean_slug], can_fallback
    kw_tags = [tok for tok in re.split(r"\s+", q) if tok][:4]
    return f"{SANKOU_BASE_URL}/?s={quote(q)}", kw_tags or ["sankou-search"], False


def parse_jp_gallery_rss(xml_text: str, source_id: str, limit: int = 5) -> list[dict[str, Any]]:
    """Parse RSS items from I/O 3000 or MUUUUU.ORG into structured gallery candidates."""
    root = ET.fromstring(xml_text)
    parsed: list[dict[str, Any]] = []
    skip_cats = {"カテゴリ", "カラー"}
    for item in root.findall("./channel/item")[: max(1, limit)]:
        title = (item.findtext("title") or "").strip()
        gallery_link = (item.findtext("link") or "").strip()
        desc = (item.findtext("description") or "").strip()
        cats = [
            c.text.strip()
            for c in item.findall("category")
            if c.text and c.text.strip() and c.text.strip() not in skip_cats
        ]
        if not title or not gallery_link:
            continue
        direct_ext = extract_external_site_from_html(desc, title=title) if desc else ""
        parsed.append(
            {
                "source_id": source_id,
                "source_label": "I/O 3000" if source_id == "io3000" else "MUUUUU.ORG",
                "title": title,
                "gallery_url": gallery_link,
                "site_url": direct_ext,
                "categories": cats,
            }
        )
    return parsed


def extract_live_css_dna(site_url: str, browser_bin: str | None = None, timeout: int = 22, strict: bool = False) -> dict[str, Any] | None:
    """Fetch live HTML and run headless Edge/Chrome computed-style probe to extract real CSS DNA."""
    browser = browser_bin or find_headless_browser()
    if not browser:
        if strict:
            raise RuntimeError("Headless Edge/Chrome binary not found for CSS DNA extraction.")
        return None

    raw_html = fetch_url_text(site_url, timeout=12, strict=strict)
    # Strip heavy media streams (<video>, <audio>, <iframe>) that stall headless --dump-dom without affecting CSS/font layout
    sanitized_html = re.sub(r"<(?:video|audio|iframe)\b[^>]*>[\s\S]*?</(?:video|audio|iframe)>", "", raw_html, flags=re.IGNORECASE)
    sanitized_html = re.sub(r"<source\b[^>]*>", "", sanitized_html, flags=re.IGNORECASE)
    base_tag = f"<base href='{site_url}'>"
    if "<head" in sanitized_html.lower():
        injected = re.sub(r"(<head[^>]*>)", lambda m: m.group(1) + base_tag, sanitized_html, count=1, flags=re.IGNORECASE)
    else:
        injected = f"<head>{base_tag}</head>" + sanitized_html
    if "</body>" in injected.lower():
        injected = re.sub(
            r"</body>",
            lambda _: f"<script>{CSS_DNA_PROBE_JS}</script></body>",
            injected,
            count=1,
            flags=re.IGNORECASE,
        )
    else:
        injected = injected + f"<script>{CSS_DNA_PROBE_JS}</script>"

    with tempfile.TemporaryDirectory() as tmpdir:
        probe_path = Path(tmpdir) / "dna_probe.html"
        probe_path.write_text(injected, encoding="utf-8")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu-sandbox",
            "--no-first-run",
            "--virtual-time-budget=2800",
            "--window-size=1440,900",
            "--dump-dom",
            probe_path.resolve().as_uri(),
        ]
        proc_p = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        try:
            stdout_txt, _ = proc_p.communicate(timeout=timeout)
            rc = proc_p.returncode
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc_p.pid)],
                    capture_output=True,
                    timeout=5,
                )
            else:
                proc_p.kill()
            proc_p.communicate()
            if strict:
                raise RuntimeError(f"CSS DNA probe timed out after {timeout}s for {site_url}")
            return None
        m = re.search(r'<script[^>]*id="__DESIGN_DNA_REPORT__"[^>]*>(.*?)</script>', stdout_txt or "", re.DOTALL)
        if not m:
            if strict:
                raise RuntimeError(f"CSS DNA probe output missing for {site_url} (rc={rc})")
            return None
        return json.loads(m.group(1))


def build_entry_from_gallery_and_dna(item: dict[str, Any], dna: dict[str, Any] | None) -> dict[str, Any]:
    """Synthesize a high-signal corpus entry from Japanese gallery metadata + measured CSS DNA."""
    title = str(item.get("title") or "Untitled Site").strip()
    source_id = str(item.get("source_id") or "custom").strip()
    source_label = str(item.get("source_label") or "Live URL Inspection").strip()
    site_url = str(item.get("site_url") or item.get("gallery_url") or "").strip()
    gallery_url = str(item.get("gallery_url") or "").strip()
    cats = [str(c).strip() for c in (item.get("categories") or []) if str(c).strip()]
    cats_joined = " ".join(cats).lower()

    has_vertical = bool((dna or {}).get("hasVerticalRl")) or ("縦書" in cats_joined)
    h_font = str((dna or {}).get("headingFont") or "").strip()
    b_font = str((dna or {}).get("bodyFont") or "").strip()
    is_mincho_or_jp_mag = (
        has_vertical
        or any(k in cats_joined for k in ("和風", "雑誌風", "モダンクラシック", "情緒的"))
        or bool(SERIF_FONT_RE.search(f"{h_font} {b_font}"))
    )
    preset = "jp-magazine" if is_mincho_or_jp_mag else "editorial-bold"

    jump_val = float((dna or {}).get("jumpRatio") or 0)
    h_px = int((dna or {}).get("headingPx") or 0)
    b_px = int((dna or {}).get("bodyPx") or 16)
    px_scale_verified = bool(jump_val >= 2.5 and h_px >= 36 and b_px > 0)

    if px_scale_verified:
        jump_str = f"{jump_val:.1f}x ({h_px}px display / {b_px}px body)"
    elif "ジャンプ率の高い" in cats_joined:
        jump_str = "Target >= 5.5x (Visual/SVG Hero site; enforce clamp(56px, 8vw, 132px) display scale)"
    else:
        jump_str = "Target >= 4.5x (Visual/SVG Hero site; enforce clamp(52px, 7.5vw, 120px) display scale)"

    asym = str((dna or {}).get("asymSplitRatio") or "").strip()
    sharp = float((dna or {}).get("sharpCornerRatio") or 1.0)
    grid_str = f"{asym} asymmetric split (sharp-corner ratio {int(round(sharp * 100))}%)" if asym else (
        f"Asymmetric Japanese ma layout (sharp-corner ratio {int(round(sharp * 100))}%)"
    )

    palette = [str(c) for c in ((dna or {}).get("palette") or []) if str(c).startswith("#")]
    if not palette:
        palette = ["#F6F4EF", "#141413", "#B8332A"] if preset == "jp-magazine" else ["#0D0E11", "#F5F3EE", "#FF4D2D"]

    moves: list[str] = []
    if px_scale_verified and (h_font or b_font):
        moves.append(
            f"Measured Font & Scale Pairing: Display '{h_font or b_font}' ({h_px}px) x Body '{b_font or 'Noto Sans JP'}' ({b_px}px)"
        )
    elif h_font or b_font:
        font_pair_desc = f"Display '{h_font}'" if h_font else ""
        if b_font:
            font_pair_desc = f"{font_pair_desc} x Body '{b_font}'" if font_pair_desc else f"Body '{b_font}'"
        moves.append(f"Measured Font Family: {font_pair_desc} (pair with >= 4.5x editorial hero scale)")
    if sharp >= 0.85:
        moves.append(f"Anti-Box Structure: {int(round(sharp * 100))}% sharp corners (border-radius <= 2px); avoid rounded SaaS cards")
    if asym:
        moves.append(f"Asymmetric Column Rhythm: {asym} primary split instead of 50:50 or 3-column grid")
    if has_vertical:
        moves.append("Japanese Vertical Accent: combines writing-mode: vertical-rl display motif with horizontal body copy")
    if cats:
        moves.append("Curated Aesthetic Signals: " + " / ".join(cats[:6]))
    if not moves:
        moves.append("High-craft Japanese editorial rhythm with restrained color palette and generous whitespace")

    # Sanitize stored css_dna so sub-2.5x / 0px unmeasured DOM headings never pollute downstream brief tokens
    clean_dna: dict[str, Any] | None = None
    if is_valid_css_dna(dna) and isinstance(dna, dict):
        clean_dna = dict(dna)
        clean_dna["pxScaleVerified"] = px_scale_verified
        if not px_scale_verified:
            clean_dna["headingPx"] = 0
            clean_dna["jumpRatio"] = 0

    score = 4.45
    if px_scale_verified:
        score += 0.30 if jump_val >= 4.0 else 0.20
    if sharp >= 0.9:
        score += 0.10
    if asym or has_vertical:
        score += 0.10
    score = round(min(4.98, score), 2)

    url_key = site_url or gallery_url or title
    stable_hash = hashlib.sha1(url_key.encode("utf-8")).hexdigest()[:10]
    eid = f"jp-{source_id}-{stable_hash}"

    tags = ["japanese", "jp", "editorial", source_id, preset]
    for c in cats[:10]:
        tags.append(c.lower())
    if has_vertical:
        tags.append("vertical")

    return {
        "id": eid,
        "title": title,
        "source": source_label,
        "url": site_url,
        "gallery_url": gallery_url,
        "lane": str(item.get("lane") or "editorial").strip().lower(),
        "preset": preset,
        "tags": sorted(set(tags)),
        "jump_ratio": jump_str,
        "grid_ratio": grid_str,
        "palette": palette,
        "signature_moves": moves,
        "css_dna": clean_dna,
        "score": score,
        "updated_at": datetime.now().strftime("%Y-%m-%d"),
    }


def study_sankou_gallery(
    query_or_category: str = "",
    corpus_path: Path | None = None,
    limit: int = 3,
    force_category: bool = False,
    extract_dna: bool = True,
    ingest: bool = False,
    strict: bool = False,
) -> dict[str, Any]:
    """Study SANKOU! (sankoudesign.com) by category slug or keyword, extract live CSS DNA, and optionally ingest."""
    browser = find_headless_browser() if extract_dna else None
    if extract_dna and strict and not browser:
        raise RuntimeError("Headless Edge/Chrome is required in --strict mode for SANKOU! CSS DNA study.")

    study_url, cat_tags, can_fallback_search = resolve_sankou_study_url(
        query_or_category,
        force_category=force_category,
    )
    errors: list[str] = []
    candidates: list[dict[str, Any]] = []

    try:
        listing_html = fetch_url_text(study_url, timeout=14, strict=strict and not can_fallback_search)
        candidates = parse_sankou_listing_html(listing_html, limit=limit, category_tags=cat_tags)
    except Exception as exc:
        if not can_fallback_search:
            raise
        errors.append(f"sankou category lookup fallback ({study_url}): {exc}")

    if not candidates and can_fallback_search and query_or_category.strip():
        study_url = f"{SANKOU_BASE_URL}/?s={quote(query_or_category.strip())}"
        listing_html = fetch_url_text(study_url, timeout=14, strict=strict)
        candidates = parse_sankou_listing_html(
            listing_html,
            limit=limit,
            category_tags=[query_or_category.strip().lower()],
        )

    if strict and not candidates:
        raise RuntimeError(f"SANKOU! study found 0 matching sites at {study_url}")

    synthesized: list[dict[str, Any]] = []
    dna_extracted_count = 0
    for cand in candidates:
        target_url = cand.get("site_url") or ""
        dna: dict[str, Any] | None = None
        if extract_dna and browser and target_url:
            try:
                probed = extract_live_css_dna(target_url, browser_bin=browser, strict=False)
                if is_valid_css_dna(probed):
                    dna = probed
                    dna_extracted_count += 1
            except Exception as exc:
                errors.append(f"SANKOU! DNA probe warn ({target_url}): {exc}")
        synthesized.append(build_entry_from_gallery_and_dna(cand, dna))

    if strict and extract_dna and dna_extracted_count == 0:
        raise RuntimeError(
            f"Strict mode failed: 0 valid CSS DNA profiles extracted across {len(candidates)} SANKOU! sites ({study_url})."
        )

    ingest_res = ingest_entries(corpus_path, synthesized) if (ingest and corpus_path is not None and synthesized) else None
    return {
        "status": "OK",
        "query": query_or_category or "latest",
        "sankou_url": study_url,
        "candidates_found": len(candidates),
        "dna_extracted_count": dna_extracted_count,
        "recommendations": synthesized,
        "ingest": ingest_res,
        "warnings": errors,
    }


def render_sankou_study_markdown(report: dict[str, Any]) -> str:
    brief_like = {
        "query": f"SANKOU! Study ({report.get('query') or 'latest'})",
        "lane": "web",
        "corpus_size": len(report.get("recommendations") or []),
        "taste_feedback_count": 0,
        "recommendations": report.get("recommendations") or [],
        "active_anti_patterns": DEFAULT_ANTI_PATTERNS,
        "promoted_liked_patterns": [],
    }
    header = (
        f"- **SANKOU! Source URL**: {report.get('sankou_url')}\n"
        f"- **Sites Inspected**: `{report.get('candidates_found', 0)}` / "
        f"**Measured CSS DNA Extracted**: `{report.get('dna_extracted_count', 0)}`\n"
    )
    base_md = render_brief_markdown(brief_like)
    return base_md.replace("\n## Recommended High-Tension Reference Patterns\n", f"\n{header}\n## SANKOU! Measured Reference Sites\n", 1)


def crawl_jp_galleries(
    corpus_path: Path,
    limit_per_source: int = 4,
    extract_dna: bool = True,
    strict: bool = False,
) -> dict[str, Any]:
    """Crawl SANKOU!, I/O 3000 & MUUUUU.ORG galleries, resolve real site URLs, extract CSS DNA, and ingest."""
    browser = find_headless_browser() if extract_dna else None
    if extract_dna and strict and not browser:
        raise RuntimeError("Headless Edge/Chrome is required in --strict --extract-dna mode.")

    raw_candidates: list[dict[str, Any]] = []
    errors: list[str] = []

    # 1) SANKOU! (HTML card listing directly exposes external site URLs)
    try:
        sankou_html = fetch_url_text(f"{SANKOU_BASE_URL}/", timeout=14, strict=strict)
        sankou_items = parse_sankou_listing_html(
            sankou_html,
            limit=limit_per_source,
            category_tags=["sankou-latest"],
        )
        if strict and not sankou_items:
            raise RuntimeError(f"SANKOU! listing returned 0 cards from {SANKOU_BASE_URL}/")
        raw_candidates.extend(sankou_items)
    except Exception as exc:
        errors.append(f"sankou listing error ({SANKOU_BASE_URL}/): {exc}")
        if strict:
            raise

    # 2) I/O 3000 & MUUUUU.ORG (RSS feeds)
    for source_id, feed_url in JP_GALLERY_FEEDS.items():
        try:
            xml_txt = fetch_url_text(feed_url, timeout=12, strict=strict)
            items = parse_jp_gallery_rss(xml_txt, source_id=source_id, limit=limit_per_source)
            for it in items:
                if not it.get("site_url") and it.get("gallery_url"):
                    try:
                        detail_html = fetch_url_text(it["gallery_url"], timeout=10, strict=strict)
                        ext = extract_external_site_from_html(detail_html, title=it.get("title", ""))
                        if ext:
                            it["site_url"] = ext
                        elif strict:
                            raise RuntimeError(f"Could not resolve external site URL from {it['gallery_url']}")
                    except Exception as dex:
                        errors.append(f"{source_id} detail fetch warn ({it['gallery_url']}): {dex}")
                        if strict:
                            raise
                raw_candidates.append(it)
        except Exception as exc:
            errors.append(f"{source_id} feed error ({feed_url}): {exc}")
            if strict:
                raise

    synthesized: list[dict[str, Any]] = []
    dna_extracted_count = 0
    for cand in raw_candidates:
        target_url = cand.get("site_url") or ""
        dna: dict[str, Any] | None = None
        if extract_dna and browser and target_url:
            try:
                probed = extract_live_css_dna(target_url, browser_bin=browser, strict=False)
                if is_valid_css_dna(probed):
                    dna = probed
                    dna_extracted_count += 1
            except Exception as exc:
                errors.append(f"DNA probe warn ({target_url}): {exc}")
        synthesized.append(build_entry_from_gallery_and_dna(cand, dna))

    if strict and extract_dna and dna_extracted_count == 0:
        raise RuntimeError(f"Strict mode failed: 0 valid CSS DNA profiles extracted across {len(raw_candidates)} candidates.")

    ingest_res = ingest_entries(corpus_path, synthesized)
    return {
        "status": "OK",
        "sources_crawled": ["sankou", *JP_GALLERY_FEEDS.keys()],
        "candidates_found": len(raw_candidates),
        "dna_extracted_count": dna_extracted_count,
        "ingest": ingest_res,
        "sample_titles": [e["title"] for e in synthesized[:6]],
        "warnings": errors,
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
        dna = rec.get("css_dna")
        if isinstance(dna, dict):
            h_font = str(dna.get("headingFont") or "").strip()
            b_font = str(dna.get("bodyFont") or "").strip()
            h_px = int(dna.get("headingPx") or 0)
            b_px = int(dna.get("bodyPx") or 0)
            jump_v = float(dna.get("jumpRatio") or 0)
            sharp_pct = int(round(float(dna.get("sharpCornerRatio", 1.0)) * 100))
            if jump_v >= 2.5 and h_px >= 36 and b_px > 0:
                lines.append(
                    f"- **Measured CSS DNA**: `--font-display: {h_font or b_font}` (`{h_px}px`) / "
                    f"`--font-body: {b_font or 'Noto Sans JP'}` (`{b_px}px`) / "
                    f"`sharp-corners: {sharp_pct}%`"
                )
            elif h_font or b_font:
                font_tokens = []
                if h_font:
                    font_tokens.append(f"`--font-display: {h_font}`")
                if b_font:
                    font_tokens.append(f"`--font-body: {b_font}`")
                font_tokens.append(f"`sharp-corners: {sharp_pct}%`")
                lines.append("- **Measured CSS DNA**: " + " / ".join(font_tokens))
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


def _run_headless_with_cleanup(cmd: list[str], timeout: int = 25) -> tuple[int, str, str]:
    proc_p = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    try:
        out_txt, err_txt = proc_p.communicate(timeout=timeout)
        return proc_p.returncode, out_txt or "", err_txt or ""
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc_p.pid)], capture_output=True, timeout=5)
        else:
            proc_p.kill()
        proc_p.communicate()
        raise RuntimeError(f"Headless browser timed out after {timeout}s")


def probe_source_dna_and_screenshot(
    source: str,
    browser_bin: str | None = None,
    screenshot_out: Path | None = None,
    viewport: tuple[int, int] = (1440, 900),
    timeout: int = 25,
    strict: bool = False,
) -> dict[str, Any]:
    """Extract live computed CSS DNA (and optional screenshot) from either an HTTP(S) URL or a local HTML file."""
    browser = browser_bin or find_headless_browser()
    if not browser:
        if strict:
            raise RuntimeError("Headless Edge/Chrome binary not found.")
        return {"source": source, "css_dna": None, "screenshot": None}

    src = source.strip()
    is_http = src.startswith(("https://", "http://"))
    if is_http:
        raw_html = fetch_url_text(src, timeout=14, strict=strict)
        base_href = src
        screenshot_uri = src
    else:
        local_p = Path(src[7:] if src.startswith("file:///") else src).expanduser().resolve()
        if not local_p.is_file():
            raise FileNotFoundError(f"Local HTML source not found: {local_p}")
        raw_html = local_p.read_text(encoding="utf-8", errors="replace")
        base_href = local_p.parent.resolve().as_uri().rstrip("/") + "/"
        screenshot_uri = local_p.resolve().as_uri()

    sanitized = re.sub(r"<(?:video|audio|iframe)\b[^>]*>[\s\S]*?</(?:video|audio|iframe)>", "", raw_html, flags=re.IGNORECASE)
    sanitized = re.sub(r"<source\b[^>]*>", "", sanitized, flags=re.IGNORECASE)
    base_tag = f"<base href='{base_href}'>"
    if "<head" in sanitized.lower():
        injected = re.sub(r"(<head[^>]*>)", lambda m: m.group(1) + base_tag, sanitized, count=1, flags=re.IGNORECASE)
    else:
        injected = f"<head><meta charset='utf-8'>{base_tag}</head>" + sanitized
    if "</body>" in injected.lower():
        injected = re.sub(r"</body>", lambda _: f"<script>{CSS_DNA_PROBE_JS}</script></body>", injected, count=1, flags=re.IGNORECASE)
    else:
        injected = injected + f"<script>{CSS_DNA_PROBE_JS}</script>"

    w, h = viewport
    dna: dict[str, Any] | None = None
    with tempfile.TemporaryDirectory() as tmpdir:
        probe_path = Path(tmpdir) / "dna_probe.html"
        probe_path.write_text(injected, encoding="utf-8")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu-sandbox",
            "--no-first-run",
            "--virtual-time-budget=2800",
            f"--window-size={w},{h}",
            "--dump-dom",
            probe_path.resolve().as_uri(),
        ]
        rc, out_txt, _ = _run_headless_with_cleanup(cmd, timeout=timeout)
        m = re.search(r'<script[^>]*id="__DESIGN_DNA_REPORT__"[^>]*>(.*?)</script>', out_txt, re.DOTALL)
        if m:
            dna = json.loads(m.group(1))
        elif strict:
            raise RuntimeError(f"CSS DNA probe missing in DOM for {source} (rc={rc})")

    sc_saved: str | None = None
    if screenshot_out is not None:
        screenshot_out.parent.mkdir(parents=True, exist_ok=True)
        sc_cmd = [
            browser,
            "--headless=new",
            "--disable-gpu-sandbox",
            "--no-first-run",
            "--virtual-time-budget=3000",
            f"--window-size={w},{h}",
            f"--screenshot={str(screenshot_out.resolve())}",
            screenshot_uri,
        ]
        _run_headless_with_cleanup(sc_cmd, timeout=timeout)
        if screenshot_out.is_file() and screenshot_out.stat().st_size > 0:
            sc_saved = str(screenshot_out.resolve())
        elif strict:
            raise RuntimeError(f"Failed to capture screenshot for {source} -> {screenshot_out}")

    return {"source": source, "css_dna": dna, "screenshot": sc_saved}


def compare_reference_and_target(
    ref_source: str,
    target_source: str,
    out_dir: Path | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    """Principle 7: Side-by-side DOM metric & screenshot parity comparison between reference and target."""
    ref_png = (out_dir / "ref_1440x900.png") if out_dir else None
    tgt_png = (out_dir / "target_1440x900.png") if out_dir else None

    ref_res = probe_source_dna_and_screenshot(ref_source, screenshot_out=ref_png, strict=strict)
    tgt_res = probe_source_dna_and_screenshot(target_source, screenshot_out=tgt_png, strict=strict)

    ref_dna = ref_res.get("css_dna") or {}
    tgt_dna = tgt_res.get("css_dna") or {}
    if strict and (not is_valid_css_dna(ref_dna) or not is_valid_css_dna(tgt_dna)):
        raise RuntimeError("Strict compare failed: valid CSS DNA could not be extracted from both --ref and --target.")

    side_by_side_png: str | None = None
    if out_dir and ref_res.get("screenshot") and tgt_res.get("screenshot"):
        try:
            from PIL import Image, ImageDraw  # type: ignore[import-not-found]

            im_l = Image.open(ref_res["screenshot"]).convert("RGB")
            im_r = Image.open(tgt_res["screenshot"]).convert("RGB")
            gap = 24
            hdr = 44
            board_w = im_l.width + im_r.width + gap * 3
            board_h = max(im_l.height, im_r.height) + hdr + gap * 2
            board = Image.new("RGB", (board_w, board_h), (18, 20, 24))
            draw = ImageDraw.Draw(board)
            draw.text((gap, 14), f"REFERENCE: {ref_source[:68]}", fill=(235, 238, 245))
            draw.text((im_l.width + gap * 2, 14), f"TARGET: {target_source[:68]}", fill=(120, 220, 160))
            board.paste(im_l, (gap, hdr + gap))
            board.paste(im_r, (im_l.width + gap * 2, hdr + gap))
            sbs_path = out_dir / "side_by_side_compare.png"
            board.save(sbs_path, "PNG")
            side_by_side_png = str(sbs_path.resolve())
        except Exception:
            side_by_side_png = None

    metrics_cmp: list[dict[str, Any]] = []
    warnings: list[str] = []
    failures: list[str] = []

    def _num(d: dict[str, Any], k: str, default: float = 0.0) -> float:
        try:
            return float(d.get(k) if d.get(k) is not None else default)
        except Exception:
            return default

    r_jump = _num(ref_dna, "jumpRatio")
    t_jump = _num(tgt_dna, "jumpRatio")
    r_sharp = _num(ref_dna, "sharpCornerRatio", 1.0)
    t_sharp = _num(tgt_dna, "sharpCornerRatio", 1.0)
    r_ws = _num(ref_dna, "whitespaceRatio")
    t_ws = _num(tgt_dna, "whitespaceRatio")
    r_hpx = _num(ref_dna, "headingPx")
    t_hpx = _num(tgt_dna, "headingPx")
    r_bpx = _num(ref_dna, "bodyPx", 16)
    t_bpx = _num(tgt_dna, "bodyPx", 16)

    metrics_cmp.extend([
        {"metric": "headingPx", "ref": r_hpx, "target": t_hpx, "delta": round(t_hpx - r_hpx, 1)},
        {"metric": "bodyPx", "ref": r_bpx, "target": t_bpx, "delta": round(t_bpx - r_bpx, 1)},
        {"metric": "jumpRatio", "ref": r_jump, "target": t_jump, "delta": round(t_jump - r_jump, 2)},
        {"metric": "letterSpacingEm", "ref": _num(ref_dna, "letterSpacingEm"), "target": _num(tgt_dna, "letterSpacingEm"), "delta": round(_num(tgt_dna, "letterSpacingEm") - _num(ref_dna, "letterSpacingEm"), 3)},
        {"metric": "lineHeightRatio", "ref": _num(ref_dna, "lineHeightRatio"), "target": _num(tgt_dna, "lineHeightRatio"), "delta": round(_num(tgt_dna, "lineHeightRatio") - _num(ref_dna, "lineHeightRatio"), 2)},
        {"metric": "sharpCornerRatio", "ref": r_sharp, "target": t_sharp, "delta": round(t_sharp - r_sharp, 2)},
        {"metric": "whitespaceRatio", "ref": r_ws, "target": t_ws, "delta": round(t_ws - r_ws, 3)},
        {"metric": "logoWidthPx", "ref": _num(ref_dna, "logoWidthPx"), "target": _num(tgt_dna, "logoWidthPx"), "delta": round(_num(tgt_dna, "logoWidthPx") - _num(ref_dna, "logoWidthPx"), 1)},
        {"metric": "headingWidthPx", "ref": _num(ref_dna, "headingWidthPx"), "target": _num(tgt_dna, "headingWidthPx"), "delta": round(_num(tgt_dna, "headingWidthPx") - _num(ref_dna, "headingWidthPx"), 1)},
        {"metric": "sectionPadYPx", "ref": _num(ref_dna, "sectionPadYPx"), "target": _num(tgt_dna, "sectionPadYPx"), "delta": round(_num(tgt_dna, "sectionPadYPx") - _num(ref_dna, "sectionPadYPx"), 1)},
    ])

    if r_jump >= 2.5 and t_jump > 0 and t_jump < max(2.2, r_jump * 0.6):
        failures.append(f"Jump ratio collapsed vs reference ({t_jump}x vs ref {r_jump}x)")
    elif r_jump >= 2.5 and t_jump > 0 and t_jump < r_jump * 0.78:
        warnings.append(f"Jump ratio noticeably smaller than reference ({t_jump}x vs ref {r_jump}x)")

    if r_sharp >= 0.85 and t_sharp < r_sharp - 0.35:
        failures.append(f"Anti-Box parity regression: reference is sharp ({int(r_sharp*100)}%) but target introduced rounded boxes ({int(t_sharp*100)}%)")
    elif abs(t_sharp - r_sharp) > 0.25:
        warnings.append(f"Corner sharpness drift ({int(t_sharp*100)}% vs ref {int(r_sharp*100)}%)")

    if r_ws > 0.25 and t_ws > 0 and t_ws < r_ws - 0.18:
        failures.append(f"Whitespace density regression: target feels cramped ({int(t_ws*100)}% vs ref {int(r_ws*100)}%)")
    elif r_ws > 0.25 and t_ws > 0 and t_ws < r_ws - 0.10:
        warnings.append(f"Whitespace lower than reference ({int(t_ws*100)}% vs ref {int(r_ws*100)}%)")

    verdict = "FAIL" if failures else ("WARN" if warnings else "PASS")
    return {
        "verdict": verdict,
        "ref_source": ref_source,
        "target_source": target_source,
        "ref_screenshot": ref_res.get("screenshot"),
        "target_screenshot": tgt_res.get("screenshot"),
        "side_by_side_screenshot": side_by_side_png,
        "ref_dna": ref_dna,
        "target_dna": tgt_dna,
        "metrics_comparison": metrics_cmp,
        "failures": failures,
        "warnings": warnings,
    }


def render_compare_markdown(rep: dict[str, Any]) -> str:
    lines = [
        f"# Reference vs Target Side-by-Side Parity Audit (`{rep['verdict']}`)",
        "",
        f"- **Reference**: `{rep['ref_source']}`",
        f"- **Target**: `{rep['target_source']}`",
    ]
    if rep.get("side_by_side_screenshot"):
        lines.append(f"- **Side-by-Side Board**: `{rep['side_by_side_screenshot']}`")
    else:
        if rep.get("ref_screenshot"):
            lines.append(f"- **Ref Screenshot**: `{rep['ref_screenshot']}`")
        if rep.get("target_screenshot"):
            lines.append(f"- **Target Screenshot**: `{rep['target_screenshot']}`")
    lines.extend([
        f"- **Ref Palette**: `{', '.join((rep.get('ref_dna') or {}).get('palette') or [])}`",
        f"- **Target Palette**: `{', '.join((rep.get('target_dna') or {}).get('palette') or [])}`",
        "",
        "## DOM Quantitative Comparison",
        "",
        "| Metric | Reference | Target | Delta |",
        "| :--- | :---: | :---: | :---: |",
    ])
    for row in rep.get("metrics_comparison") or []:
        d_val = row["delta"]
        sign = "+" if isinstance(d_val, (int, float)) and d_val > 0 else ""
        lines.append(f"| `{row['metric']}` | `{row['ref']}` | `{row['target']}` | `{sign}{d_val}` |")
    if rep.get("failures"):
        lines.extend(["", "## Parity Failures (Must Fix)"])
        for f in rep["failures"]:
            lines.append(f"- [FAIL] {f}")
    if rep.get("warnings"):
        lines.extend(["", "## Parity Warnings"])
        for w in rep["warnings"]:
            lines.append(f"- [WARN] {w}")
    return "\n".join(lines) + "\n"


def generate_design_md_and_spec(
    source: str,
    corpus_path: Path,
    ledger_path: Path,
    lane: str = "editorial",
    title: str = "",
    strict: bool = False,
) -> tuple[str, dict[str, Any]]:
    """Export Stitch / Figma compatible DESIGN.md + /design-system design_spec.json from live URL/HTML or corpus query."""
    src = source.strip()
    is_http = src.startswith(("https://", "http://"))
    cand_local = Path(src[7:] if src.startswith("file:///") else src).expanduser()
    is_local_file = (not is_http) and cand_local.is_file()

    dna: dict[str, Any] = {}
    entry: dict[str, Any] = {}
    if is_http or is_local_file:
        probed = probe_source_dna_and_screenshot(src, strict=strict)
        raw_dna = probed.get("css_dna")
        if strict and not is_valid_css_dna(raw_dna):
            raise RuntimeError(f"Strict export-design-md failed: invalid CSS DNA from {src}")
        dna = raw_dna if isinstance(raw_dna, dict) else {}
        entry = build_entry_from_gallery_and_dna(
            {
                "source_id": "exported",
                "source_label": "Measured Source",
                "lane": lane,
                "title": title.strip() or (src if is_http else cand_local.stem),
                "site_url": src if is_http else "",
            },
            dna if is_valid_css_dna(dna) else None,
        )
    else:
        corpus = load_or_init_corpus(corpus_path)
        taste = compute_taste_profile(load_ledger(ledger_path))
        brief = query_design_brief(src, corpus, taste, lane=lane, top_k=1)
        recs = brief.get("recommendations") or []
        if not recs:
            raise RuntimeError(f"No design corpus entry matched query: {src}")
        entry = recs[0]
        dna = entry.get("css_dna") if isinstance(entry.get("css_dna"), dict) else {}

    proj_title = title.strip() or str(entry.get("title") or "Design System Specification")
    preset = str(entry.get("preset") or ("web-dashboard" if lane == "web" else "editorial-bold"))
    palette = [str(c) for c in (dna.get("palette") or entry.get("palette") or ["#0D0E11", "#F5F3EE", "#FF4D2D"])]
    while len(palette) < 3:
        palette.append("#FF4D2D" if len(palette) == 2 else "#F5F3EE")
    bg_hex, ink_hex, accent_hex = palette[0], palette[1], palette[2]
    h_font = str(dna.get("headingFont") or ("Shippori Mincho, Noto Serif JP, serif" if preset == "jp-magazine" else "Syne, Hiragino Kaku Gothic ProN, sans-serif"))
    b_font = str(dna.get("bodyFont") or "Inter, Noto Sans JP, Hiragino Sans, sans-serif")
    h_px = int(dna.get("headingPx") or (72 if lane == "editorial" else 40))
    b_px = int(dna.get("bodyPx") or 16)
    jump_v = round(h_px / max(10, b_px), 2)
    ls_em = float(dna.get("letterSpacingEm") if dna.get("letterSpacingEm") is not None else (-0.02 if lane == "editorial" else 0.0))
    lh_ratio = float(dna.get("lineHeightRatio") or (1.08 if lane == "editorial" else 1.3))
    sharp_pct = int(round(float(dna.get("sharpCornerRatio", 1.0)) * 100))
    ws_pct = int(round(float(dna.get("whitespaceRatio") or 0.40) * 100))
    asym = str(dna.get("asymSplitRatio") or ("7:5" if lane == "editorial" else "8:4"))

    spec_obj: dict[str, Any] = {
        "schema_version": 1,
        "title": proj_title,
        "source": src,
        "lane": lane,
        "preset": preset,
        "tokens": {
            "colors": {
                "surface_base_70pct": bg_hex,
                "ink_primary_25pct": ink_hex,
                "accent_spot_5pct": accent_hex,
                "measured_palette": palette,
            },
            "typography": {
                "font_display": h_font,
                "font_body": b_font,
                "hero_size_px": h_px,
                "body_size_px": b_px,
                "jump_ratio": jump_v,
                "display_letter_spacing_em": ls_em,
                "display_line_height": lh_ratio,
                "body_line_height": 1.75,
            },
            "layout": {
                "grid_split": asym,
                "target_whitespace_pct": max(35, min(55, ws_pct if ws_pct > 0 else 40)),
                "sharp_corner_pct": sharp_pct,
                "default_border_radius_px": 0 if sharp_pct >= 80 else 8,
                "section_padding_y_px": int(dna.get("sectionPadYPx") or 88),
            },
        },
        "guardrails": {
            "max_decorations_per_view": 2,
            "forbid_handdrawn_inline_svg": True,
            "forbid_bold_jp_palt_with_negative_tracking": True,
            "lockup_axis_tolerance_px": 2.0,
            "wcag_aa_min_contrast": 4.5,
        },
    }

    md_lines = [
        f"# DESIGN.md — {proj_title}",
        "",
        "## 1. Visual Direction & Mood",
        f"- **Lane / Preset**: `{lane}` / `{preset}`",
        f"- **DNA Source**: `{src}`",
        f"- **Spatial Tension**: Target `{spec_obj['tokens']['layout']['target_whitespace_pct']}%` intentional negative space with `{asym}` asymmetric focal hierarchy and `{sharp_pct}%` sharp geometry.",
        "",
        "## 2. Color System (70 : 25 : 5 Ratio)",
        f"- **Base Surface (70%)**: `{bg_hex}` (`--bg-canvas`)",
        f"- **Primary Ink / Secondary Surface (25%)**: `{ink_hex}` (`--ink-primary`)",
        f"- **Spot Accent (5%)**: `{accent_hex}` (`--accent-edge`)",
        f"- **Measured Palette**: `{', '.join(palette)}`",
        "- **Rule**: Maintain WCAG 2.1 AA contrast (`>= 4.5:1` body, `>= 3.0:1` display). Never use generic purple-cyan neon gradients.",
        "",
        "## 3. Typography & Japanese Lockup Precision",
        f"- **Display / Hero (`--font-display`)**: `{h_font}` — `{h_px}px` (`jump ratio {jump_v}x`), `line-height: {lh_ratio}`, `letter-spacing: {ls_em}em`",
        f"- **Body (`--font-body`)**: `{b_font}` — `{b_px}px`, `line-height: 1.75`, strict Japanese kinsoku (`line-break: strict`)",
        "- **Japanese Lockup Rules**:",
        "  - Align logo and primary headline left axis within `<= 2px` across PC (`1440x900`), Tablet (`768x1024`), and Mobile (`390x844`).",
        "  - Never combine heavy Japanese weights (`font-weight >= 800`) with `\"palt\" 1` and negative `letter-spacing`.",
        "  - Zero 1-character Japanese paragraph widows (`widow_1char`) at any breakpoint.",
        "",
        "## 4. Layout, Spacing & Component Rules",
        f"- **Primary Split**: `{asym}` asymmetric layout; avoid stacking uniform 3-column bordered rounded cards.",
        f"- **Corner Geometry**: Default `border-radius: {spec_obj['tokens']['layout']['default_border_radius_px']}px`; separate sections with whitespace and `1px` hairlines rather than heavy shadows.",
        f"- **Vertical Rhythm**: Section vertical padding `~{spec_obj['tokens']['layout']['section_padding_y_px']}px` (`clamp(48px, 7vw, 112px)`).",
        "- **Imagery & Illustrations**: Preserve natural aspect ratios (`>= 60%` width or full-bleed). Hand-drawn inline `<svg>` illustrations are strictly forbidden (use real photography or high-density generated raster/alpha cutouts; inline SVG allowed only for official logos and `<= 24px` UI icons).",
    ]
    return "\n".join(md_lines) + "\n", spec_obj


_CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_STYLE_BLOCK_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.IGNORECASE | re.DOTALL)
_INLINE_STYLE_RE = re.compile(r'\bstyle\s*=\s*["\']([^"\']+)["\']', re.IGNORECASE)
_HTML_TAG_STRIP_RE = re.compile(r"<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<[^>]+>", re.IGNORECASE | re.DOTALL)
_SHOWCASE_SELECTOR_RE = re.compile(
    r"(?:showcase|slide|curtain|mask|hero-bg|layer-bg|bg-layer|ken-burns|parallax|stage|reveal)",
    re.IGNORECASE,
)
_AI_SLOP_GRADIENT_A_RE = re.compile(r"(?:#(?:6366f1|7c3aed|8b5cf6|9333ea|a855f7|c084fc)|purple|violet|fuchsia|indigo)", re.IGNORECASE)
_AI_SLOP_GRADIENT_B_RE = re.compile(r"(?:#(?:06b6d4|22d3ee|38bdf8|ec4899|f472b6)|cyan|aqua|hotpink)", re.IGNORECASE)
_AI_SLOP_COPY_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bunleash(?:ing)?\s+the\s+power\b",
        r"\belevate\s+your\s+(?:workflow|business|experience|brand|digital)\b",
        r"\bseamless(?:ly)?\s+integrat(?:e|ion|ing)\b",
        r"\bsupercharge\s+your\b",
        r"\bin\s+today['’]s\s+fast-paced\b",
        r"\bnext-generation\s+(?:platform|solution|ai)\b",
        r"革新的なソリューションで(?:未来|ビジネス)を",
        r"次世代のプラットフォームで(?:可能性|未来)を",
    )
)


def audit_ui_craft(target_path: Path) -> dict[str, Any]:
    """
    Deterministic 0-token Design Engineering & Anti-Slop craft audit.
    Distills Vercel Web Interface Guidelines, Rauno Freiberg (interfaces.rauno.me),
    Emil Kowalski motion engineering (<350ms UI, no transition:all, custom easing),
    and Impeccable deterministic AI-slop detectors.
    """
    raw = target_path.read_text(encoding="utf-8", errors="replace")
    is_css_only = target_path.suffix.lower() == ".css"

    if is_css_only:
        css_raw = raw
        visible_text = ""
    else:
        style_blocks = _STYLE_BLOCK_RE.findall(raw)
        inline_styles = [f".__inline__ {{ {s} }}" for s in _INLINE_STYLE_RE.findall(raw)]
        css_raw = "\n".join(style_blocks + inline_styles)
        visible_text = html.unescape(_HTML_TAG_STRIP_RE.sub(" ", raw))

    has_slow_optout = "craft-allow-slow" in css_raw
    css_clean = _CSS_COMMENT_RE.sub("", css_raw)

    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    checks_passed: list[str] = []

    # 1. Emil Kowalski / Vercel: forbid `transition: all`
    trans_all_hits = re.findall(r"transition\s*:\s*[^;{}]*\ball\b", css_clean, re.IGNORECASE)
    if trans_all_hits:
        errors.append({
            "rule": "no_transition_all",
            "source": "Emil Kowalski / Vercel Web Interface Guidelines",
            "message": f"Found `transition: all` ({len(trans_all_hits)}x); causes layout thrashing and unintended property animation. List explicit properties (`transform`, `opacity`, `color`, `background-color`).",
        })
    else:
        checks_passed.append("no_transition_all")

    # 2. Emil Kowalski: UI interaction duration budget (<= 350ms for standard UI; showcase selectors exempted)
    slow_rules: list[str] = []
    if not has_slow_optout:
        for rule_m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css_clean):
            sel = rule_m.group(1).strip()
            body = rule_m.group(2)
            if _SHOWCASE_SELECTOR_RE.search(sel) or "@keyframes" in sel.lower():
                continue
            for tm in re.finditer(r"transition(?:-duration)?\s*:\s*([^;]+)", body, re.IGNORECASE):
                val = tm.group(1)
                for dur_m in re.finditer(r"(?<![a-zA-Z0-9_.-])(\d*\.?\d+)(ms|s)\b", val, re.IGNORECASE):
                    num = float(dur_m.group(1))
                    ms = num if dur_m.group(2).lower() == "ms" else num * 1000.0
                    if ms > 350.0:
                        slow_rules.append(f"{sel[:40]} ({int(round(ms))}ms)")
                        break
    if slow_rules:
        max_severe = any(
            int(re.search(r"\((\d+)ms\)", sr).group(1)) >= 800  # type: ignore[union-attr]
            for sr in slow_rules
            if re.search(r"\((\d+)ms\)", sr)
        )
        entry = {
            "rule": "ui_motion_duration_budget",
            "source": "Emil Kowalski (animations.dev)",
            "message": f"UI transitions exceed 350ms budget on non-showcase selectors: {', '.join(slow_rules[:4])}. Keep interactive controls under 150-300ms.",
        }
        if max_severe:
            errors.append(entry)
        else:
            warnings.append(entry)
    else:
        checks_passed.append("ui_motion_duration_budget")

    # 3. Emil Kowalski: generic `ease-in-out` overuse without custom cubic-bezier/spring
    ease_in_out_count = len(re.findall(r"\bease-in-out\b", css_clean, re.IGNORECASE))
    has_custom_curve = bool(re.search(r"\bcubic-bezier\s*\(|\blinear\s*\(", css_clean, re.IGNORECASE))
    if ease_in_out_count >= 3 and not has_custom_curve:
        warnings.append({
            "rule": "custom_easing_curves",
            "source": "Emil Kowalski (emilkowalski/skills)",
            "message": f"Generic `ease-in-out` used {ease_in_out_count}x with 0 custom `cubic-bezier()` / spring curves. Prefer asymmetric deceleration (e.g. `cubic-bezier(0.16, 1, 0.3, 1)`).",
        })
    else:
        checks_passed.append("custom_easing_curves")

    # 4. Vercel / Rauno: prefers-reduced-motion support when animations exist
    anim_count = len(re.findall(r"@keyframes\b|\btransition\s*:", css_clean, re.IGNORECASE))
    has_reduced_motion = bool(re.search(r"prefers-reduced-motion\s*:\s*reduce", css_clean, re.IGNORECASE))
    if anim_count >= 4 and not has_reduced_motion:
        warnings.append({
            "rule": "prefers_reduced_motion",
            "source": "Vercel Web Interface Guidelines / Rauno Freiberg",
            "message": f"Detected {anim_count} animation/transition blocks without `@media (prefers-reduced-motion: reduce)` fallback.",
        })
    else:
        checks_passed.append("prefers_reduced_motion")

    # 5. Vercel / Rauno / Linear: never strip focus outline without `:focus-visible`
    outline_stripped = bool(re.search(r"outline\s*:\s*(?:none|0(?:\b|px))", css_clean, re.IGNORECASE))
    has_focus_visible = bool(re.search(r":focus-visible\b", css_clean, re.IGNORECASE))
    if outline_stripped and not has_focus_visible:
        errors.append({
            "rule": "focus_visible_accessibility",
            "source": "Vercel Web Interface Guidelines",
            "message": "`outline: none/0` detected without `:focus-visible` keyboard focus ring replacement.",
        })
    else:
        checks_passed.append("focus_visible_accessibility")

    # 6. Impeccable / Taste Anti-Slop: neon purple-cyan gradient & heavy glassmorphism blur
    slop_grad_hits = 0
    for gm in re.finditer(r"(?:linear|radial)-gradient\s*\(([^;{}]+)\)", css_clean, re.IGNORECASE):
        g_arg = gm.group(1)
        if _AI_SLOP_GRADIENT_A_RE.search(g_arg) and _AI_SLOP_GRADIENT_B_RE.search(g_arg):
            slop_grad_hits += 1
    blur_hits = len(re.findall(r"backdrop-filter\s*:\s*blur\s*\(", css_clean, re.IGNORECASE))
    if slop_grad_hits > 0:
        errors.append({
            "rule": "anti_slop_palette",
            "source": "Impeccable (impeccable.style) / JIN Anti-Slop",
            "message": f"Generic AI purple/violet-to-cyan/pink gradient detected ({slop_grad_hits}x). Use disciplined 70:25:5 neutral + single deliberate spot color.",
        })
    elif blur_hits >= 4:
        warnings.append({
            "rule": "anti_slop_glassmorphism",
            "source": "Impeccable (impeccable.style)",
            "message": f"Heavy `backdrop-filter: blur()` repetition ({blur_hits}x); prefer crisp surface hierarchy and 1px hairlines.",
        })
    else:
        checks_passed.append("anti_slop_palette")

    # 7. Impeccable Anti-Slop: generic LLM filler copy
    copy_hits: list[str] = []
    if visible_text:
        for pat in _AI_SLOP_COPY_PATTERNS:
            m = pat.search(visible_text)
            if m:
                copy_hits.append(m.group(0).strip())
    if copy_hits:
        item = {
            "rule": "anti_slop_copy",
            "source": "Impeccable / Anti-Slop",
            "message": f"Generic AI filler copy detected: {', '.join(repr(x) for x in copy_hits[:3])}. Replace with concrete domain facts and metrics.",
        }
        if len(copy_hits) >= 2:
            errors.append(item)
        else:
            warnings.append(item)
    else:
        checks_passed.append("anti_slop_copy")

    # 8. Rauno / Vercel mobile viewport safety (`100vh` without `100svh`/`100dvh`)
    has_100vh = bool(re.search(r":\s*100vh\b", css_clean, re.IGNORECASE))
    has_svh_dvh = bool(re.search(r":\s*100(?:s|d|l)vh\b", css_clean, re.IGNORECASE))
    if has_100vh and not has_svh_dvh:
        warnings.append({
            "rule": "mobile_svh_viewport",
            "source": "Rauno Freiberg / Vercel Web Interface Guidelines",
            "message": "`100vh` used without `100svh` / `100dvh` fallback; causes mobile dynamic toolbar clipping/jumping.",
        })
    else:
        checks_passed.append("mobile_svh_viewport")

    # 9. Linear / Vercel numeric alignment (`tabular-nums` on KPI/price/data tables)
    has_numeric_ui = bool(
        not is_css_only
        and (
            re.search(r"<table\b", raw, re.IGNORECASE)
            or re.search(r'class\s*=\s*["\'][^"\']*(?:stat|kpi|metric|price|amount|counter)[^"\']*["\']', raw, re.IGNORECASE)
        )
    )
    has_tabular = bool(re.search(r"tabular-nums", css_clean, re.IGNORECASE))
    if has_numeric_ui and not has_tabular:
        warnings.append({
            "rule": "tabular_numerals",
            "source": "Linear Method / Vercel Web Interface Guidelines",
            "message": "Data table or KPI/metric UI detected without `font-variant-numeric: tabular-nums`.",
        })
    else:
        checks_passed.append("tabular_numerals")

    # 10. Emil Kowalski / Rauno: avoid sluggish `ease-in` on entry animations (`animation:` / `@keyframes`)
    entry_ease_in_hits = len(
        re.findall(r"animation(?:-timing-function)?\s*:[^;{}]*\bease-in\b(?!-out)", css_clean, re.IGNORECASE)
    )
    if entry_ease_in_hits > 0:
        warnings.append({
            "rule": "avoid_entry_ease_in",
            "source": "Emil Kowalski / Rauno Freiberg",
            "message": f"Detected `ease-in` on `animation` ({entry_ease_in_hits}x); accelerating entry motion feels sluggish. Use `ease-out` or `cubic-bezier(0.16, 1, 0.3, 1)` for entrances.",
        })
    else:
        checks_passed.append("avoid_entry_ease_in")

    # 11. Impeccable Anti-Slop: gradient-clipped heading text (`background-clip: text`)
    grad_text_hits = len(re.findall(r"(?:-webkit-)?background-clip\s*:\s*text\b", css_clean, re.IGNORECASE))
    if grad_text_hits > 0:
        gt_entry = {
            "rule": "anti_slop_gradient_text",
            "source": "Impeccable (impeccable.style)",
            "message": f"Gradient-clipped text (`background-clip: text`) detected ({grad_text_hits}x); hallmark AI-template cliché that degrades Japanese legibility. Use solid high-contrast ink.",
        }
        if grad_text_hits >= 2:
            errors.append(gt_entry)
        else:
            warnings.append(gt_entry)
    else:
        checks_passed.append("anti_slop_gradient_text")

    # 12. Impeccable Anti-Slop: repetitive thick `border-left: 3-8px solid` accent bars (>= 3 rules)
    left_stripe_hits = len(re.findall(r"border-left\s*:\s*(?:[3-9]|\d{2,})px\s+solid\b", css_clean, re.IGNORECASE))
    if left_stripe_hits >= 3:
        warnings.append({
            "rule": "anti_slop_left_accent_stripe",
            "source": "Impeccable (impeccable.style)",
            "message": f"Repetitive thick `border-left` accent stripe detected across {left_stripe_hits} CSS rules; replace mechanical callout stripes with typographic hierarchy or 1px hairlines.",
        })
    else:
        checks_passed.append("anti_slop_left_accent_stripe")

    # 13. Vercel Web Interface Guidelines: `<img>` intrinsic dimensions (`width`/`height` or CSS `aspect-ratio`) to prevent CLS
    if not is_css_only:
        img_tags = re.findall(r"<img\b[^>]*>", raw, re.IGNORECASE)
        has_css_img_aspect = bool(re.search(r"aspect-ratio\s*:", css_clean, re.IGNORECASE))
        unsized_imgs = [
            tag for tag in img_tags
            if not (re.search(r"\bwidth\s*=", tag, re.IGNORECASE) and re.search(r"\bheight\s*=", tag, re.IGNORECASE))
            and not re.search(r"aspect-ratio\s*:", tag, re.IGNORECASE)
        ]
        if unsized_imgs and not has_css_img_aspect:
            warnings.append({
                "rule": "image_cls_dimensions",
                "source": "Vercel Web Interface Guidelines",
                "message": f"Found {len(unsized_imgs)} `<img>` tag(s) missing explicit `width`/`height` attributes or `aspect-ratio` (causes Cumulative Layout Shift).",
            })
        else:
            checks_passed.append("image_cls_dimensions")

    score = max(0, 100 - (len(errors) * 25) - (len(warnings) * 8))
    verdict = "PASS" if len(errors) == 0 else "FAIL"
    return {
        "target": str(target_path),
        "verdict": verdict,
        "craft_score": score,
        "errors_count": len(errors),
        "warnings_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "checks_passed": checks_passed,
    }


def render_craft_audit_markdown(rep: dict[str, Any]) -> str:
    lines = [
        f"# Design Engineering & Anti-Slop Craft Audit — `{rep['verdict']}` (`{rep['craft_score']}/100`)",
        f"- **Target**: `{rep['target']}`",
        f"- **Errors**: `{rep['errors_count']}` | **Warnings**: `{rep['warnings_count']}` | **Passed Rules**: `{len(rep['checks_passed'])}`",
        "",
    ]
    if rep["errors"]:
        lines.append("## Blocking Errors (FAIL)")
        for e in rep["errors"]:
            lines.append(f"- **`{e['rule']}`** (*{e['source']}*): {e['message']}")
        lines.append("")
    if rep["warnings"]:
        lines.append("## Craft Warnings")
        for w in rep["warnings"]:
            lines.append(f"- **`{w['rule']}`** (*{w['source']}*): {w['message']}")
        lines.append("")
    if not rep["errors"] and not rep["warnings"]:
        lines.append(f"All {len(rep['checks_passed'])} Design Engineering & Anti-Slop craft gates passed with 0 issues.")
    return "\n".join(lines).rstrip() + "\n"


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

    p_cj = sub.add_parser("crawl-jp", help="Crawl curated Japanese design galleries (SANKOU!, I/O 3000 & MUUUUU.ORG) and extract live CSS DNA")
    p_cj.add_argument("--limit-per-source", type=int, default=4, help="Max recent sites to inspect per gallery")
    p_cj.add_argument("--no-dna", action="store_true", help="Skip headless browser CSS DNA probe (metadata only)")
    p_cj.add_argument("--strict", action="store_true", help="Fail non-zero if feed fetch or CSS DNA extraction fails")
    p_cj.add_argument("--corpus", default=None)
    p_cj.add_argument("--out", default=None, help="Optional JSON report path")

    p_sk = sub.add_parser("study-sankou", help="Study SANKOU! (sankoudesign.com) by category slug or keyword before building/modifying websites")
    p_sk.add_argument("target", nargs="?", default="", help="SANKOU! category slug (e.g. 'corporatesite', 'lp', 'recruit', 'comparison') or search keyword (e.g. '採用 製造業')")
    p_sk.add_argument("--limit", type=int, default=3, help="Number of showcased live sites to measure")
    p_sk.add_argument("--category", action="store_true", help="Force category URL lookup without search fallback")
    p_sk.add_argument("--no-dna", action="store_true", help="Skip headless browser CSS DNA probe")
    p_sk.add_argument("--ingest", action="store_true", help="Ingest measured SANKOU! patterns into dynamic corpus")
    p_sk.add_argument("--strict", action="store_true", help="Fail non-zero if 0 sites or 0 valid CSS DNA profiles extracted")
    p_sk.add_argument("--corpus", default=None)
    p_sk.add_argument("--out", default=None, help="Optional output file path (Markdown or JSON)")
    p_sk.add_argument("--json", action="store_true", help="Print JSON instead of Markdown study brief")

    p_iu = sub.add_parser("inspect-url", help="Extract live measured CSS DNA from any reference URL and optionally ingest into corpus")
    p_iu.add_argument("url", help="Target website URL to measure")
    p_iu.add_argument("--title", default="", help="Optional title when ingesting")
    p_iu.add_argument("--ingest", action="store_true", help="Save extracted DNA pattern into dynamic corpus")
    p_iu.add_argument("--strict", action="store_true", help="Fail non-zero if browser or DNA probe fails")
    p_iu.add_argument("--corpus", default=None)

    p_cmp = sub.add_parser("compare", help="Compare reference URL/HTML and target HTML/URL DOM metrics + side-by-side screenshots")
    p_cmp.add_argument("--ref", required=True, help="Reference website URL or local HTML path")
    p_cmp.add_argument("--target", required=True, help="Target built HTML path or URL")
    p_cmp.add_argument("--out-dir", default=None, help="Directory to save ref/target/side-by-side screenshots")
    p_cmp.add_argument("--out", default=None, help="Optional output report path (.md or .json)")
    p_cmp.add_argument("--json", action="store_true", help="Print JSON instead of Markdown report")
    p_cmp.add_argument("--strict", action="store_true", help="Fail non-zero on missing DNA or parity FAIL verdict")

    p_ex = sub.add_parser("export-design-md", help="Generate Stitch/Figma compatible DESIGN.md and design_spec.json from URL, HTML, or corpus query")
    p_ex.add_argument("--source", required=True, help="Reference URL, local HTML path, or corpus search query")
    p_ex.add_argument("--lane", choices=["editorial", "web", "print", "poster"], default="editorial")
    p_ex.add_argument("--title", default="", help="Project title for DESIGN.md")
    p_ex.add_argument("--out", default=None, help="Output path for DESIGN.md")
    p_ex.add_argument("--spec-out", default=None, help="Optional output path for design_spec.json")
    p_ex.add_argument("--corpus", default=None)
    p_ex.add_argument("--ledger", default=None)
    p_ex.add_argument("--json", action="store_true", help="Print JSON payload instead of DESIGN.md Markdown")
    p_ex.add_argument("--strict", action="store_true", help="Fail non-zero if live CSS DNA extraction fails")

    p_ac = sub.add_parser(
        "audit-craft",
        help="Run deterministic 0-token Design Engineering & Anti-Slop audit (Vercel / Rauno / Emil Kowalski / Impeccable rules)",
    )
    p_ac.add_argument("target", help="Target HTML or CSS file path to audit")
    p_ac.add_argument("--out", default=None, help="Optional output report path (.md or .json)")
    p_ac.add_argument("--json", action="store_true", help="Print JSON instead of Markdown")
    p_ac.add_argument("--strict", action="store_true", help="Exit non-zero on any blocking craft/anti-slop error")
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

    if args.command == "crawl-jp":
        res = crawl_jp_galleries(
            corpus_path=corpus_path,
            limit_per_source=max(1, args.limit_per_source),
            extract_dna=not args.no_dna,
            strict=args.strict,
        )
        payload_txt = json.dumps(res, ensure_ascii=False, indent=2)
        if args.out:
            out_p = Path(args.out).expanduser().resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(payload_txt + "\n", encoding="utf-8")
        print(payload_txt)
        return 0

    if args.command == "study-sankou":
        res = study_sankou_gallery(
            query_or_category=args.target,
            corpus_path=corpus_path,
            limit=max(1, args.limit),
            force_category=args.category,
            extract_dna=not args.no_dna,
            ingest=args.ingest,
            strict=args.strict,
        )
        rendered = json.dumps(res, ensure_ascii=False, indent=2) + "\n" if args.json else render_sankou_study_markdown(res)
        if args.out:
            out_p = Path(args.out).expanduser().resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(rendered, encoding="utf-8")
        print(rendered, end="")
        return 0

    if args.command == "inspect-url":
        probed = extract_live_css_dna(args.url, strict=args.strict)
        valid_dna = probed if is_valid_css_dna(probed) else None
        if args.strict and valid_dna is None:
            raise RuntimeError(f"Strict mode failed: invalid or empty CSS DNA extracted from {args.url}")
        entry = build_entry_from_gallery_and_dna(
            {
                "source_id": "inspected",
                "source_label": "Live Reference URL",
                "title": args.title.strip() or args.url,
                "site_url": args.url,
                "gallery_url": "",
                "categories": ["live-inspected"],
            },
            valid_dna,
        )
        out_obj: dict[str, Any] = {"url": args.url, "css_dna": valid_dna, "synthesized_entry": entry}
        if args.ingest:
            out_obj["ingest"] = ingest_entries(corpus_path, [entry])
        print(json.dumps(out_obj, ensure_ascii=False, indent=2))
        return 0 if (valid_dna is not None or not args.strict) else 1

    if args.command == "compare":
        out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else None
        rep = compare_reference_and_target(args.ref, args.target, out_dir=out_dir, strict=args.strict)
        rendered = json.dumps(rep, ensure_ascii=False, indent=2) + "\n" if args.json else render_compare_markdown(rep)
        if args.out:
            out_p = Path(args.out).expanduser().resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(rendered, encoding="utf-8")
        elif out_dir:
            (out_dir / ("compare_report.json" if args.json else "compare_report.md")).write_text(rendered, encoding="utf-8")
        print(rendered, end="")
        if args.strict and rep["verdict"] == "FAIL":
            return 1
        return 0

    if args.command == "export-design-md":
        design_md, spec_obj = generate_design_md_and_spec(
            source=args.source,
            corpus_path=corpus_path,
            ledger_path=ledger_path,
            lane=args.lane,
            title=args.title,
            strict=args.strict,
        )
        if args.out:
            out_p = Path(args.out).expanduser().resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(design_md, encoding="utf-8")
        if args.spec_out:
            sp_p = Path(args.spec_out).expanduser().resolve()
            sp_p.parent.mkdir(parents=True, exist_ok=True)
            sp_p.write_text(json.dumps(spec_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.json:
            print(json.dumps({"design_md": design_md, "design_spec": spec_obj}, ensure_ascii=False, indent=2))
        else:
            print(design_md, end="")
        return 0

    if args.command == "audit-craft":
        tgt_p = Path(args.target).expanduser().resolve()
        if not tgt_p.is_file():
            raise FileNotFoundError(f"Target file not found: {tgt_p}")
        rep = audit_ui_craft(tgt_p)
        rendered = json.dumps(rep, ensure_ascii=False, indent=2) + "\n" if args.json else render_craft_audit_markdown(rep)
        if args.out:
            out_p = Path(args.out).expanduser().resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(rendered, encoding="utf-8")
        print(rendered, end="")
        if args.strict and rep["verdict"] == "FAIL":
            return 1
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
