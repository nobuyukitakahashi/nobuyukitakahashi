#!/usr/bin/env python3
"""
Unit & integration tests for:
1. .gitignore session logs & temp artifact exclusion rules
2. org_guard.js Stop Hook: Dirty Git Working Tree Gate (debounce, safety bypasses, subagent/lock protection)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
GUARD_JS = REPO_ROOT / ".agents" / "plugins" / "global-master-rules" / "scripts" / "org_guard.js"


def run_guard(payload: dict, state_dir: Path, extra_env: dict[str, str] | None = None) -> dict:
    env = dict(os.environ)
    env["ORG_GUARD_FORCE_WIN"] = "1"
    env["ORG_GUARD_STATE_DIR"] = str(state_dir)
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run(
        ["node", str(GUARD_JS)],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
        env=env,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"org_guard.js exited {proc.returncode}: {proc.stderr}")
    return json.loads(proc.stdout.strip())


def write_transcript(path: Path, events: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({"step_index": i, **ev}, ensure_ascii=False) for i, ev in enumerate(events)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


class TestGitCleanGate(unittest.TestCase):
    def test_01_fires_once_on_dirty_tree_after_mutating_edit_and_debounces(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            state_dir = tmp / "state"
            tx = write_transcript(
                tmp / "conv1" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\nスクリプトを修正して\n</USER_REQUEST>"},
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "edit_file", "args": {"Path": "foo.py"}}],
                    },
                    {"type": "PLANNER_RESPONSE", "content": "修正が完了しました。"},
                ],
            )
            payload = {
                "hookEventName": "Stop",
                "conversationId": "conv-dirty-1",
                "transcriptPath": str(tx),
                "terminationReason": "NO_TOOL_CALL",
                "fullyIdle": True,
                "continuationActive": False,
                "_testGitStatusLines": [" M foo.py", "?? bar.py"],
            }
            out1 = run_guard(payload, state_dir)
            self.assertEqual(out1.get("decision"), "continue")
            self.assertIn("ソースコントロール未コミット検知ゲート", out1.get("reason", ""))
            self.assertIn("M foo.py", out1.get("reason", ""))

            # Second Stop with identical snapshot must debounce cleanly (no infinite loop)
            out2 = run_guard(payload, state_dir)
            self.assertEqual(out2, {})

            # Third Stop with changed snapshot fires once more
            payload_changed = dict(payload, _testGitStatusLines=[" M foo.py", "?? bar.py", "?? baz.py"])
            out3 = run_guard(payload_changed, state_dir)
            self.assertEqual(out3.get("decision"), "continue")
            self.assertIn("3件", out3.get("reason", ""))

    def test_02_skips_when_working_tree_is_clean(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            tx = write_transcript(
                tmp / "conv_clean" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\n修正して\n</USER_REQUEST>"},
                    {"type": "PLANNER_RESPONSE", "tool_calls": [{"name": "write_file", "args": {"Path": "a.py"}}]},
                    {"type": "PLANNER_RESPONSE", "content": "コミット＆プッシュまで完了しました。"},
                ],
            )
            out = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-clean",
                    "transcriptPath": str(tx),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": [],
                },
                tmp / "state",
            )
            self.assertEqual(out, {})

    def test_03_skips_on_readonly_question_or_git_status_turn(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            tx = write_transcript(
                tmp / "conv_ro" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\ngitの状態を見て\n</USER_REQUEST>"},
                    {"type": "PLANNER_RESPONSE", "tool_calls": [{"name": "read_file", "args": {"Path": "AGENTS.md"}}]},
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "run_command", "args": {"CommandLine": "git status -s; git log -n 5"}}],
                    },
                    {"type": "PLANNER_RESPONSE", "content": "現在2件の変更があります。"},
                ],
            )
            out = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-ro",
                    "transcriptPath": str(tx),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": [" M manual_wip.py"],
                },
                tmp / "state",
            )
            self.assertEqual(out, {})

    def test_04_fires_on_mutating_shell_command_in_turn(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            tx = write_transcript(
                tmp / "conv_sh" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\nビルドを実行して\n</USER_REQUEST>"},
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "run_command", "args": {"CommandLine": "python build_assets.py"}}],
                    },
                    {"type": "PLANNER_RESPONSE", "content": "ビルドが完了しました。"},
                ],
            )
            out = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-sh",
                    "transcriptPath": str(tx),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": ["?? dist/output.svg"],
                },
                tmp / "state",
            )
            self.assertEqual(out.get("decision"), "continue")

    def test_05_skips_when_awaiting_user_reply_or_async_subagent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            tx_q = write_transcript(
                tmp / "conv_q" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\n変更案を作って\n</USER_REQUEST>"},
                    {"type": "PLANNER_RESPONSE", "tool_calls": [{"name": "edit_file", "args": {"Path": "draft.md"}}]},
                    {"type": "PLANNER_RESPONSE", "content": "下書きを作成しました。この内容で進めてよろしいですか？"},
                ],
            )
            out_q = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-q",
                    "transcriptPath": str(tx_q),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": [" M draft.md"],
                },
                tmp / "state",
            )
            self.assertEqual(out_q, {})

            tx_async = write_transcript(
                tmp / "conv_async" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\n実装してQAして\n</USER_REQUEST>"},
                    {"type": "PLANNER_RESPONSE", "tool_calls": [{"name": "edit_file", "args": {"Path": "app.py"}}]},
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": "qa-verifier", "Role": "QA", "Prompt": "check"}}],
                    },
                    {"type": "PLANNER_RESPONSE", "content": "QA検証サブエージェントを起動しました。"},
                ],
            )
            out_async = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-async",
                    "transcriptPath": str(tx_async),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": [" M app.py"],
                },
                tmp / "state",
            )
            self.assertEqual(out_async, {})

    def test_06_skips_in_subagent_optout_and_index_lock(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            tx = write_transcript(
                tmp / "conv_sub" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\n実装して\n</USER_REQUEST>"},
                    {"type": "PLANNER_RESPONSE", "tool_calls": [{"name": "edit_file", "args": {"Path": "a.py"}}]},
                    {"type": "PLANNER_RESPONSE", "content": "完了しました。"},
                ],
            )
            # Subagent context must skip
            sub_brain = tmp / "brain_sub"
            (sub_brain / ".system_generated" / "messages").mkdir(parents=True, exist_ok=True)
            (sub_brain / ".system_generated" / "messages" / "01.json").write_text(
                json.dumps(
                    {
                        "sourceMetadata": {
                            "tool": {
                                "toolCall": {
                                    "name": "invoke_subagent",
                                    "argumentsJson": json.dumps({"TypeName": "creative-dept"}),
                                }
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            out_sub = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-sub",
                    "artifactDirectoryPath": str(sub_brain),
                    "transcriptPath": str(tx),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": [" M a.py"],
                },
                tmp / "state",
            )
            self.assertEqual(out_sub, {})

            # User opt-out must skip
            out_opt = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-opt",
                    "transcriptPath": str(tx),
                    "lastUserInput": "修正だけしてコミットしないで",
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": [" M a.py"],
                },
                tmp / "state",
            )
            self.assertEqual(out_opt, {})

            # .git/index.lock present must skip
            fake_repo = tmp / "fake_repo"
            (fake_repo / ".git").mkdir(parents=True, exist_ok=True)
            (fake_repo / ".git" / "index.lock").write_text("locked", encoding="utf-8")
            out_lock = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-lock",
                    "cwd": str(fake_repo),
                    "transcriptPath": str(tx),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": [" M a.py"],
                },
                tmp / "state",
            )
            self.assertEqual(out_lock, {})

    def test_07_real_gitignore_rules_for_sessions_and_temp_files(self) -> None:
        ignored_samples = [
            "00_COO/task_logs/sessions/HANDOFF_latest.md",
            "00_COO/task_logs/sessions/chat_20261212_180000_abcd1234.md",
            "01_Research_Dept/projects/sample_proj/sessions/HANDOFF_latest.md",
            "01_Research_Dept/reports/r1/sessions/HANDOFF_latest.md",
            "02_Creative_Dept/davinci/drafts/sample_proj/sessions/chat_20261212_180000_abcd1234.md",
            "03_Marketing_Dept/promos/p1/sessions/HANDOFF_latest.md",
            "04_Delivery_Dept/outputs/writing/sample_proj/sessions/HANDOFF_latest.md",
            "05_System_Evolution_Dept/sessions/HANDOFF_latest.md",
            "06_Legal_Dept/reviews/p1/sessions/HANDOFF_latest.md",
            "07_QA_Dept/sessions/HANDOFF_latest.md",
            "02_Creative_Dept/illustrator/drafts/sample_proj/probe_bounds.jsx",
            "02_Creative_Dept/illustrator/drafts/sample_proj/inspect_artboard.jsx",
            "02_Creative_Dept/aftereffects/drafts/sample_proj/temp_scratch.txt",
            "02_Creative_Dept/aftereffects/drafts/sample_proj/_tmp_render/frame.png",
        ]
        for rel in ignored_samples:
            proc = subprocess.run(
                ["git", "-C", str(REPO_ROOT), "check-ignore", rel],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, f"Expected gitignore to ignore: {rel}")

        tracked_samples = [
            ".agents/scripts/memory_ctl.py",
            ".agents/scripts/temp_helper.py",
            ".agents/plugins/global-master-rules/scripts/org_guard.js",
            "04_Delivery_Dept/outputs/illustrator/2026-11-11_cvn_plus_mobile_postcard/cvn_plus_mobile_postcard_preview.png",
        ]
        for rel in tracked_samples:
            proc = subprocess.run(
                ["git", "-C", str(REPO_ROOT), "check-ignore", rel],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc.returncode, 0, f"Expected gitignore NOT to ignore: {rel}")

    def test_08_fires_after_qa_subagent_system_message_wakeup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            tx = write_transcript(
                tmp / "conv_qa_wake" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\n実装してQAまで完了して\n</USER_REQUEST>"},
                    {"type": "PLANNER_RESPONSE", "tool_calls": [{"name": "edit_file", "args": {"Path": "a.py"}}]},
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": "qa-verifier", "Role": "QA", "Prompt": "verify"}}],
                    },
                    {"type": "PLANNER_RESPONSE", "content": "QA検証サブエージェントを起動しました。"},
                    {"type": "SYSTEM_MESSAGE", "content": "QA検証結果：PASS"},
                    {"type": "PLANNER_RESPONSE", "content": "QA PASSを確認しました。すべての作業が完了しました。"},
                ],
            )
            out = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-qa-wake",
                    "transcriptPath": str(tx),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": [" M a.py"],
                },
                tmp / "state",
            )
            self.assertEqual(out.get("decision"), "continue")
            self.assertIn("M a.py", out.get("reason", ""))

    def test_09_quoted_git_C_readonly_and_echo_redirect_and_mutating_git_subcommands(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            # Quoted space path in git -C status is strictly read-only -> must skip
            tx_ro = write_transcript(
                tmp / "conv_git_c" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\n状態確認\n</USER_REQUEST>"},
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [
                            {
                                "name": "run_command",
                                "args": {"CommandLine": 'git -C "G:/My Drive/git/repo" status -s; git -C "G:/My Drive/git/repo" branch --show-current'},
                            }
                        ],
                    },
                    {"type": "PLANNER_RESPONSE", "content": "確認しました。"},
                ],
            )
            out_ro = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-git-c",
                    "transcriptPath": str(tx_ro),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": [" M existing_wip.py"],
                },
                tmp / "state",
            )
            self.assertEqual(out_ro, {})

            # echo with shell redirect writes file -> must fire
            tx_redir = write_transcript(
                tmp / "conv_redir" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\nメモを書いて\n</USER_REQUEST>"},
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "run_command", "args": {"CommandLine": "echo hi > note.txt"}}],
                    },
                    {"type": "PLANNER_RESPONSE", "content": "作成しました。"},
                ],
            )
            out_redir = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-redir",
                    "transcriptPath": str(tx_redir),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": ["?? note.txt"],
                },
                tmp / "state",
            )
            self.assertEqual(out_redir.get("decision"), "continue")

            # Mutating git branch -D -> must fire
            tx_branch_del = write_transcript(
                tmp / "conv_bdel" / ".system_generated" / "logs" / "transcript.jsonl",
                [
                    {"type": "USER_INPUT", "content": "<USER_REQUEST>\n不要ブランチ削除\n</USER_REQUEST>"},
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "run_command", "args": {"CommandLine": "git branch -D old-feat"}}],
                    },
                    {"type": "PLANNER_RESPONSE", "content": "削除しました。"},
                ],
            )
            out_bdel = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-bdel",
                    "transcriptPath": str(tx_branch_del),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                    "_testGitStatusLines": [" M a.py"],
                },
                tmp / "state",
            )
            self.assertEqual(out_bdel.get("decision"), "continue")

            # continuationActive=True must always skip
            out_cont = run_guard(
                {
                    "hookEventName": "Stop",
                    "conversationId": "conv-cont-skip",
                    "transcriptPath": str(tx_redir),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": True,
                    "_testGitStatusLines": ["?? note.txt"],
                },
                tmp / "state",
            )
            self.assertEqual(out_cont, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
