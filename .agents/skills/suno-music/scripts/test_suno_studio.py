#!/usr/bin/env python3
"""Deterministic unit & FFmpeg integration tests for suno_studio.py."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import suno_studio  # noqa: E402


def _synthesize_wav(path: Path, duration_sec: float = 4.0, freq: float = 440.0, sample_rate: int = 44100) -> None:
    ffmpeg = suno_studio.require_binary("ffmpeg")
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency={freq}:sample_rate={sample_rate}:duration={duration_sec}",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(path),
        ],
        check=True,
    )


class TestSunoStudio(unittest.TestCase):
    def test_mora_estimation_and_vocal_validation(self) -> None:
        self.assertGreaterEqual(suno_studio.estimate_mora_count("あさの ひかりに いきをすう"), 11)
        spec = {
            "title": "mv_test",
            "style_tags": "modern Japanese pop, clear female vocal",
            "instrumental": False,
            "loudness_profile": "mv_streaming",
            "lyrics_display": "[Chorus]\n明日の空へ飛ぶ",
            "lyrics_phonetic_suno": "[Chorus]\n明日の空へ\nこれはとてもながすぎるいちぎょうのテストフレーズで二十二モーラをこえてけいこくがでるはずです",
        }
        res = suno_studio.validate_song_spec(spec)
        self.assertTrue(res["ok"])
        self.assertTrue(any("mora" in w for w in res["warnings"]))
        self.assertTrue(any("ambiguous kanji" in w for w in res["warnings"]))

    def test_unbalanced_brackets_fail_validation(self) -> None:
        spec = {
            "title": "bad_tags",
            "style_tags": "j-pop",
            "instrumental": False,
            "loudness_profile": "mv_streaming",
            "lyrics_phonetic_suno": "[Chorus\nてすと",
        }
        res = suno_studio.validate_song_spec(spec)
        self.assertFalse(res["ok"])
        self.assertTrue(any("Unbalanced metatag brackets" in e for e in res["errors"]))

    def test_end_to_end_cm_bgm_pipeline(self) -> None:
        with tempfile.TemporaryDirectory(prefix="suno_e2e_") as tmp:
            tmp_root = Path(tmp)
            project_dir = tmp_root / "project_cm"
            dl_dir = tmp_root / "downloads"
            dl_dir.mkdir(parents=True)

            # Existing file before prep (must NOT be ingested)
            old_wav = dl_dir / "old_unrelated.wav"
            _synthesize_wav(old_wav, duration_sec=2.0, freq=220.0)
            old_t = time.time() - 30.0
            os.utime(old_wav, (old_t, old_t))

            # 1. Plan CM 30s BGM
            rc = suno_studio.main(
                [
                    "plan",
                    "--preset",
                    "cm_30s_cinematic",
                    "--title",
                    "brand_cm_30s",
                    "--theme",
                    "朝の光",
                    "--out-dir",
                    str(project_dir),
                ]
            )
            self.assertEqual(rc, 0)
            spec_path = project_dir / "song_spec.json"
            self.assertTrue(spec_path.is_file())

            # 2. Prep browser brief + Downloads baseline
            rc = suno_studio.main(
                [
                    "prep",
                    str(spec_path),
                    "--out-dir",
                    str(project_dir),
                    "--downloads-dir",
                    str(dl_dir),
                ]
            )
            self.assertEqual(rc, 0)
            brief_path = project_dir / "suno_agent_brief.md"
            self.assertTrue(brief_path.is_file())
            brief_text = brief_path.read_text(encoding="utf-8")
            self.assertIn("NO CAPTCHA / ANTI-BOT BYPASS", brief_text)
            self.assertIn("2-STAGE SELECTION GATE", brief_text)

            # 3. Simulate newly downloaded Suno Pro WAV + Stems ZIP
            new_wav = dl_dir / "brand_cm_30s_suno_takeA.wav"
            _synthesize_wav(new_wav, duration_sec=6.0, freq=330.0, sample_rate=44100)

            stem_v = tmp_root / "vocals.wav"
            stem_i = tmp_root / "instrumental.wav"
            _synthesize_wav(stem_v, duration_sec=2.0, freq=520.0)
            _synthesize_wav(stem_i, duration_sec=2.0, freq=260.0)
            stems_zip = dl_dir / "brand_cm_stems.zip"
            with zipfile.ZipFile(stems_zip, "w") as zf:
                zf.write(stem_v, arcname="vocals.wav")
                zf.write(stem_i, arcname="instrumental.wav")

            # 4. Ingest + Master (48kHz/24bit, -22 LUFS, trim to 4.0s) + Visual QA Board
            rc = suno_studio.main(
                [
                    "ingest",
                    str(spec_path),
                    "--out-dir",
                    str(project_dir),
                    "--downloads-dir",
                    str(dl_dir),
                    "--from-downloads",
                    "--master",
                    "--audit",
                    "--target-duration",
                    "4.0",
                    "--fade-out",
                    "0.8",
                ]
            )
            self.assertEqual(rc, 0)

            master_wav = project_dir / "masters" / "brand_cm_30s_master_48k24b.wav"
            audit_png = project_dir / "masters" / "audio_audit_board.png"
            audit_json = project_dir / "masters" / "audio_audit.json"
            self.assertTrue(master_wav.is_file())
            self.assertTrue(audit_png.is_file())
            self.assertTrue(audit_json.is_file())
            self.assertLess(audit_png.stat().st_size, 1_500_000)

            # Verify 48kHz / 24bit / ~4.0s / LUFS normalized near -22 LUFS
            probe = suno_studio.probe_audio(master_wav)
            self.assertEqual(probe["sample_rate"], 48000)
            self.assertEqual(probe["codec_name"], "pcm_s24le")
            self.assertAlmostEqual(probe["duration_sec"], 4.0, delta=0.2)

            audit_data = json.loads(audit_json.read_text(encoding="utf-8"))
            self.assertEqual(audit_data["verdict"], "PASS")
            self.assertIsNotNone(audit_data["loudness"]["input_i"])
            self.assertAlmostEqual(audit_data["loudness"]["input_i"], -22.0, delta=2.5)

            # Verify old unrelated file was ignored
            self.assertFalse((project_dir / "raw" / "old_unrelated.wav").exists())

            # 5. Export NLE + storyboard.json hook
            sb_path = tmp_root / "storyboard.json"
            sb_path.write_text(json.dumps({"title": "demo_cm", "scenes": []}), encoding="utf-8")
            rc = suno_studio.main(
                [
                    "export-nle",
                    str(spec_path),
                    "--out-dir",
                    str(project_dir),
                    "--target",
                    "davinci",
                    "--update-storyboard",
                    str(sb_path),
                ]
            )
            self.assertEqual(rc, 0)
            manifest = json.loads((project_dir / "audio" / "nle_audio_manifest.json").read_text(encoding="utf-8"))
            self.assertTrue(Path(manifest["primary_master_wav"]).is_file())
            self.assertEqual(len(manifest["tracks"]), 3)  # master + 2 stems
            sb_after = json.loads(sb_path.read_text(encoding="utf-8"))
            self.assertEqual(sb_after["bgm_source"], "suno_pro_hybrid")

    def test_doctor_offline(self) -> None:
        rc = suno_studio.main(["doctor", "--offline"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
