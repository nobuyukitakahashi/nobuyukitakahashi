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

    def test_jp_gallery_rss_external_link_and_css_dna_synthesis(self):
        io3000_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0"><channel>
          <item>
            <title>KYOTOPHONIE</title>
            <link>https://io3000.com/bm/kyotophonie/</link>
            <category>blue</category>
            <category>カテゴリ</category>
            <category>typography</category>
            <description><![CDATA[<figure><a href="https://kyotophonie.jp/"><img src="https://io3000.com/a.webp"></a></figure>]]></description>
          </item>
        </channel></rss>"""
        parsed_io = dr.parse_jp_gallery_rss(io3000_xml, "io3000", limit=5)
        self.assertEqual(len(parsed_io), 1)
        self.assertEqual(parsed_io[0]["site_url"], "https://kyotophonie.jp/")
        self.assertEqual(parsed_io[0]["categories"], ["blue", "typography"])

        muuuuu_detail_html = """
        <html><body>
          <a href="https://quoitworks.com/">運営会社</a>
          <a href="https://www.wixstudio-agency.com/?utm=muuuuu">Wix Studio</a>
          <a href="https://www.funtech.inc/ja/service">ファンテック サービスサイト</a>
        </body></html>
        """
        ext = dr.extract_external_site_from_html(muuuuu_detail_html, title="ファンテック サービスサイト")
        self.assertEqual(ext, "https://www.funtech.inc/ja/service")

        # Synthesize with vertical-rl Mincho DNA -> jp-magazine preset + Measured CSS DNA in brief
        sample_dna = {
            "headingPx": 120,
            "bodyPx": 16,
            "jumpRatio": 7.5,
            "headingFont": "Shippori Mincho, serif",
            "bodyFont": "Noto Sans JP, sans-serif",
            "hasVerticalRl": True,
            "sharpCornerRatio": 1.0,
            "asymSplitRatio": "8:2",
            "palette": ["#F6F4EF", "#141413", "#B8332A"],
        }
        entry = dr.build_entry_from_gallery_and_dna(
            {
                "source_id": "muuuuu",
                "source_label": "MUUUUU.ORG",
                "title": "京都茶寮 ブランドサイト",
                "site_url": "https://saryo-example.jp/",
                "gallery_url": "https://muuuuu.org/industry/food/99999.html",
                "categories": ["日本語サイト", "和風", "洗練されたタイポグラフィ・文字組み"],
            },
            sample_dna,
        )
        self.assertEqual(entry["preset"], "jp-magazine")
        self.assertIn("7.5x", entry["jump_ratio"])
        self.assertIn("8:2", entry["grid_ratio"])
        self.assertGreaterEqual(entry["score"], 4.9)

        with tempfile.TemporaryDirectory() as tmp:
            cp = Path(tmp) / "corpus.json"
            dr.ingest_entries(cp, [entry])
            # Second ingest of identical site URL must update idempotently
            ing2 = dr.ingest_entries(cp, [entry])
            self.assertEqual(ing2["added"], 0)
            self.assertEqual(ing2["updated"], 1)
            corpus = dr.load_or_init_corpus(cp)
            brief = dr.query_design_brief("京都茶寮 和風", corpus, dr.compute_taste_profile([]), lane="editorial", top_k=2)
            md = dr.render_brief_markdown(brief)
            self.assertIn("Measured CSS DNA", md)
            self.assertIn("Shippori Mincho, serif", md)
            self.assertIn("sharp-corners: 100%", md)

    def test_redteam_boundaries_sans_serif_domain_low_jump_and_strict(self):
        # 1) Domain boundary check: *x.com / *line.me* / ?utm_source=muuuuu.org must NOT be falsely skipped
        self.assertFalse(dr.is_skipped_gallery_domain("https://studio-plex.com/?utm_source=muuuuu.org"))
        self.assertFalse(dr.is_skipped_gallery_domain("https://online.media/projects"))
        self.assertTrue(dr.is_skipped_gallery_domain("https://x.com/design"))
        self.assertTrue(dr.is_skipped_gallery_domain("https://sub.muuuuu.org/page"))

        html_with_x_domain = '<a href="https://quoitworks.com/">運営</a><a href="https://studio-plex.com/?utm_source=muuuuu.org">STUDIO PLEX</a>'
        self.assertEqual(
            dr.extract_external_site_from_html(html_with_x_domain, title="STUDIO PLEX"),
            "https://studio-plex.com/?utm_source=muuuuu.org",
        )

        # 2) "sans-serif" must NEVER match "serif" -> must stay editorial-bold (not jp-magazine)
        #    AND low jump ratio (<2.5x: 28px/16px=1.75x) must NEVER inject 28px or fake 64px into brief / signature_moves
        low_jump_sans_dna = {
            "headingPx": 28,
            "bodyPx": 16,
            "jumpRatio": 1.75,
            "headingFont": "ShoraiSansStdN-Demi, sans-serif",
            "bodyFont": "ShoraiSansStdN-Medium, sans-serif",
            "hasVerticalRl": False,
            "sharpCornerRatio": 1.0,
            "asymSplitRatio": "8:2",
            "palette": ["#FFFFFF", "#0000FF", "#FF6400"],
        }
        sans_entry = dr.build_entry_from_gallery_and_dna(
            {
                "source_id": "io3000",
                "source_label": "I/O 3000",
                "title": "KYOTOPHONIE",
                "site_url": "https://kyotophonie.jp/",
                "gallery_url": "https://io3000.com/bm/kyotophonie/",
                "categories": ["blue", "typography"],
            },
            low_jump_sans_dna,
        )
        self.assertEqual(sans_entry["preset"], "editorial-bold")
        self.assertFalse(sans_entry["css_dna"]["pxScaleVerified"])
        self.assertEqual(sans_entry["css_dna"]["headingPx"], 0)
        moves_joined = "\n".join(sans_entry["signature_moves"])
        self.assertNotIn("28px", moves_joined)
        self.assertNotIn("64px", moves_joined)
        self.assertIn("ShoraiSansStdN-Demi, sans-serif", moves_joined)

        with tempfile.TemporaryDirectory() as tmp:
            cp = Path(tmp) / "corpus.json"
            dr.ingest_entries(cp, [sans_entry])
            brief = dr.query_design_brief("KYOTOPHONIE blue", dr.load_or_init_corpus(cp), dr.compute_taste_profile([]), lane="editorial", top_k=1)
            md = dr.render_brief_markdown(brief)
            self.assertNotIn("28px", md)
            self.assertNotIn("64px", md)
            self.assertIn("--font-display: ShoraiSansStdN-Demi, sans-serif", md)

        # 3) Empty/shell DNA validation
        self.assertFalse(dr.is_valid_css_dna(None))
        self.assertFalse(dr.is_valid_css_dna({}))
        self.assertFalse(dr.is_valid_css_dna({"headingPx": 0, "bodyPx": 0, "headingFont": "", "bodyFont": "", "palette": []}))
        self.assertTrue(dr.is_valid_css_dna(low_jump_sans_dna))

    def test_sankou_listing_parser_url_resolver_and_web_lane_matching(self):
        # 1) SANKOU! URL resolution: empty -> top, ASCII slug -> /category/<slug>/, JP keyword -> /?s=..., non-sankou URL -> ValueError
        u_top, tags_top, fb_top = dr.resolve_sankou_study_url("")
        self.assertEqual(u_top, "https://sankoudesign.com/")
        self.assertEqual(tags_top, ["sankou-latest"])
        self.assertFalse(fb_top)

        u_cat, tags_cat, fb_cat = dr.resolve_sankou_study_url("recruit")
        self.assertEqual(u_cat, "https://sankoudesign.com/category/recruit/")
        self.assertEqual(tags_cat, ["recruit"])
        self.assertTrue(fb_cat)

        u_kw, tags_kw, fb_kw = dr.resolve_sankou_study_url("採用 製造業")
        self.assertTrue(u_kw.startswith("https://sankoudesign.com/?s="))
        self.assertEqual(tags_kw, ["採用", "製造業"])
        self.assertFalse(fb_kw)

        with self.assertRaises(ValueError):
            dr.resolve_sankou_study_url("https://evil.example.com/category/lp/")

        # 2) SANKOU! HTML card parsing: extracts external site URL, unescapes entities, deduplicates, ignores footer drawer links
        sankou_html = """
        <html><body>
          <ul class="main_list">
            <li>
              <figure>
                <a href="https://www.ntt-west.co.jp/challenged/" target="_blank" rel="noopener">
                  <img src="https://sankoudesign.com/wp-content/uploads/a.jpg" alt="障がいのある方へ &#124; NTT 西日本 採用WEBサイト" />
                </a>
              </figure>
              <div class="site_more878473">
                <p><a href="https://www.ntt-west.co.jp/challenged/" target="_blank" rel="noopener">障がいのある方へ &#124; NTT 西日本 採用WEBサイト</a></p>
                <div class="btn">
                  <div class="m_btn"><a href="https://sankoudesign.com/web/nttwest-challenged/">detail</a></div>
                  <div class="f_btn"><div class="simplefavorite-button" data-favoritecount="7"></div></div>
                </div>
              </div>
            </li>
            <li>
              <figure><a href="https://www.ntt-west.co.jp/challenged/"><img alt="Duplicate must skip" /></a></figure>
              <div class="site_more878473">
                <p><a href="https://www.ntt-west.co.jp/challenged/">Duplicate</a></p>
                <div class="m_btn"><a href="https://sankoudesign.com/web/nttwest-challenged/">detail</a></div>
              </div>
            </li>
            <li>
              <figure><a href="https://nell.life/brand-renewal"><img alt="NELL ブランドサイト" /></a></figure>
              <div class="m_btn"><a href="https://sankoudesign.com/web/nell-brand/">detail</a></div>
            </li>
          </ul>
          <footer id="footer">
            <li>
              <div class="site_more999"><p><a href="https://footer-noise.example.com/">Noise</a></p></div>
              <a href="https://sankoudesign.com/web/noise/">noise</a>
            </li>
          </footer>
        </body></html>
        """
        cards = dr.parse_sankou_listing_html(sankou_html, limit=5, category_tags=["recruit"])
        self.assertEqual(len(cards), 2)
        self.assertEqual(cards[0]["site_url"], "https://www.ntt-west.co.jp/challenged/")
        self.assertEqual(cards[0]["title"], "障がいのある方へ | NTT 西日本 採用WEBサイト")
        self.assertEqual(cards[0]["gallery_url"], "https://sankoudesign.com/web/nttwest-challenged/")
        self.assertEqual(cards[0]["lane"], "web")
        self.assertIn("sankou-fav-7", cards[0]["categories"])
        self.assertEqual(cards[1]["site_url"], "https://nell.life/brand-renewal")

        # 3) SANKOU! entries (lane='web') match BOTH --lane web AND --lane editorial
        sankou_entry = dr.build_entry_from_gallery_and_dna(
            cards[0],
            {
                "headingPx": 72,
                "bodyPx": 16,
                "jumpRatio": 4.5,
                "headingFont": "Noto Sans JP, sans-serif",
                "bodyFont": "Noto Sans JP, sans-serif",
                "hasVerticalRl": False,
                "sharpCornerRatio": 0.92,
                "asymSplitRatio": "7:5",
                "palette": ["#FFFFFF", "#0F172A", "#005BAC"],
            },
        )
        self.assertEqual(sankou_entry["lane"], "web")
        self.assertEqual(sankou_entry["source"], "SANKOU!")
        with tempfile.TemporaryDirectory() as tmp:
            cp = Path(tmp) / "corpus.json"
            dr.ingest_entries(cp, [sankou_entry])
            loaded = dr.load_or_init_corpus(cp)
            b_web = dr.query_design_brief("採用 NTT", loaded, dr.compute_taste_profile([]), lane="web", top_k=3)
            b_ed = dr.query_design_brief("採用 NTT", loaded, dr.compute_taste_profile([]), lane="editorial", top_k=3)
            self.assertEqual(b_web["recommendations"][0]["id"], sankou_entry["id"])
            self.assertEqual(b_ed["recommendations"][0]["id"], sankou_entry["id"])


if __name__ == "__main__":
    unittest.main()
