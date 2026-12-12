#!/usr/bin/env python3
"""Unit tests for design_radar.py (seed corpus, Taste Ledger weighting, anti-pattern promotion, Zero-Net-Bloat pruning)."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import design_radar as dr  # noqa: E402


class TestDesignRadar(unittest.TestCase):
    def test_brief_feedback_evolution_and_pruning(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            corpus_p = t / "corpus.json"
            ledger_p = t / "ledger.jsonl"

            # 1. Record feedback that boosts jp-magazine and penalizes editorial-bold + adds anti-pattern
            dr.record_feedback(
                ledger_path=ledger_p,
                project="brand_a",
                preset="jp-magazine",
                tension_score=5,
                overall_score=24,
                liked=["Vertical Mincho headline overlapping edge-bleed photo"],
            )
            dr.record_feedback(
                ledger_path=ledger_p,
                project="brand_b",
                preset="editorial-bold",
                tension_score=2,
                overall_score=14,
                avoid=["Avoid timid boxed 3-column feature grids"],
            )

            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_DIR / "design_radar.py"),
                    "brief",
                    "japanese brand editorial lp",
                    "--lane",
                    "editorial",
                    "--corpus",
                    str(corpus_p),
                    "--ledger",
                    str(ledger_p),
                    "--json",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
            brief = json.loads(proc.stdout)
            self.assertEqual(brief["taste_feedback_count"], 2)
            self.assertGreater(brief["preset_weights"]["jp-magazine"], brief["preset_weights"]["editorial-bold"])
            self.assertEqual(brief["recommendations"][0]["preset"], "jp-magazine")
            self.assertIn("Avoid timid boxed 3-column feature grids", brief["active_anti_patterns"])
            self.assertIn("Vertical Mincho headline overlapping edge-bleed photo", brief["promoted_liked_patterns"])

            # 2. Ingest > MAX_CORPUS_ENTRIES and verify Zero-Net-Bloat pruning
            batch = [
                {
                    "id": f"crawled-{i:03d}",
                    "title": f"Award Pattern {i}",
                    "source": "Godly",
                    "lane": "editorial",
                    "preset": "editorial-bold",
                    "score": 3.0 + (i % 20) * 0.1,
                }
                for i in range(dr.MAX_CORPUS_ENTRIES + 15)
            ]
            res = dr.ingest_entries(corpus_p, batch)
            self.assertEqual(res["total_entries"], dr.MAX_CORPUS_ENTRIES)
            self.assertGreater(res["pruned"], 0)

    def test_lane_filtering_and_japanese_title_fallback_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            corpus_p = t / "corpus.json"
            corpus = dr.load_or_init_corpus(corpus_p)
            taste = dr.compute_taste_profile([])

            # Strict lane filtering for web / poster / print
            b_web = dr.query_design_brief("ui", corpus, taste, lane="web", top_k=10)
            self.assertTrue(all(r["lane"] == "web" for r in b_web["recommendations"]))
            self.assertGreater(len(b_web["recommendations"]), 0)

            b_poster = dr.query_design_brief("poster", corpus, taste, lane="poster", top_k=10)
            self.assertTrue(all(r["lane"] == "poster" for r in b_poster["recommendations"]))
            self.assertGreater(len(b_poster["recommendations"]), 0)

            b_print = dr.query_design_brief("report", corpus, taste, lane="print", top_k=10)
            self.assertEqual(len(b_print["recommendations"]), 0)

            # Editorial lane includes editorial, poster, web
            b_ed = dr.query_design_brief("editorial", corpus, taste, lane="editorial", top_k=10)
            self.assertTrue(all(r["lane"] in ("editorial", "poster", "web") for r in b_ed["recommendations"]))
            self.assertGreaterEqual(len(b_ed["recommendations"]), 4)

            # Japanese-only titles without explicit `id` must generate distinct stable non-empty IDs
            ing = dr.ingest_entries(
                corpus_p,
                [
                    {"title": "和文ポスター事例", "source": "SANKOU!", "lane": "print", "score": 4.9},
                    {"title": "縦書きブランドサイト事例", "source": "I/O 3000", "lane": "editorial", "score": 4.9},
                ],
            )
            self.assertEqual(ing["added"], 2)
            reloaded = dr.load_or_init_corpus(corpus_p)
            jp_entries = [e for e in reloaded["entries"] if e["title"] in ("和文ポスター事例", "縦書きブランドサイト事例")]
            self.assertEqual(len(jp_entries), 2)
            self.assertTrue(all(e["id"].startswith("entry-") and len(e["id"]) > 8 for e in jp_entries))
            self.assertNotEqual(jp_entries[0]["id"], jp_entries[1]["id"])

            # Re-ingesting identical Japanese title updates idempotently without duplicating
            ing2 = dr.ingest_entries(corpus_p, [{"title": "和文ポスター事例", "source": "SANKOU!", "lane": "print", "score": 5.0}])
            self.assertEqual(ing2["added"], 0)
            self.assertEqual(ing2["updated"], 1)

    def test_feedback_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger_p = Path(tmp) / "ledger.jsonl"
            with self.assertRaises(ValueError):
                dr.record_feedback(ledger_p, "p", "editorial-bold", tension_score=6, overall_score=20)
            with self.assertRaises(ValueError):
                dr.record_feedback(ledger_p, "p", "editorial-bold", tension_score=4, overall_score=30)


if __name__ == "__main__":
    unittest.main()
