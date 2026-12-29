#!/usr/bin/env python3
"""
Unit & E2E tests for memory_ctl.py snapshot / handoff (Google Drive chat externalization & zero-history handoff).
"""
from __future__ import annotations

import base64
import http.server
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent / "memory_ctl.py"


class _MockConversationHandler(http.server.BaseHTTPRequestHandler):
    calls: list[tuple[str, dict, dict]] = []
    get_conv_response: dict = {}
    fail_non_pro_create: bool = False

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        hdrs = {k.lower(): v for k, v in self.headers.items()}
        self.__class__.calls.append((self.path, hdrs, body))

        if self.path.endswith("/GetConversation"):
            resp = self.__class__.get_conv_response or {
                "id": body.get("conversationId", ""),
                "metadata": {"rootConversationId": body.get("conversationId", "")},
            }
        elif self.path.endswith("/CreateConversation"):
            if self.__class__.fail_non_pro_create and body.get("model") != "pro":
                err_payload = json.dumps({"error": "unknown model"}).encode("utf-8")
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(err_payload)))
                self.end_headers()
                self.wfile.write(err_payload)
                return
            resp = {"conversation": {"id": "conv-new-zero-history-001", "title": body.get("title", "")}}
        elif self.path.endswith("/UpdateConversation"):
            resp = {"conversation": {"id": body.get("conversationId", ""), "annotations": body.get("annotations", {})}}
        elif self.path.endswith("/DeleteConversation"):
            resp = {}
        else:
            self.send_response(404)
            self.end_headers()
            return

        payload = json.dumps(resp).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class TestMemoryHandoff(unittest.TestCase):
    def _make_sample_transcript(self, root: Path) -> Path:
        tp = root / "conv-old-12345678" / ".system_generated" / "logs" / "transcript.jsonl"
        tp.parent.mkdir(parents=True, exist_ok=True)
        events = [
            {
                "step_index": 0,
                "type": "USER_INPUT",
                "created_at": "2026-12-10T01:00:00Z",
                "content": "<USER_REQUEST>\nふるさと合説CMを104社に更新して\n</USER_REQUEST>",
            },
            {
                "step_index": 1,
                "type": "PLANNER_RESPONSE",
                "created_at": "2026-12-10T01:00:05Z",
                "model": "gemini-4-neon-high",
                "input_tokens": 5000,
                "cache_read_tokens": 45000,
                "output_tokens": 600,
                "tool_calls": [
                    {
                        "name": "edit_file",
                        "args": {
                            "Path": "g:/マイドライブ/git/nobuyukitakahashi/02_Creative_Dept/aftereffects/drafts/furusato2026_cm/build_furusato2026_cm.jsx"
                        },
                    }
                ],
                "content": "104社への更新とQA PASSが完了しました。" + ("詳細ログ" * 400),
            },
        ]
        tp.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n", encoding="utf-8")
        return tp

    def test_01_snapshot_writes_bounded_handoff_and_archive(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            tp = self._make_sample_transcript(tmp)
            proj_dir = tmp / "drive_project"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "snapshot",
                    "--transcript",
                    str(tp),
                    "--project-dir",
                    str(proj_dir),
                    "--project",
                    "furusato2026_cm",
                    "--note",
                    "104社版CM・サムネイル納品完了",
                    "--next",
                    "次は本編ダイジェスト編集",
                    "--max-handoff-bytes",
                    "1800",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertTrue(out["ok"])
            self.assertLessEqual(out["handoff_bytes"], 1800)
            handoff_md = Path(out["handoff_path"]).read_text(encoding="utf-8")
            archive_md = Path(out["archive_path"]).read_text(encoding="utf-8")
            self.assertIn("104社版CM・サムネイル納品完了", handoff_md)
            self.assertIn("次は本編ダイジェスト編集", handoff_md)
            self.assertIn("ふるさと合説CMを104社に更新して", archive_md)

    def test_02_handoff_calls_conversation_service_and_archives_old(self) -> None:
        _MockConversationHandler.calls = []
        _MockConversationHandler.get_conv_response = {}
        _MockConversationHandler.fail_non_pro_create = False
        server = http.server.HTTPServer(("127.0.0.1", 0), _MockConversationHandler)
        port = server.server_port
        th = threading.Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                tmp = Path(td)
                tp = self._make_sample_transcript(tmp)
                proj_dir = tmp / "drive_project"
                env = os.environ.copy()
                env["ANTIGRAVITY_LS_ADDRESS"] = f"127.0.0.1:{port}"
                env["ANTIGRAVITY_CSRF_TOKEN"] = "test-csrf-token"
                env["ANTIGRAVITY_PROJECT_ID"] = "proj-agy-001"
                env["AGY_DISABLE_HANDOFF_NOTIFY"] = "1"
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(SCRIPT),
                        "handoff",
                        "--transcript",
                        str(tp),
                        "--conversation-id",
                        "conv-old-12345678",
                        "--project-dir",
                        str(proj_dir),
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env=env,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout)
                self.assertEqual(out["new_conversation_id"], "conv-new-zero-history-001")
                self.assertEqual(out["new_conversation_uri"], "conversation://conv-new-zero-history-001")
                self.assertTrue((out.get("new_conversation_pin_result") or {}).get("ok"))
                self.assertTrue((out.get("notification_result") or {}).get("skipped"))
                create_calls = [c for c in _MockConversationHandler.calls if c[0].endswith("/CreateConversation")]
                update_calls = [c for c in _MockConversationHandler.calls if c[0].endswith("/UpdateConversation")]
                self.assertEqual(len(create_calls), 1)
                self.assertEqual(len(update_calls), 2)
                c_path, c_hdr, c_body = create_calls[0]
                self.assertTrue(c_path.endswith("/CreateConversation"))
                self.assertEqual(c_hdr.get("x-antigravity-csrf-token"), "test-csrf-token")
                self.assertEqual(c_body.get("projectId"), "proj-agy-001")
                self.assertEqual(c_body.get("model"), "gemini-4-neon-high")
                self.assertEqual(
                    update_calls[0][2],
                    {"conversationId": "conv-new-zero-history-001", "annotations": {"pinned": True}},
                )
                self.assertEqual(
                    update_calls[1][2],
                    {"conversationId": "conv-old-12345678", "annotations": {"archived": True, "pinned": False}},
                )
                marker = json.loads((tp.parent / "handoff_state.json").read_text(encoding="utf-8"))
                self.assertTrue(marker.get("done"))
                self.assertEqual(marker.get("new_conversation_id"), "conv-new-zero-history-001")
        finally:
            server.shutdown()
            server.server_close()

    def test_03_tier4_quarantine_blocks_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            tp = self._make_sample_transcript(tmp)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "snapshot",
                    "--transcript",
                    str(tp),
                    "--project-dir",
                    str(tmp / "70_法的責任調査"),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 2)

    def test_04_tier4_quarantine_blocks_auto_inferred_and_external_read_paths(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            # Case A: Auto-inferred repo Tier-4 project folder with zero CLI flags
            tp_a = tmp / "conv-t4-a" / ".system_generated" / "logs" / "transcript.jsonl"
            tp_a.parent.mkdir(parents=True, exist_ok=True)
            tp_a.write_text(
                json.dumps(
                    {
                        "step_index": 1,
                        "type": "PLANNER_RESPONSE",
                        "model": "gemini-4-carbon-high",
                        "tool_calls": [
                            {
                                "name": "read_file",
                                "args": {"Path": "g:/マイドライブ/git/nobuyukitakahashi/01_Research_Dept/projects/70_法的責任調査/note.md"},
                            }
                        ],
                        "content": "確認しました",
                    },
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )
            proc_a = subprocess.run(
                [sys.executable, str(SCRIPT), "snapshot", "--transcript", str(tp_a)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_a.returncode, 2, proc_a.stdout)
            self.assertTrue(json.loads(proc_a.stdout).get("blocked"))

            # Case B: External Drive Tier-4 read path that would otherwise fall back to 00_COO/task_logs/sessions/
            tp_b = tmp / "conv-t4-b" / ".system_generated" / "logs" / "transcript.jsonl"
            tp_b.parent.mkdir(parents=True, exist_ok=True)
            tp_b.write_text(
                json.dumps(
                    {
                        "step_index": 1,
                        "type": "PLANNER_RESPONSE",
                        "model": "gemini-4-carbon-high",
                        "tool_calls": [
                            {
                                "name": "read_file",
                                "args": {"Path": "G:/マイドライブ/My Documents/70_法的責任調査/secret.md"},
                            }
                        ],
                        "content": "確認しました",
                    },
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )
            proc_b = subprocess.run(
                [sys.executable, str(SCRIPT), "handoff", "--transcript", str(tp_b), "--dry-run"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_b.returncode, 2, proc_b.stdout)
            self.assertTrue(json.loads(proc_b.stdout).get("blocked"))

    def test_05_handoff_normalizes_display_model_and_falls_back_to_pro_on_400(self) -> None:
        _MockConversationHandler.calls = []
        _MockConversationHandler.get_conv_response = {}
        _MockConversationHandler.fail_non_pro_create = True
        server = http.server.HTTPServer(("127.0.0.1", 0), _MockConversationHandler)
        port = server.server_port
        th = threading.Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                tmp = Path(td)
                tp = tmp / "conv-disp" / ".system_generated" / "logs" / "transcript.jsonl"
                tp.parent.mkdir(parents=True, exist_ok=True)
                tp.write_text(
                    json.dumps(
                        {
                            "step_index": 0,
                            "type": "USER_INPUT",
                            "content": "<USER_REQUEST>test</USER_REQUEST>\nchanged setting `Model Selection` from None to Gemini 4 Carbon (High).",
                        },
                        ensure_ascii=False,
                    )
                    + "\n",
                    encoding="utf-8",
                )
                env = os.environ.copy()
                env["ANTIGRAVITY_LS_ADDRESS"] = f"127.0.0.1:{port}"
                env["ANTIGRAVITY_CSRF_TOKEN"] = "csrf-tok"
                env["AGY_DISABLE_HANDOFF_NOTIFY"] = "1"
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(SCRIPT),
                        "handoff",
                        "--transcript",
                        str(tp),
                        "--conversation-id",
                        "conv-disp",
                        "--project-dir",
                        str(tmp / "proj"),
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env=env,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout)
                self.assertEqual(out.get("model_fallback_used"), "pro")
                create_models = [c[2].get("model") for c in _MockConversationHandler.calls if c[0].endswith("/CreateConversation")]
                self.assertEqual(create_models, ["gemini-4-carbon-high", "pro"])
        finally:
            _MockConversationHandler.fail_non_pro_create = False
            server.shutdown()
            server.server_close()

    def test_06_handoff_skips_child_subagent_conversation(self) -> None:
        _MockConversationHandler.calls = []
        _MockConversationHandler.get_conv_response = {
            "id": "conv-child-sub-01",
            "metadata": {
                "parentConversationId": "conv-parent-root-01",
                "rootConversationId": "conv-parent-root-01",
            },
        }
        _MockConversationHandler.fail_non_pro_create = False
        server = http.server.HTTPServer(("127.0.0.1", 0), _MockConversationHandler)
        port = server.server_port
        th = threading.Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                tmp = Path(td)
                tp = self._make_sample_transcript(tmp)
                env = os.environ.copy()
                env["ANTIGRAVITY_LS_ADDRESS"] = f"127.0.0.1:{port}"
                env["ANTIGRAVITY_CSRF_TOKEN"] = "csrf-tok"
                env["AGY_DISABLE_HANDOFF_NOTIFY"] = "1"
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(SCRIPT),
                        "handoff",
                        "--transcript",
                        str(tp),
                        "--conversation-id",
                        "conv-child-sub-01",
                        "--project-dir",
                        str(tmp / "proj"),
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env=env,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout)
                self.assertTrue(out.get("skipped"))
                create_calls = [c for c in _MockConversationHandler.calls if c[0].endswith("/CreateConversation")]
                self.assertEqual(len(create_calls), 0)
        finally:
            _MockConversationHandler.get_conv_response = {}
            server.shutdown()
            server.server_close()

    def test_07_copied_local_bin_resolves_google_drive_workspace_root(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            fake_home = tmp / "fake_home"
            copied_bin = fake_home / ".local" / "bin" / "memory_ctl.py"
            copied_bin.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(SCRIPT, copied_bin)

            fake_drive_repo = tmp / "fake_google_drive" / "git" / "nobuyukitakahashi"
            (fake_drive_repo / "00_COO").mkdir(parents=True, exist_ok=True)
            (fake_drive_repo / "AGENTS.md").write_text("# JIN Root\n", encoding="utf-8")

            tp = tmp / "conv-copy-bin" / ".system_generated" / "logs" / "transcript.jsonl"
            tp.parent.mkdir(parents=True, exist_ok=True)
            tp.write_text(
                "\n".join(
                    [
                        json.dumps(
                            {"step_index": 0, "type": "USER_INPUT", "content": "<USER_REQUEST>原稿を更新して</USER_REQUEST>"},
                            ensure_ascii=False,
                        ),
                        json.dumps(
                            {
                                "step_index": 1,
                                "type": "PLANNER_RESPONSE",
                                "model": "gemini-4-carbon-high",
                                "tool_calls": [
                                    {
                                        "name": "edit_file",
                                        "args": {
                                            "Path": (
                                                fake_drive_repo
                                                / "02_Creative_Dept"
                                                / "writing"
                                                / "drafts"
                                                / "sample_article"
                                                / "draft.md"
                                            ).as_posix()
                                        },
                                    }
                                ],
                                "content": "更新しました。",
                            },
                            ensure_ascii=False,
                        ),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            proc = subprocess.run(
                [
                    sys.executable,
                    str(copied_bin),
                    "snapshot",
                    "--transcript",
                    str(tp),
                ],
                cwd=str(fake_drive_repo),
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertTrue(out["ok"])
            expected_sessions = (
                fake_drive_repo / "02_Creative_Dept" / "writing" / "drafts" / "sample_article" / "sessions"
            ).resolve()
            self.assertEqual(Path(out["sessions_dir"]).resolve(), expected_sessions)
            self.assertTrue((expected_sessions / "HANDOFF_latest.md").is_file())
            self.assertFalse((fake_home / "02_Creative_Dept").exists())

    def test_08_handoff_no_pin_and_no_notify_flags(self) -> None:
        _MockConversationHandler.calls = []
        _MockConversationHandler.get_conv_response = {}
        _MockConversationHandler.fail_non_pro_create = False
        server = http.server.HTTPServer(("127.0.0.1", 0), _MockConversationHandler)
        port = server.server_port
        th = threading.Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                tmp = Path(td)
                tp = self._make_sample_transcript(tmp)
                env = os.environ.copy()
                env["ANTIGRAVITY_LS_ADDRESS"] = f"127.0.0.1:{port}"
                env["ANTIGRAVITY_CSRF_TOKEN"] = "csrf-tok"
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(SCRIPT),
                        "handoff",
                        "--transcript",
                        str(tp),
                        "--conversation-id",
                        "conv-old-12345678",
                        "--project-dir",
                        str(tmp / "proj"),
                        "--no-pin",
                        "--no-notify",
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env=env,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout)
                self.assertNotIn("new_conversation_pin_result", out)
                self.assertNotIn("notification_result", out)
                update_calls = [c for c in _MockConversationHandler.calls if c[0].endswith("/UpdateConversation")]
                self.assertEqual(len(update_calls), 1)
                self.assertEqual(
                    update_calls[0][2],
                    {"conversationId": "conv-old-12345678", "annotations": {"archived": True}},
                )
        finally:
            server.shutdown()
            server.server_close()

    def test_09_handoff_keep_old_still_unpins_old_when_pin_enabled(self) -> None:
        _MockConversationHandler.calls = []
        _MockConversationHandler.get_conv_response = {}
        _MockConversationHandler.fail_non_pro_create = False
        server = http.server.HTTPServer(("127.0.0.1", 0), _MockConversationHandler)
        port = server.server_port
        th = threading.Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                tmp = Path(td)
                tp = self._make_sample_transcript(tmp)
                env = os.environ.copy()
                env["ANTIGRAVITY_LS_ADDRESS"] = f"127.0.0.1:{port}"
                env["ANTIGRAVITY_CSRF_TOKEN"] = "csrf-tok"
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(SCRIPT),
                        "handoff",
                        "--transcript",
                        str(tp),
                        "--conversation-id",
                        "conv-old-12345678",
                        "--project-dir",
                        str(tmp / "proj"),
                        "--keep-old",
                        "--no-notify",
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env=env,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                update_calls = [c for c in _MockConversationHandler.calls if c[0].endswith("/UpdateConversation")]
                self.assertEqual(len(update_calls), 2)
                self.assertEqual(
                    update_calls[0][2],
                    {"conversationId": "conv-new-zero-history-001", "annotations": {"pinned": True}},
                )
                self.assertEqual(
                    update_calls[1][2],
                    {"conversationId": "conv-old-12345678", "annotations": {"pinned": False}},
                )
        finally:
            server.shutdown()
            server.server_close()

    def test_10_send_handoff_notification_cross_platform_mocked(self) -> None:
        spec = importlib.util.spec_from_file_location("memory_ctl_mod", SCRIPT)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        # Case A: Env opt-out
        with mock.patch.dict(os.environ, {"AGY_DISABLE_HANDOFF_NOTIFY": "1"}):
            res_skip = mod.send_handoff_notification("T", "B")
            self.assertFalse(res_skip["sent"])
            self.assertTrue(res_skip["skipped"])

        # Case B: Windows WinRT Toast XML escaping + Enabled / DisabledForUser handling
        captured: dict[str, list[str]] = {}

        def fake_win_run(cmd, **kwargs):
            captured["cmd"] = cmd
            return subprocess.CompletedProcess(cmd, 0, stdout="OK|electron.app.Antigravity|Enabled\n", stderr="")

        with (
            mock.patch.dict(os.environ, {"AGY_DISABLE_HANDOFF_NOTIFY": ""}),
            mock.patch.object(mod.sys, "platform", "win32"),
            mock.patch.object(mod.shutil, "which", return_value="C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"),
            mock.patch.object(mod.subprocess, "run", side_effect=fake_win_run),
        ):
            res_win = mod.send_handoff_notification("Title <A> & 'B'", 'Body "C" > D')
            self.assertTrue(res_win["sent"])
            self.assertTrue(res_win["dispatched"])
            self.assertEqual(res_win["app_id"], "electron.app.Antigravity")
            enc_idx = captured["cmd"].index("-EncodedCommand") + 1
            decoded_ps = base64.b64decode(captured["cmd"][enc_idx]).decode("utf-16le")
            self.assertIn("Title &lt;A&gt; &amp; &apos;B&apos;", decoded_ps)
            self.assertIn("Body &quot;C&quot; &gt; D", decoded_ps)

        def fake_win_disabled(cmd, **kwargs):
            return subprocess.CompletedProcess(cmd, 0, stdout="OK|electron.app.Antigravity|DisabledForUser\n", stderr="")

        with (
            mock.patch.dict(os.environ, {"AGY_DISABLE_HANDOFF_NOTIFY": ""}),
            mock.patch.object(mod.sys, "platform", "win32"),
            mock.patch.object(mod.shutil, "which", return_value="powershell.exe"),
            mock.patch.object(mod.subprocess, "run", side_effect=fake_win_disabled),
        ):
            res_dis = mod.send_handoff_notification("T", "B")
            self.assertFalse(res_dis["sent"])
            self.assertTrue(res_dis["dispatched"])
            self.assertIn("DisabledForUser", res_dis.get("warning", ""))

        # Case C: macOS osascript argv passing (no AppleScript injection)
        mac_cmd: dict[str, list[str]] = {}

        def fake_mac_run(cmd, **kwargs):
            mac_cmd["cmd"] = cmd
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        with (
            mock.patch.dict(os.environ, {"AGY_DISABLE_HANDOFF_NOTIFY": ""}),
            mock.patch.object(mod.sys, "platform", "darwin"),
            mock.patch.object(mod.shutil, "which", return_value="/usr/bin/osascript"),
            mock.patch.object(mod.subprocess, "run", side_effect=fake_mac_run),
        ):
            res_mac = mod.send_handoff_notification('T "quoted"', "B 'single'")
            self.assertTrue(res_mac["sent"])
            self.assertEqual(res_mac["platform"], "darwin")
            self.assertEqual(mac_cmd["cmd"][-3:], ["--", 'T "quoted"', "B 'single'"])

    def test_11_handoff_actionable_init_prompt_and_org_guard_pause_protection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            tp = self._make_sample_transcript(tmp)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "handoff",
                    "--transcript",
                    str(tp),
                    "--project-dir",
                    str(tmp / "proj"),
                    "--dry-run",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            prompt_text = out["create_conversation_payload"]["prompt"][0]["text"]
            self.assertIn("ユーザーが次に何をすればよいか", prompt_text)
            self.assertIn("既にすべて終了しているため", prompt_text)
            self.assertIn("「再開」とだけ返信してください", prompt_text)
            self.assertIn("### ✅ ここまで完了したこと", prompt_text)
            self.assertIn("### 📂 成果物・納品先リンク", prompt_text)
            self.assertIn("file:///", prompt_text)
            self.assertIn("### 👉 このチャットで次にすること", prompt_text)

            # Verify HANDOFF_latest.md auto-discovers 04_Delivery_Dept/outputs/<genre>/<slug> links
            deliv_dir = tmp / "04_Delivery_Dept" / "outputs" / "davinci" / "demo_cm"
            deliv_dir.mkdir(parents=True, exist_ok=True)
            (deliv_dir / "demo_master.mp4").write_bytes(b"mp4")
            (deliv_dir / "demo_storyboard.pdf").write_bytes(b"pdf")
            proj_dir = tmp / "02_Creative_Dept" / "davinci" / "drafts" / "demo_cm"
            proj_dir.mkdir(parents=True, exist_ok=True)
            proc2 = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "snapshot",
                    "--transcript",
                    str(tp),
                    "--project",
                    "demo_cm",
                    "--project-dir",
                    str(proj_dir),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc2.returncode, 0, proc2.stderr)
            out2 = json.loads(proc2.stdout)
            handoff_md = Path(out2["handoff_path"]).read_text(encoding="utf-8")
            self.assertIn("## 納品先・主要成果物リンク（クリックで開く）", handoff_md)
            self.assertIn("demo_master.mp4", handoff_md)
            self.assertIn("file:///", handoff_md)

            # Verify org_guard.js never auto-handoffs while awaiting user reply/click even with trailing footnote
            guard_js = SCRIPT.parent.parent / "plugins" / "global-master-rules" / "scripts" / "org_guard.js"
            node_bin = shutil.which("node")
            if node_bin and guard_js.is_file():
                tx_paused = tmp / "conv_paused" / ".system_generated" / "logs" / "transcript.jsonl"
                tx_paused.parent.mkdir(parents=True, exist_ok=True)
                events = [{"step_index": 0, "type": "USER_INPUT", "content": "<USER_REQUEST>動画生成して</USER_REQUEST>"}]
                for idx in range(1, 45):
                    events.append({"step_index": idx, "type": "GENERIC", "content": "ok"})
                events.append(
                    {
                        "step_index": 45,
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [],
                        "content": (
                            "権限確認待ちで一時停止しています。\n\n"
                            "### ご対応のお願い\n"
                            "1. 「OK」（または再開）とご返信ください。\n"
                            "2. 確認ダイアログが表示されたらクリックしてください。\n\n"
                            + ("※作成済みの設計図および中間ファイル一式は全カット完了後に一括コミットするため意図的に未コミットで保留しています。" * 6)
                        ),
                    }
                )
                tx_paused.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n", encoding="utf-8")
                env = os.environ.copy()
                env["ORG_GUARD_STATE_DIR"] = str(tmp / "guard_state")
                env["ORG_GUARD_DISABLE_GIT_CLEAN_GATE"] = "1"
                g_proc = subprocess.run(
                    [node_bin, str(guard_js)],
                    input=json.dumps(
                        {
                            "hookEventName": "Stop",
                            "conversationId": "conv_paused",
                            "transcriptPath": str(tx_paused),
                            "terminationReason": "NO_TOOL_CALL",
                            "fullyIdle": True,
                            "continuationActive": False,
                            "_testGitStatusLines": [],
                        }
                    ),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env=env,
                )
                self.assertEqual(g_proc.returncode, 0, g_proc.stderr)
                g_out = json.loads(g_proc.stdout.strip() or "{}")
                self.assertNotEqual(g_out.get("decision"), "continue", f"Should NOT auto-handoff on pause: {g_out}")

    def test_12_normalize_model_identifier_helium_and_latest_display_names(self) -> None:
        spec = importlib.util.spec_from_file_location("memory_ctl_mod", str(SCRIPT))
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        cases = {
            "Gemini Helium (High)": "gemini-helium-high",
            "Gemini Helium (Medium)": "gemini-helium-medium",
            "Gemini Helium (Extra)": "gemini-helium-xhigh",
            "Gemini Helium (Extra High)": "gemini-helium-xhigh",
            "Gemini 4 Helium (High)": "gemini-helium-high",
            "gemini-helium-low": "gemini-helium-low",
            "Gemini Neon (High)": "gemini-4-neon-high",
            "Gemini Neon (Extra)": "gemini-4-neon-xhigh",
            "Gemini 4 Neon (High)": "gemini-4-neon-high",
            "Gemini Carbon (Medium)": "gemini-4-carbon-medium",
            "Gemini 4 Carbon (High)": "gemini-4-carbon-high",
            "Gemini Hydrogen (Medium)": "gemini-4-hydrogen-medium",
            "Orchestrator (Carbon)": "gemini-pro-orchestrator",
            "Orchestrator (Neon)": "gemini-pro-orchestrator-neon",
            "Non-Gemini Model (High)": "",
            "non-gemini-model-high": "",
        }
        for raw, expected in cases.items():
            self.assertEqual(mod.normalize_model_identifier(raw), expected, f"raw={raw}")

    def test_13_handoff_delivery_links_budget_encoding_priority_and_relative_paths(self) -> None:
        spec = importlib.util.spec_from_file_location("memory_ctl_mod13", str(SCRIPT))
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "My Drive" / "repo"
            dav_dir = root / "04_Delivery_Dept" / "outputs" / "davinci" / "20261223_iiden_home_cm36_v2"
            ill_dir = root / "04_Delivery_Dept" / "outputs" / "illustrator" / "20261223_iiden_home_cm36_v2"
            sp_dir = root / "04_Delivery_Dept" / "outputs" / "davinci" / "demo (v2)"
            rel_dir = root / "04_Delivery_Dept" / "outputs" / "davinci" / "rel_case"
            read_dir = root / "04_Delivery_Dept" / "outputs" / "writing" / "read_only_case"
            for d in (dav_dir, ill_dir, sp_dir, rel_dir, read_dir):
                d.mkdir(parents=True, exist_ok=True)

            # 1) Extension priority over newer mtime PNG frames
            master_mp4 = dav_dir / "20261223_iiden_home_clay_3dcg_36s_v3_master.mp4"
            master_mp4.write_bytes(b"mp4")
            os.utime(master_mp4, (1700000000, 1700000000))
            for i in range(8):
                png = dav_dir / f"frame_{i:02d}.png"
                png.write_bytes(b"png")
                os.utime(png, (1700001000 + i, 1700001000 + i))
            (ill_dir / "s05_kenshinhyo_logo.svg").write_text("<svg/>", encoding="utf-8")
            (ill_dir / "s05_kenshinhyo_logo_outlined.ai").write_bytes(b"ai")
            (ill_dir / "s05_kenshinhyo_logo_preview_200.png").write_bytes(b"png")

            # 2) Spaces, parentheses, hash percent-encoding in file URI
            tricky_file = sp_dir / "final cut (1)#a.mp4"
            tricky_file.write_bytes(b"mp4")
            uri = mod._to_file_uri(tricky_file)
            self.assertTrue(uri.startswith("file:///"))
            self.assertIn("My%20Drive", uri)
            self.assertIn("demo%20%28v2%29", uri)
            self.assertIn("final%20cut%20%281%29%23a.mp4", uri)
            self.assertNotIn(" ", uri)
            self.assertNotIn("(", uri)
            self.assertNotIn(")", uri)

            # 3) Budget survival: multi-genre deliverables + 3000B cap must keep BOTH delivery links AND summary
            sessions_dir = root / "02_Creative_Dept" / "davinci" / "drafts" / "20261223_iiden_home_cm36_v2" / "sessions"
            summary = {
                "total_steps": 120,
                "latest_model": "gemini-4-neon-high",
                "latest_turn_prompt_tokens": 180000,
                "cumulative_prompt_tokens": 900000,
                "user_turns": [
                    {"step": i, "at": "2026-12-23T18:00:00", "text": f"ユーザー指示テスト {i} " + ("あ" * 40)}
                    for i in range(1, 5)
                ],
                "assistant_replies": [
                    {"step": 120, "at": "2026-12-23T18:40:00", "text": "最終納品とQA検収がすべて完了しました。"}
                ],
                "touched_files": [str(root / "02_Creative_Dept" / "davinci" / f"script_{i}.py") for i in range(8)],
                "read_files": [],
            }
            out = mod.build_external_memory_files(
                conv_id="conv-budget-test",
                project_slug="20261223_iiden_home_cm36_v2",
                sessions_dir=sessions_dir,
                summary=summary,
                note="飯田まちづくり電力 CM 紙粘土版v3納品完了",
                next_steps="このまま次の依頼を入力してください",
                max_handoff_bytes=3000,
                dry_run=False,
            )
            handoff_md = Path(out["handoff_path"]).read_text(encoding="utf-8")
            self.assertLessEqual(len(handoff_md.encode("utf-8")), 3000)
            self.assertIn("## 納品先・主要成果物リンク（クリックで開く）", handoff_md)
            self.assertIn("20261223_iiden_home_clay_3dcg_36s_v3_master.mp4", handoff_md)
            self.assertIn("s05_kenshinhyo_logo.svg", handoff_md)
            self.assertIn("## 直近の完了状態サマリー", handoff_md)
            self.assertIn("最終納品とQA検収がすべて完了しました。", handoff_md)
            # Ensure no broken/unclosed markdown link inside delivery section
            for line in handoff_md.splitlines():
                if "(file:///" in line:
                    self.assertTrue(line.rstrip().endswith(")"), f"Truncated link line: {line}")

            # 4) Relative path in touched_files and read_files discovery
            (rel_dir / "master.mp4").write_bytes(b"mp4")
            (read_dir / "report.pdf").write_bytes(b"pdf")
            found = mod.discover_delivery_artifacts(
                sessions_dir=root / "00_COO" / "task_logs" / "sessions",
                project_slug="general",
                hint_files=[
                    "04_Delivery_Dept/outputs/davinci/rel_case/master.mp4",
                    str(read_dir / "report.pdf"),
                ],
            )
            found_names = {d.name: [f.name for f in fs] for d, fs in found}
            self.assertIn("rel_case", found_names)
            self.assertIn("master.mp4", found_names["rel_case"])
            self.assertIn("read_only_case", found_names)
            self.assertIn("report.pdf", found_names["read_only_case"])


if __name__ == "__main__":
    unittest.main()
