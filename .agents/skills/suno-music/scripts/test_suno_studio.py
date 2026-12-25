#!/usr/bin/env python3
"""Deterministic unit & FFmpeg integration tests for Suno Premier + Studio suno_studio.py."""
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


def _write_dummy_midi(path: Path) -> None:
    # Minimal valid SMF Format 0 header + empty end-of-track chunk
    midi_bytes = (
        b"MThd\x00\x00\x00\x06\x00\x00\x00\x01\x01\xe0"
        b"MTrk\x00\x00\x00\x04\x00\xff\x2f\x00"
    )
    path.write_bytes(midi_bytes)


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
        self.assertTrue(res["commercial_ready"])
        self.assertTrue(any("mora" in w for w in res["warnings"]))
        self.assertTrue(any("ambiguous kanji" in w for w in res["warnings"]))

    def test_commercial_provenance_guard_for_free_tier(self) -> None:
        spec = {
            "title": "legacy_free_song",
            "style_tags": "acoustic j-pop",
            "instrumental": True,
            "exclude_styles": "vocals, singing",
            "loudness_profile": "cm_online_mix",
            "commercial_provenance": {
                "source_tier": "free_unknown",
                "premier_remake_completed": False,
            },
        }
        res_warn = suno_studio.validate_song_spec(spec, strict_commercial=False)
        self.assertTrue(res_warn["ok"])
        self.assertFalse(res_warn["commercial_ready"])
        self.assertTrue(any("06_Legal_Dept" in w for w in res_warn["warnings"]))

        res_strict = suno_studio.validate_song_spec(spec, strict_commercial=True)
        self.assertFalse(res_strict["ok"])

        spec["commercial_provenance"]["premier_remake_completed"] = True
        res_resolved = suno_studio.validate_song_spec(spec, strict_commercial=True)
        self.assertTrue(res_resolved["ok"])
        self.assertTrue(res_resolved["commercial_ready"])

    def test_twelve_stem_classification_and_zip_slip_guard(self) -> None:
        expected = {
            "01_Lead_Vocals.wav": "lead_vocals",
            "02_Backing_Vocals.wav": "backing_vocals",
            "03_Drums.wav": "drums",
            "04_Percussion_Claps.wav": "percussion",
            "05_Bass.wav": "bass",
            "06_Acoustic_Guitar.wav": "guitar",
            "07_Piano_Keys.wav": "keys",
            "08_Strings.wav": "strings",
            "09_Brass_Horns.wav": "brass",
            "10_Synth_Pad.wav": "synth",
            "11_FX_Riser.wav": "fx",
            "12_Other.wav": "other",
        }
        for fname, role in expected.items():
            self.assertEqual(suno_studio.classify_stem(fname), role)

        with tempfile.TemporaryDirectory(prefix="suno_zip_") as tmp:
            tmp_p = Path(tmp)
            evil_zip = tmp_p / "evil.zip"
            with zipfile.ZipFile(evil_zip, "w") as zf:
                zf.writestr("../escape.wav", b"bad")
            with self.assertRaises(RuntimeError):
                suno_studio.safe_extract_zip(evil_zip, tmp_p / "stems", tmp_p / "midi")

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

    def test_end_to_end_premier_studio_12stem_midi_pipeline(self) -> None:
        with tempfile.TemporaryDirectory(prefix="suno_e2e_") as tmp:
            tmp_root = Path(tmp)
            project_dir = tmp_root / "project_studio_cm"
            dl_dir = tmp_root / "downloads"
            dl_dir.mkdir(parents=True)

            # Existing file before prep (must NOT be ingested)
            old_wav = dl_dir / "old_unrelated.wav"
            _synthesize_wav(old_wav, duration_sec=2.0, freq=220.0)
            old_t = time.time() - 30.0
            os.utime(old_wav, (old_t, old_t))

            # 1. Plan Premier Studio workflow (brand song + 12 stems + MIDI)
            rc = suno_studio.main(
                [
                    "plan",
                    "--preset",
                    "brand_jingle_cm_vocal",
                    "--mode",
                    "studio",
                    "--title",
                    "iiden_cm_30s",
                    "--theme",
                    "まちの電気と笑顔",
                    "--source-query",
                    "飯田まちづくり電力のうた",
                    "--out-dir",
                    str(project_dir),
                ]
            )
            self.assertEqual(rc, 0)
            spec_path = project_dir / "song_spec.json"
            self.assertTrue(spec_path.is_file())
            spec_obj = json.loads(spec_path.read_text(encoding="utf-8"))
            self.assertEqual(spec_obj["suno_plan"], "Premier")
            self.assertEqual(spec_obj["workflow_mode"], "studio")
            self.assertEqual(spec_obj["studio_workflow"]["stem_separation"], "12_stems")
            self.assertTrue(spec_obj["studio_workflow"]["midi_transcription"])

            # 2. Prep Hybrid MCP + Suno Studio 2.1 Browser brief
            rc = suno_studio.main(
                [
                    "prep",
                    str(spec_path),
                    "--mode",
                    "studio",
                    "--out-dir",
                    str(project_dir),
                    "--downloads-dir",
                    str(dl_dir),
                ]
            )
            self.assertEqual(rc, 0)
            brief_path = project_dir / "suno_agent_brief.md"
            brief_text = brief_path.read_text(encoding="utf-8")
            self.assertIn("NO CAPTCHA / ANTI-BOT BYPASS", brief_text)
            self.assertIn("https://suno.com/studio", brief_text)
            self.assertIn("audio-stems-create", brief_text)
            self.assertIn("audio-midi", brief_text)

            # 3. Simulate Studio exports: Full Mix WAV + Multi-Stem/MIDI ZIP + standalone .mid
            new_wav = dl_dir / "iiden_cm_30s_studio_mix.wav"
            _synthesize_wav(new_wav, duration_sec=6.0, freq=330.0, sample_rate=44100)

            stem_lv = tmp_root / "Lead_Vocals.wav"
            stem_gtr = tmp_root / "Acoustic_Guitar.wav"
            stem_bass = tmp_root / "Bass.wav"
            mid_jingle = tmp_root / "jingle_motif.mid"
            _synthesize_wav(stem_lv, duration_sec=4.0, freq=520.0)
            _synthesize_wav(stem_gtr, duration_sec=4.0, freq=392.0)
            _synthesize_wav(stem_bass, duration_sec=4.0, freq=130.0)
            _write_dummy_midi(mid_jingle)

            stems_zip = dl_dir / "iiden_studio_12stems_and_midi.zip"
            with zipfile.ZipFile(stems_zip, "w") as zf:
                zf.write(stem_lv, arcname="Lead_Vocals.wav")
                zf.write(stem_gtr, arcname="Acoustic_Guitar.wav")
                zf.write(stem_bass, arcname="Bass.wav")
                zf.write(mid_jingle, arcname="jingle_motif.mid")

            standalone_mid = dl_dir / "chord_progression.midi"
            _write_dummy_midi(standalone_mid)

            # 4. Ingest + Master (-16.5 LUFS cm_online_mix, 4.0s) + Unity 48k/24b Stems + Audit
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
                    "--master-stems",
                    "--audit",
                    "--target-duration",
                    "4.0",
                    "--fade-out",
                    "0.8",
                ]
            )
            self.assertEqual(rc, 0)

            master_wav = project_dir / "masters" / "iiden_cm_30s_master_48k24b.wav"
            audit_png = project_dir / "masters" / "audio_audit_board.png"
            audit_json = project_dir / "masters" / "audio_audit.json"
            self.assertTrue(master_wav.is_file())
            self.assertTrue(audit_png.is_file())
            self.assertTrue(audit_json.is_file())
            self.assertLess(audit_png.stat().st_size, 1_500_000)

            probe = suno_studio.probe_audio(master_wav)
            self.assertEqual(probe["sample_rate"], 48000)
            self.assertEqual(probe["codec_name"], "pcm_s24le")
            self.assertAlmostEqual(probe["duration_sec"], 4.0, delta=0.2)

            # Verify unity-gain 48kHz/24bit converted stems exist
            master_stems = list((project_dir / "masters" / "stems").glob("*.wav"))
            self.assertEqual(len(master_stems), 3)
            stem_probe = suno_studio.probe_audio(master_stems[0])
            self.assertEqual(stem_probe["sample_rate"], 48000)
            self.assertEqual(stem_probe["codec_name"], "pcm_s24le")

            # Verify old unrelated file ignored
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
            self.assertEqual(len(manifest["tracks"]), 4)  # master + 3 unity-gain 48k24b stems
            self.assertEqual(len(manifest["midi_files"]), 2)  # zip .mid + standalone .midi
            sb_after = json.loads(sb_path.read_text(encoding="utf-8"))
            self.assertEqual(sb_after["bgm_source"], "suno_premier_hybrid")

    def test_mcp_lease_and_doctor_offline(self) -> None:
        with tempfile.TemporaryDirectory(prefix="suno_state_") as tmp_state:
            old_env = os.environ.get("AGY_LOCAL_STATE_DIR")
            os.environ["AGY_LOCAL_STATE_DIR"] = tmp_state
            try:
                self.assertEqual(suno_studio.main(["mcp-lease", "hold", "--hours", "6"]), 0)
                st = suno_studio.read_mcp_lease_status()
                self.assertEqual(st["profile"], "suno")
                self.assertTrue(st["active_for_suno"])

                self.assertEqual(suno_studio.main(["doctor", "--offline"]), 0)

                self.assertEqual(suno_studio.main(["mcp-lease", "release"]), 0)
                st_after = suno_studio.read_mcp_lease_status()
                self.assertEqual(st_after["profile"], "core")
                self.assertFalse(st_after["active_for_suno"])
            finally:
                if old_env is None:
                    os.environ.pop("AGY_LOCAL_STATE_DIR", None)
                else:
                    os.environ["AGY_LOCAL_STATE_DIR"] = old_env


if __name__ == "__main__":
    unittest.main()
