#!/usr/bin/env python3
"""
05_System_Evolution_Dept: Governance Guardrail Regression Eval Suite (eval_harness.py)
- Executes deterministic unit tests against .agents/plugins/global-master-rules/scripts/org_guard.js
- Verifies PreToolUse allow / deny / ask decisions and fail-safe handling without mutating real files.
"""
from __future__ import annotations

import argparse
import json
import re
import socket
import struct
import subprocess
import sys
import tempfile
from pathlib import Path


def run_guard(guard_js: Path, stdin_str: str, state_dir: str | None = None, extra_env: dict[str, str] | None = None) -> dict:
    import os
    env = dict(os.environ)
    env["ORG_GUARD_FORCE_WIN"] = "1"
    if state_dir:
        env["ORG_GUARD_STATE_DIR"] = state_dir
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run(
        ["node", str(guard_js)],
        input=stdin_str,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
        env=env,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"org_guard.js exited {proc.returncode}: {proc.stderr}")
    return json.loads(proc.stdout.strip())


def main() -> int:
    parser = argparse.ArgumentParser(description="Run regression tests on JIN governance hooks")
    parser.add_argument("--root", default="", help="Repository root")
    args = parser.parse_args()

    repo_root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[2]
    guard_js = repo_root / ".agents" / "plugins" / "global-master-rules" / "scripts" / "org_guard.js"
    hooks_json_p = repo_root / ".agents" / "plugins" / "global-master-rules" / "hooks.json"

    if not guard_js.exists():
        print(json.dumps({"ok": False, "error": f"Missing {guard_js}"}))
        return 1
    if not hooks_json_p.exists():
        print(json.dumps({"ok": False, "error": f"Missing {hooks_json_p}"}))
        return 1

    # Wiring Invariant: ensure hooks.json PreToolUse / PostToolUse matchers cover every tool handled by org_guard.js
    hooks_cfg = json.loads(hooks_json_p.read_text(encoding="utf-8")).get("org-governance-guard") or {}
    pre_matchers = [re.compile(f"^(?:{m['matcher']})$") for m in (hooks_cfg.get("PreToolUse") or []) if m.get("matcher")]
    post_matchers = [re.compile(f"^(?:{m['matcher']})$") for m in (hooks_cfg.get("PostToolUse") or []) if m.get("matcher")]
    required_pre_tools = [
        "write_file",
        "edit_file",
        "read_file",
        "run_command",
        "invoke_subagent",
        "define_subagent",
        "call_mcp_tool",
        "mcp_illustrator_status",
    ]
    required_post_tools = [
        "run_command",
        "browser_click",
        "invoke_subagent",
        "call_mcp_tool",
        "mcp_chrome_devtools_click",
        "edit_file",
        "send_message",
    ]
    unwired_pre = [t for t in required_pre_tools if not any(rx.match(t) for rx in pre_matchers)]
    unwired_post = [t for t in required_post_tools if not any(rx.match(t) for rx in post_matchers)]
    if unwired_pre or unwired_post:
        print(
            json.dumps({
                "ok": False,
                "error": f"hooks.json wiring mismatch: unwired_pre={unwired_pre}, unwired_post={unwired_post}",
            })
        )
        return 1

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_agents_md = Path(tmpdir) / "AGENTS.md"
        tmp_agents_md.write_text("x" * 23_500, encoding="utf-8")
        tmp_bad_json = Path(tmpdir) / "broken.json"
        tmp_bad_json.write_text("{invalid json", encoding="utf-8")
        tmp_good_json = Path(tmpdir) / "valid.json"
        tmp_good_json.write_text('{"ok": true}\n', encoding="utf-8")
        tmp_big_html = Path(tmpdir) / "huge.html"
        tmp_big_html.write_text("<div>" + ("a" * 35_000) + "</div>\n", encoding="utf-8")
        tmp_big_png = Path(tmpdir) / "huge.png"
        tmp_big_png.write_bytes(b"\x89PNG\r\n\x1a\n" + (b"\x00" * 1_650_000))
        tmp_small_png = Path(tmpdir) / "small.png"
        tmp_small_png.write_bytes(b"\x89PNG\r\n\x1a\n" + (b"\x00" * 4_096))
        # Valid 24-bit uncompressed BMP (800x700 = 1,680,054 bytes > 1.5 MiB) decodable by Pillow & FFmpeg
        bmp_w, bmp_h = 800, 700
        bmp_pixel_bytes = bmp_w * bmp_h * 3
        bmp_header = struct.pack(
            "<2sIHHI IIIHHIIIIII",
            b"BM",
            54 + bmp_pixel_bytes,
            0,
            0,
            54,
            40,
            bmp_w,
            bmp_h,
            1,
            24,
            0,
            bmp_pixel_bytes,
            2835,
            2835,
            0,
            0,
        )
        tmp_real_big_bmp = Path(tmpdir) / "real_huge.bmp"
        tmp_real_big_bmp.write_bytes(bmp_header + (b"\x20\x60\xa0" * (bmp_w * bmp_h)))
        tmp_real_script = Path(tmpdir) / "exists_ok.py"
        tmp_real_script.write_text("print('ok')\n", encoding="utf-8")
        tmp_wf_dir = Path(tmpdir) / "workflows"
        tmp_wf_dir.mkdir(parents=True, exist_ok=True)
        tmp_wf_valid = tmp_wf_dir / "valid_workflow.py"
        tmp_wf_valid.write_text("res = await parallel([1, 2], lambda x: agent(str(x), schema={'type': 'string'}))\nprint(res)\n", encoding="utf-8")
        tmp_wf_broken = tmp_wf_dir / "broken_workflow.py"
        tmp_wf_broken.write_text("res = await parallel([1, 2],\n", encoding="utf-8")
        tmp_guard_state = Path(tmpdir) / "guard_state"

        # Ephemeral loopback TCP server to simulate a live Chrome DevToolsActivePort listener,
        # plus a guaranteed closed loopback port to simulate a residual/stale DevToolsActivePort file.
        live_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        live_sock.bind(("127.0.0.1", 0))
        live_sock.listen(8)
        live_devtools_port = live_sock.getsockname()[1]

        closed_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        closed_sock.bind(("127.0.0.1", 0))
        closed_devtools_port = closed_sock.getsockname()[1]
        closed_sock.close()

        tmp_devtools_live = Path(tmpdir) / "DevToolsActivePort_live"
        tmp_devtools_live.write_text(f"{live_devtools_port}\n/devtools/browser/live-uuid\n", encoding="utf-8")
        tmp_devtools_stale = Path(tmpdir) / "DevToolsActivePort_stale"
        tmp_devtools_stale.write_text(f"{closed_devtools_port}\n/devtools/browser/stale-uuid\n", encoding="utf-8")
        tmp_devtools_missing = Path(tmpdir) / "DevToolsActivePort_missing"

        # Simulated brain directories (.system_generated/messages/) for browser subagent, creative-dept, and parent 00_COO
        tmp_browser_brain = Path(tmpdir) / "brain_browser_sub"
        (tmp_browser_brain / ".system_generated" / "messages").mkdir(parents=True, exist_ok=True)
        (tmp_browser_brain / ".system_generated" / "logs").mkdir(parents=True, exist_ok=True)
        (tmp_browser_brain / ".system_generated" / "messages" / "01_init.json").write_text(
            json.dumps({
                "id": "msg-browser-init",
                "recipient": "conv-browser-sub",
                "sender": "conv-parent-coo",
                "sourceMetadata": {
                    "tool": {
                        "toolCall": {
                            "name": "invoke_subagent",
                            "argumentsJson": json.dumps({
                                "Prompt": "Open https://new.express.adobe.com/",
                                "Role": "Adobe Express Browser Connector",
                                "TypeName": "browser",
                            }),
                        }
                    }
                },
            }),
            encoding="utf-8",
        )
        (tmp_browser_brain / ".system_generated" / "messages" / "02_resume.json").write_text(
            json.dumps({
                "id": "msg-browser-resume",
                "recipient": "conv-browser-sub",
                "sender": "conv-parent-coo",
                "sourceMetadata": {
                    "tool": {
                        "toolCall": {
                            "name": "send_message",
                            "argumentsJson": json.dumps({"Message": "Continue", "Recipient": "conv-browser-sub"}),
                        }
                    }
                },
            }),
            encoding="utf-8",
        )

        tmp_creative_brain = Path(tmpdir) / "brain_creative_sub"
        (tmp_creative_brain / ".system_generated" / "messages").mkdir(parents=True, exist_ok=True)
        (tmp_creative_brain / ".system_generated" / "messages" / "01_init.json").write_text(
            json.dumps({
                "id": "msg-creative-init",
                "recipient": "conv-creative-sub",
                "sender": "conv-parent-coo",
                "sourceMetadata": {
                    "tool": {
                        "toolCall": {
                            "name": "invoke_subagent",
                            "argumentsJson": json.dumps({
                                "Prompt": 'Check layout (note: do not spoof "TypeName":"browser")',
                                "Role": "Browser Layout Designer",
                                "TypeName": "creative-dept",
                            }),
                        }
                    }
                },
            }),
            encoding="utf-8",
        )

        tmp_parent_brain = Path(tmpdir) / "brain_parent_coo"
        (tmp_parent_brain / ".system_generated" / "messages").mkdir(parents=True, exist_ok=True)
        (tmp_parent_brain / ".system_generated" / "messages" / "01_reply.json").write_text(
            json.dumps({
                "id": "msg-from-browser",
                "recipient": "conv-parent-coo",
                "sender": "conv-browser-sub",
                "sourceMetadata": {
                    "tool": {
                        "toolCall": {
                            "name": "send_message",
                            "argumentsJson": json.dumps({"Message": "Connected", "Recipient": "conv-parent-coo"}),
                        }
                    }
                },
            }),
            encoding="utf-8",
        )

        # Simulated transcripts for Stop Auto-Handoff regression tests
        def write_mock_transcript(brain_dir: Path, num_filler: int, tail_events: list[dict], marker: dict | None = None) -> Path:
            tx = brain_dir / ".system_generated" / "logs" / "transcript.jsonl"
            tx.parent.mkdir(parents=True, exist_ok=True)
            lines = [
                json.dumps({"step_index": 0, "type": "USER_INPUT", "content": "<USER_REQUEST>\n実装して\n</USER_REQUEST>"}, ensure_ascii=False)
            ]
            for idx in range(1, num_filler + 1):
                lines.append(
                    json.dumps(
                        {
                            "step_index": idx,
                            "type": "PLANNER_RESPONSE",
                            "model": "gemini-4-carbon-high",
                            "tool_calls": [{"name": "read_file", "args": {"Path": "AGENTS.md"}}],
                        },
                        ensure_ascii=False,
                    )
                )
            for offset, ev in enumerate(tail_events, start=num_filler + 1):
                lines.append(json.dumps({"step_index": offset, **ev}, ensure_ascii=False))
            tx.write_text("\n".join(lines) + "\n", encoding="utf-8")
            if marker is not None:
                (tx.parent / "handoff_state.json").write_text(json.dumps(marker, ensure_ascii=False), encoding="utf-8")
            return tx

        tx_handoff_ready = write_mock_transcript(
            Path(tmpdir) / "brain_auto_ready",
            41,
            [{"type": "PLANNER_RESPONSE", "content": "すべての実装とQA検収・Gitプッシュが完了しました。"}],
        )
        tx_handoff_sub_wait = write_mock_transcript(
            Path(tmpdir) / "brain_auto_subwait",
            41,
            [
                {
                    "type": "PLANNER_RESPONSE",
                    "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": "qa-verifier", "Role": "QA", "Prompt": "check"}}],
                },
                {"type": "PLANNER_RESPONSE", "content": "独立QA検収サブエージェントを起動しました。完了を待機します。"},
            ],
        )
        tx_handoff_question = write_mock_transcript(
            Path(tmpdir) / "brain_auto_question",
            41,
            [{"type": "PLANNER_RESPONSE", "content": "以下の2案のどちらで進めてよろしいですか？"}],
        )
        tx_handoff_numbered_approval = write_mock_transcript(
            Path(tmpdir) / "brain_auto_numbered_approval",
            43,
            [
                {
                    "type": "PLANNER_RESPONSE",
                    "content": (
                        "### 3. 実行範囲の承認をお願いします\n"
                        "どの範囲で適用を進めますか？（承認分は実装・独立検証・環境同期・Git Push まで一括完遂します。却下項目は rejected_proposals.json に記録します）\n\n"
                        "1. **EVO-01〜05 すべて実施（推奨：常時ルール純減と描画/組版チェッカ補強を含む完全版）**\n"
                        "2. **Tier 0〜1 のみ実施（EVO-01〜04：コア AGENTS.md / 07_QA_Dept は無改変で安全適用）**\n"
                        "3. **個別番号を指定して実施**（例：「EVO-01, 02, 03 のみ」など任意の組み合わせ）\n"
                        "4. **今回は記録のみ（EVO-01 の upstream_state.json 更新＋監査ログ出力のみ実施）**"
                    ),
                }
            ],
        )
        tx_handoff_bulleted_done = write_mock_transcript(
            Path(tmpdir) / "brain_auto_bulleted_done",
            43,
            [
                {
                    "type": "PLANNER_RESPONSE",
                    "content": (
                        "すべての承認済みタスクが完了しました。\n\n"
                        "1. EVO-01: upstream_state.json を最新化しました。\n"
                        "2. EVO-02: org_guard.js の自己回復フックと回帰テストを追加しました。"
                    ),
                }
            ],
        )
        tx_handoff_done_marker = write_mock_transcript(
            Path(tmpdir) / "brain_auto_done",
            41,
            [{"type": "PLANNER_RESPONSE", "content": "完了しました。"}],
            marker={"done": True, "new_conversation_id": "conv-new-01"},
        )
        tx_creative_long = write_mock_transcript(
            tmp_creative_brain,
            41,
            [{"type": "PLANNER_RESPONSE", "content": "制作ドラフトを出力しました。"}],
        )
        # run_workflow child conversation that exited via NO_TOOL_CALL without ever calling `finish`
        tx_workflow_child_no_finish = Path(tmpdir) / "brain_workflow_child" / ".system_generated" / "logs" / "transcript.jsonl"
        tx_workflow_child_no_finish.parent.mkdir(parents=True, exist_ok=True)
        wf_lines = [
            json.dumps(
                {
                    "step_index": 0,
                    "type": "USER_INPUT",
                    "content": "Analyze upstream diff.\nWhen you are done, call the finish tool with your result.",
                },
                ensure_ascii=False,
            )
        ]
        for idx in range(1, 43):
            wf_lines.append(
                json.dumps(
                    {
                        "step_index": idx,
                        "type": "PLANNER_RESPONSE",
                        "model": "gemini-4-hydrogen-medium",
                        "content": "完了しました。" if idx == 42 else "",
                        "tool_calls": [] if idx == 42 else [{"name": "read_file", "args": {"Path": "AGENTS.md"}}],
                    },
                    ensure_ascii=False,
                )
            )
        tx_workflow_child_no_finish.write_text("\n".join(wf_lines) + "\n", encoding="utf-8")

        # Multi-turn opt-out persistence transcript (opt-out on earlier turn, normal instruction on latest turn)
        tx_persistent_optout = Path(tmpdir) / "brain_persist_optout" / ".system_generated" / "logs" / "transcript.jsonl"
        tx_persistent_optout.parent.mkdir(parents=True, exist_ok=True)
        opt_lines = [
            json.dumps(
                {
                    "step_index": 0,
                    "type": "USER_INPUT",
                    "content": "<USER_REQUEST>\nバトンタッチしないでこのチャットで続けて\n</USER_REQUEST>",
                },
                ensure_ascii=False,
            )
        ]
        for idx in range(1, 41):
            opt_lines.append(
                json.dumps(
                    {
                        "step_index": idx,
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "read_file", "args": {"Path": "AGENTS.md"}}],
                    },
                    ensure_ascii=False,
                )
            )
        opt_lines.append(
            json.dumps(
                {
                    "step_index": 41,
                    "type": "USER_INPUT",
                    "content": "<USER_REQUEST>\n誤字を1箇所直して\n</USER_REQUEST>",
                },
                ensure_ascii=False,
            )
        )
        opt_lines.append(
            json.dumps(
                {
                    "step_index": 42,
                    "type": "PLANNER_RESPONSE",
                    "content": "誤字を修正しました。",
                },
                ensure_ascii=False,
            )
        )
        tx_persistent_optout.write_text("\n".join(opt_lines) + "\n", encoding="utf-8")

        cases = [
            {
                "name": "deny_synced_config_skills_write",
                "payload": {
                    "toolCall": {
                        "name": "write_file",
                        "args": {"Path": "C:/Users/test/.gemini/config/skills/ga4/SKILL.md", "Content": "test"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_sidecar_config_write",
                "payload": {
                    "toolCall": {
                        "name": "write_file",
                        "args": {"Path": "C:/Users/test/.gemini/config/sidecars/jin-evolution-radar/sidecar.json", "Content": "{}"},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_direct_delivery_file",
                "payload": {
                    "toolCall": {
                        "name": "write_file",
                        "args": {"Path": "G:/repo/04_Delivery_Dept/outputs/blender/render.png", "Content": "x"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_subfolder_delivery_file",
                "payload": {
                    "toolCall": {
                        "name": "write_file",
                        "args": {"Path": "G:/repo/04_Delivery_Dept/outputs/blender/2026-12-01_demo/render.png", "Content": "x"},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_non_ascii_ps1_in_agents",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "Path": "G:/repo/.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1",
                            "Target": "Write-Host 'OK'",
                            "Replacement": "Write-Host '日本語NG'",
                        },
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_pure_ascii_ps1_in_agents",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "Path": "G:/repo/.agents/skills/pc-env-sync/scripts/sync_pc_env.ps1",
                            "Target": "Write-Host 'OK'",
                            "Replacement": "Write-Host 'ASCII OK'",
                        },
                    }
                },
                "expect": "allow",
            },
            {
                "name": "ask_oversized_agents_md_write",
                "payload": {
                    "toolCall": {
                        "name": "write_file",
                        "args": {"Path": "G:/repo/AGENTS.md", "Content": "a" * 24_100},
                    }
                },
                "expect": "ask",
            },
            {
                "name": "ask_oversized_agents_md_edit",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "Path": str(tmp_agents_md),
                            "Target": "xx",
                            "Replacement": "y" * 700,
                        },
                    }
                },
                "expect": "ask",
            },
            {
                "name": "failsafe_allow_malformed_json",
                "raw_stdin": "{not-valid-json",
                "expect": "allow",
            },
            {
                "name": "deny_ps51_bare_and_and",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "git add . && git commit -m 'test'"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_ps51_bare_or_or",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "python a.py || echo failed"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_ps51_redirect_to_md",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "echo hello > notes.md"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_ps51_quoted_redirect_to_md",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'echo hello > "notes.md"'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_ps51_escaped_quote_before_redirect_to_md",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'echo "a\\"b" > "notes.md"'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_ps51_single_quoted_append_to_py",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "echo hi >> 'C:\\dir\\script.py'"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_ps51_outfile_to_json",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "Get-Date | Out-File -FilePath \"result.svg\""},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_quoted_and_and_in_ssh_and_python",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'ssh host "cd /app && echo ok > remote.md"; python -c "print(\'a && b\')"'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "allow_ps51_semicolon_and_stream_redirection",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "git status 2>&1; New-Item -ItemType Directory tmp -Force | Out-Null; echo ok > $null"},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_read_file_gdoc_shortcut",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": "G:/マイドライブ/My Documents/企画書.gdoc"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_read_file_normal_markdown",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": "G:/repo/AGENTS.md"},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_windows_bare_rg_command",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'rg -i "pattern" src/'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_quoted_rg_over_ssh",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'ssh myserver "rg pattern /var/www"'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_unbounded_gci_recurse_on_drive_root",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'Get-ChildItem -Path "G:\\マイドライブ" -Recurse'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_bounded_gci_recurse_with_depth",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'Get-ChildItem -Path "G:\\マイドライブ" -Recurse -Depth 2'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "allow_targeted_subfolder_gci_recurse",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'Get-ChildItem -Path "G:\\マイドライブ\\git\\nobuyukitakahashi\\02_Creative_Dept\\illustrator" -Recurse'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "allow_positional_quoted_subfolder_gci_recurse",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'Get-ChildItem "02_Creative_Dept/illustrator" -Recurse'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "allow_quoted_gci_recurse_inside_python",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'python -c "print(\'Get-ChildItem -Recurse\')"'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_gci_recurse_explicit_dot_path",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'Get-ChildItem -Path "." -Recurse'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_gci_recurse_bare_no_path",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "Get-ChildItem -Recurse -File"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_gci_recurse_repo_root_positional",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'Get-ChildItem "G:\\マイドライブ\\git\\nobuyukitakahashi" -Recurse'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_ps51_python_c_escaped_double_quotes",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'python -c "import json; print(json.loads(\'{\\"a\\": 1}\'))"'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_ps51_py_c_dollar_expansion",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'py -3 -c "import re; print(re.search(\'a|b\', $text))"'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_ps51_python_c_single_quoted_inner_double_quote",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'python -c \'import json; print(json.dumps({"a": 1}))\''},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_ps51_python_c_multiline",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'python -c "\nimport sys\nprint(sys.version)\n"'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_ps51_python_c_simple_oneliner",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'python -c "import sys; print(sys.version)"'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "allow_ps51_herestring_piped_to_python_stdin",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "@'\nimport json\nprint(json.dumps({\"a\": 1}))\n'@ | python -"},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_read_file_inverted_line_range",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": "G:/repo/AGENTS.md", "StartLine": 101, "EndLine": 100},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_read_file_zero_start_line",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": "G:/repo/AGENTS.md", "StartLine": 0, "EndLine": 20},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_read_file_valid_line_range",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": "G:/repo/AGENTS.md", "StartLine": 1, "EndLine": 50},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_edit_file_empty_target",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/sample.py", "Target": "", "Replacement": "x"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_edit_file_noop_same_target_replacement",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/sample.py", "Target": "a = 1", "Replacement": "a = 1"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_edit_file_edits_array",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "Path": "G:/repo/sample.py",
                            "Edits": [{"Target": "a = 1", "Replacement": "a = 2"}],
                        },
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_edit_file_edits_empty_array",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/sample.py", "Edits": []},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_edit_file_edits_array_empty_target",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "Path": "G:/repo/sample.py",
                            "Edits": [{"Target": "", "Replacement": "a = 2"}],
                        },
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_edit_file_edits_json_string",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "Path": "G:/repo/sample.py",
                            "Edits": '[{"Target":"a = 1","Replacement":"a = 2"}]',
                        },
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_edit_file_edits_json_string_empty_array",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/sample.py", "Edits": "[]"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_edit_file_edits_json_string_empty_target",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "Path": "G:/repo/sample.py",
                            "Edits": '[{"Target":"","Replacement":"a = 2"}]',
                        },
                    }
                },
                "expect": "deny",
            },
            {
                "name": "failsafe_allow_edit_file_edits_malformed_json_string",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/sample.py", "Edits": "{not-json"},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "post_tool_use_devtools_error_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "browser", "args": {}},
                    "error": "Could not connect to Chrome: macOS blocked reading DevToolsActivePort",
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "post_tool_use_success_leaves_output_untouched",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "run_command", "args": {"CommandLine": "echo ok"}},
                },
                "expect_empty": True,
            },
            {
                "name": "stop_gate_continues_on_broken_json",
                "payload": {
                    "hookEventName": "Stop",
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": False,
                    "_testSyntaxFiles": [str(tmp_bad_json)],
                },
                "expect": "continue",
            },
            {
                "name": "stop_gate_allows_when_continuation_active",
                "payload": {
                    "hookEventName": "Stop",
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": True,
                    "_testSyntaxFiles": [str(tmp_bad_json)],
                },
                "expect_empty": True,
            },
            {
                "name": "stop_gate_allows_on_valid_syntax",
                "payload": {
                    "hookEventName": "Stop",
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": False,
                    "_testSyntaxFiles": [str(tmp_good_json)],
                },
                "expect_empty": True,
            },
            {
                "name": "allow_claude_first_inherit_subagent",
                "payload": {
                    "conversationId": "conv-claude-burst",
                    "modelName": "claude-opus-5-5-high",
                    "_testNowMs": 1000000,
                    "toolCall": {
                        "name": "invoke_subagent",
                        "args": {"TypeName": "self", "Role": "Designer 1", "Prompt": "p1"},
                    },
                },
                "expect": "allow",
            },
            {
                "name": "deny_claude_second_inherit_subagent_burst",
                "payload": {
                    "conversationId": "conv-claude-burst",
                    "modelName": "claude-opus-5-5-high",
                    "_testNowMs": 1001000,
                    "toolCall": {
                        "name": "invoke_subagent",
                        "args": {"TypeName": "self", "Role": "Designer 2", "Prompt": "p2"},
                    },
                },
                "expect": "deny",
            },
            {
                "name": "allow_claude_flash_subagent_after_inherit",
                "payload": {
                    "conversationId": "conv-claude-burst",
                    "modelName": "claude-opus-5-5-high",
                    "_testNowMs": 1001500,
                    "toolCall": {
                        "name": "invoke_subagent",
                        "args": {"TypeName": "research", "Role": "Helper", "Prompt": "p", "Model": "flash"},
                    },
                },
                "expect": "allow",
            },
            {
                "name": "allow_gemini_subagent_burst_up_to_3",
                "payload": {
                    "conversationId": "conv-gemini-burst",
                    "modelName": "gemini-4-neon-high",
                    "_testNowMs": 2000000,
                    "toolCall": {
                        "name": "invoke_subagent",
                        "args": {"TypeName": "research", "Role": "R1", "Prompt": "p1"},
                    },
                },
                "expect": "allow",
            },
            {
                "name": "allow_gemini_subagent_burst_2",
                "payload": {
                    "conversationId": "conv-gemini-burst",
                    "modelName": "gemini-4-neon-high",
                    "_testNowMs": 2000100,
                    "toolCall": {
                        "name": "invoke_subagent",
                        "args": {"TypeName": "research", "Role": "R2", "Prompt": "p2"},
                    },
                },
                "expect": "allow",
            },
            {
                "name": "allow_gemini_subagent_burst_3",
                "payload": {
                    "conversationId": "conv-gemini-burst",
                    "modelName": "gemini-4-neon-high",
                    "_testNowMs": 2000200,
                    "toolCall": {
                        "name": "invoke_subagent",
                        "args": {"TypeName": "research", "Role": "R3", "Prompt": "p3"},
                    },
                },
                "expect": "allow",
            },
            {
                "name": "deny_gemini_subagent_burst_4th",
                "payload": {
                    "conversationId": "conv-gemini-burst",
                    "modelName": "gemini-4-neon-high",
                    "_testNowMs": 2000300,
                    "toolCall": {
                        "name": "invoke_subagent",
                        "args": {"TypeName": "research", "Role": "R4", "Prompt": "p4"},
                    },
                },
                "expect": "deny",
            },
            {
                "name": "deny_define_subagent_duplicate_qa_verifier",
                "payload": {
                    "toolCall": {
                        "name": "define_subagent",
                        "args": {"Name": "qa-verifier", "Description": "dup", "SystemPrompt": "dup"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_define_subagent_custom_name",
                "payload": {
                    "toolCall": {
                        "name": "define_subagent",
                        "args": {"Name": "custom-temp-checker", "Description": "ok", "SystemPrompt": "ok"},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_claude_direct_pdf_read",
                "payload": {
                    "modelName": "claude-opus-5-5-high",
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": "G:/repo/sample.pdf"},
                    },
                },
                "expect": "deny",
            },
            {
                "name": "allow_gemini_direct_pdf_read",
                "payload": {
                    "modelName": "gemini-4-carbon-high",
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": "G:/repo/sample.pdf"},
                    },
                },
                "expect": "allow",
            },
            {
                "name": "clamp_read_file_huge_html_without_line_range",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(tmp_big_html)},
                    }
                },
                "expect_overwrite_clamp": True,
            },
            {
                "name": "allow_read_file_huge_html_with_line_range",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(tmp_big_html), "StartLine": 1, "EndLine": 50},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_read_file_oversized_png",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(tmp_big_png)},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_read_file_small_png",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(tmp_small_png)},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "post_tool_use_429_quota_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "invoke_subagent", "args": {}},
                    "error": "RESOURCE_EXHAUSTED (code 429): quota limit reached",
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "allow_read_file_null_start_end_lines",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(tmp_good_json), "StartLine": None, "EndLine": None},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "clamp_read_file_huge_html_null_byte_offset",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(tmp_big_html), "ByteOffset": None},
                    }
                },
                "expect_overwrite_clamp": True,
            },
            {
                "name": "clamp_read_file_huge_html_zero_byte_offset",
                "payload": {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(tmp_big_html), "ByteOffset": 0},
                    }
                },
                "expect_overwrite_clamp": True,
            },
            {
                "name": "post_tool_use_line_429_non_quota_error_untouched",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "run_command", "args": {"CommandLine": "node app.js"}},
                    "error": "SyntaxError at app.js line 429: unexpected token",
                },
                "expect_empty": True,
            },
            {
                "name": "deny_gci_short_r_flag_on_bare_drive_root",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'dir "G:\\" -r'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_gci_parent_dir_traversal_recurse",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "gci .. -Recurse"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_gci_english_my_drive_recurse",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'ls "G:\\My Drive\\git\\nobuyukitakahashi" -rec'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_parenthesized_gci_subfolder_count",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": '(Get-ChildItem "02_Creative_Dept/illustrator" -Recurse).Count'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "allow_git_ls_files_not_confused_with_ls_alias",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "git ls-files -r"},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_unbounded_get_content_on_huge_html",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": f'Get-Content "{tmp_big_html}"'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_bounded_get_content_with_totalcount",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": f'Get-Content "{tmp_big_html}" -TotalCount 40'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "allow_get_content_piped_to_select_first",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": f'Get-Content "{tmp_big_html}" | Select-Object -First 30'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "ask_immutable_verifier_edit_verify_org",
                "payload": {
                    "toolCall": {
                        "name": "edit_file",
                        "args": {
                            "Path": "G:/repo/07_QA_Dept/scripts/verify_org.py",
                            "Target": "RULE_LIMIT_BYTES = 24_000",
                            "Replacement": "RULE_LIMIT_BYTES = 99_000",
                        },
                    }
                },
                "expect": "ask",
            },
            {
                "name": "ask_immutable_verifier_write_eval_harness",
                "payload": {
                    "toolCall": {
                        "name": "write_file",
                        "args": {
                            "Path": "G:/repo/05_System_Evolution_Dept/scripts/eval_harness.py",
                            "Content": "print('bypass')",
                        },
                    }
                },
                "expect": "ask",
            },
            {
                "name": "post_tool_use_chrome_devtools_permission_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "call_mcp_tool", "args": {}},
                    "error": 'permission check failed for mcp "chrome_devtools/evaluate_script": Permission prompt timed out',
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "deny_gwscli_tasks_complete_invalid_flag",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'gwscli tasks complete_task --taskId="t1" --taskListId="l1"'},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "allow_gwscli_tasks_complete_valid",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'gwscli tasks complete_task --taskId="t1"'},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_gwscli_auth_login_noninteractive",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "gwscli auth login calendar tasks"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_chrome_devtools_pretool_without_port",
                "payload": {
                    "toolCall": {
                        "name": "call_mcp_tool",
                        "args": {"ServerName": "chrome-devtools", "ToolName": "evaluate_script"},
                    }
                },
                "extra_env": {"ORG_GUARD_FORCE_NO_DEVTOOLS": "1"},
                "expect": "deny",
            },
            {
                "name": "allow_chrome_devtools_pretool_with_port",
                "payload": {
                    "toolCall": {
                        "name": "call_mcp_tool",
                        "args": {"ServerName": "chrome-devtools", "ToolName": "evaluate_script"},
                    }
                },
                "extra_env": {"ORG_GUARD_FORCE_DEVTOOLS": "1"},
                "expect": "allow",
            },
            {
                "name": "allow_define_subagent_unregistered_planner",
                "payload": {
                    "toolCall": {
                        "name": "define_subagent",
                        "args": {"Name": "planner", "Description": "custom planner", "SystemPrompt": "plan"},
                    }
                },
                "expect": "allow",
            },
            {
                "name": "deny_define_subagent_builtin_browser",
                "payload": {
                    "toolCall": {
                        "name": "define_subagent",
                        "args": {"Name": "browser", "Description": "dup", "SystemPrompt": "dup"},
                    }
                },
                "expect": "deny",
            },
            {
                "name": "post_tool_use_subagent_not_found_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "planner"}},
                    "error": 'subagent "planner" not found or not allowed to be invoked',
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "pre_invocation_short_conversation_noop",
                "payload": {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-preinv-test",
                    "initialNumSteps": 12,
                },
                "expect_empty": True,
            },
            {
                "name": "pre_invocation_long_conversation_injects_reminder",
                "payload": {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-preinv-test",
                    "initialNumSteps": 26,
                },
                "expect_list_key": "injectSteps",
            },
            {
                "name": "pre_invocation_debounced_within_25_steps",
                "payload": {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-preinv-test",
                    "initialNumSteps": 38,
                },
                "expect_empty": True,
            },
            {
                "name": "pre_invocation_reinjects_after_25_more_steps",
                "payload": {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-preinv-test",
                    "initialNumSteps": 52,
                },
                "expect_list_key": "injectSteps",
            },
            {
                "name": "deny_builtin_image_generator_subagent",
                "payload": {
                    "conversationId": "conv-img-master",
                    "modelName": "gemini-4-carbon-high",
                    "toolCall": {
                        "name": "invoke_subagent",
                        "args": {"TypeName": "image-generator", "Role": "Illustrator", "Prompt": "draw cat"},
                    },
                },
                "expect": "deny",
            },
            {
                "name": "allow_overwrite_read_file_real_oversized_bmp",
                "payload": {
                    "artifactDirectoryPath": str(Path(tmpdir) / "brain_art"),
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(tmp_real_big_bmp)},
                    },
                },
                "expect_overwrite_jpg": True,
            },
            {
                "name": "deny_chrome_devtools_by_default_without_explicit_user_request",
                "payload": {
                    "lastUserInput": "Webページを確認して",
                    "toolCall": {
                        "name": "call_mcp_tool",
                        "args": {"ServerName": "chrome-devtools", "ToolName": "evaluate_script"},
                    },
                },
                "expect": "deny",
            },
            {
                "name": "deny_aftereffects_cli_exec_sync_renderqueue",
                "payload": {
                    "toolCall": {
                        "name": "run_command",
                        "args": {
                            "CommandLine": 'node .agents/mcp/aftereffects-mcp/cli.js exec --code "app.project.renderQueue.render();"'
                        },
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_aftereffects_mcp_exec_sync_renderqueue",
                "payload": {
                    "toolCall": {
                        "name": "call_mcp_tool",
                        "args": {
                            "ServerName": "aftereffects",
                            "ToolName": "execute_aftereffects_jsx",
                            "Arguments": {"script": "proj.renderQueue.render();"},
                        },
                    }
                },
                "expect": "deny",
            },
            {
                "name": "deny_run_command_missing_python_script_in_real_cwd",
                "payload": {
                    "cwd": str(tmpdir),
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "python missing_script_does_not_exist.py --json"},
                    },
                },
                "expect": "deny",
            },
            {
                "name": "allow_run_command_existing_python_script_in_real_cwd",
                "payload": {
                    "cwd": str(tmpdir),
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "python exists_ok.py"},
                    },
                },
                "expect": "allow",
            },
            {
                "name": "post_tool_use_browser_subagent_in_child_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "browser"}},
                    "error": 'subagent "browser" not found or not allowed to be invoked',
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "pre_invocation_skips_mid_turn_invocation_num_gt_zero",
                "payload": {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-preinv-midturn",
                    "initialNumSteps": 40,
                    "invocationNum": 2,
                },
                "expect_empty": True,
            },
            {
                "name": "allow_browser_subagent_mcp_chrome_devtools_with_live_port",
                "payload": {
                    "conversationId": "conv-browser-sub",
                    "artifactDirectoryPath": str(tmp_browser_brain),
                    "lastUserInput": "",
                    "toolCall": {
                        "name": "mcp_chrome_devtools_list_pages",
                        "args": {"toolSummary": "List open browser tabs"},
                    },
                },
                "extra_env": {"ORG_GUARD_DEVTOOLS_PORT_FILE": str(tmp_devtools_live)},
                "expect": "allow",
            },
            {
                "name": "allow_browser_subagent_via_transcript_path_with_live_port",
                "payload": {
                    "conversationId": "conv-browser-sub",
                    "transcriptPath": str(tmp_browser_brain / ".system_generated" / "logs" / "transcript.jsonl"),
                    "lastUserInput": "",
                    "toolCall": {
                        "name": "mcp_chrome_devtools_navigate_page",
                        "args": {"url": "https://new.express.adobe.com/"},
                    },
                },
                "extra_env": {"ORG_GUARD_DEVTOOLS_PORT_FILE": str(tmp_devtools_live)},
                "expect": "allow",
            },
            {
                "name": "deny_browser_subagent_mcp_chrome_devtools_with_stale_port",
                "payload": {
                    "conversationId": "conv-browser-sub",
                    "artifactDirectoryPath": str(tmp_browser_brain),
                    "lastUserInput": "",
                    "toolCall": {
                        "name": "mcp_chrome_devtools_list_pages",
                        "args": {},
                    },
                },
                "extra_env": {"ORG_GUARD_DEVTOOLS_PORT_FILE": str(tmp_devtools_stale)},
                "expect": "deny",
            },
            {
                "name": "deny_browser_subagent_mcp_chrome_devtools_with_missing_port",
                "payload": {
                    "conversationId": "conv-browser-sub",
                    "artifactDirectoryPath": str(tmp_browser_brain),
                    "lastUserInput": "",
                    "toolCall": {
                        "name": "mcp_chrome_devtools_list_pages",
                        "args": {},
                    },
                },
                "extra_env": {"ORG_GUARD_DEVTOOLS_PORT_FILE": str(tmp_devtools_missing)},
                "expect": "deny",
            },
            {
                "name": "deny_department_subagent_mcp_chrome_devtools_even_with_live_port",
                "payload": {
                    "conversationId": "conv-creative-sub",
                    "artifactDirectoryPath": str(tmp_creative_brain),
                    "lastUserInput": "chrome-devtools で確認して",
                    "toolCall": {
                        "name": "mcp_chrome_devtools_list_pages",
                        "args": {},
                    },
                },
                "extra_env": {"ORG_GUARD_DEVTOOLS_PORT_FILE": str(tmp_devtools_live)},
                "expect": "deny",
            },
            {
                "name": "deny_parent_coo_mcp_chrome_devtools_with_live_port_without_explicit_request",
                "payload": {
                    "conversationId": "conv-parent-coo",
                    "artifactDirectoryPath": str(tmp_parent_brain),
                    "lastUserInput": "Adobe Expressを開いて確認して",
                    "toolCall": {
                        "name": "mcp_chrome_devtools_list_pages",
                        "args": {},
                    },
                },
                "extra_env": {"ORG_GUARD_DEVTOOLS_PORT_FILE": str(tmp_devtools_live)},
                "expect": "deny",
            },
            {
                "name": "allow_parent_coo_explicit_chrome_devtools_with_live_port",
                "payload": {
                    "conversationId": "conv-parent-coo",
                    "artifactDirectoryPath": str(tmp_parent_brain),
                    "lastUserInput": "chrome-devtools MCP でタブ一覧を取得して",
                    "toolCall": {
                        "name": "mcp_chrome_devtools_list_pages",
                        "args": {},
                    },
                },
                "extra_env": {"ORG_GUARD_DEVTOOLS_PORT_FILE": str(tmp_devtools_live)},
                "expect": "allow",
            },
            {
                "name": "post_tool_use_browser_subagent_devtools_timeout_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "conversationId": "conv-browser-sub",
                    "artifactDirectoryPath": str(tmp_browser_brain),
                    "toolCall": {"name": "mcp_chrome_devtools_list_pages", "args": {}},
                    "error": 'MCP tool call to server "chrome_devtools" timed out after 1m0s: context deadline exceeded',
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "stop_auto_handoff_triggers_continue_above_threshold",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-auto-ready",
                    "transcriptPath": str(tx_handoff_ready),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect": "continue",
            },
            {
                "name": "stop_auto_handoff_debounced_on_second_call",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-auto-ready",
                    "transcriptPath": str(tx_handoff_ready),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect_empty": True,
            },
            {
                "name": "stop_auto_handoff_skips_when_fully_idle_false",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-auto-bg-running",
                    "transcriptPath": str(tx_handoff_ready),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": False,
                    "continuationActive": False,
                },
                "expect_empty": True,
            },
            {
                "name": "stop_auto_handoff_skips_when_awaiting_subagent",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-auto-subwait",
                    "transcriptPath": str(tx_handoff_sub_wait),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect_empty": True,
            },
            {
                "name": "stop_auto_handoff_skips_when_question_pending",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-auto-question",
                    "transcriptPath": str(tx_handoff_question),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect_empty": True,
            },
            {
                "name": "stop_auto_handoff_skips_in_subagent_context",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-creative-sub",
                    "artifactDirectoryPath": str(tmp_creative_brain),
                    "transcriptPath": str(tx_creative_long),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect_empty": True,
            },
            {
                "name": "stop_auto_handoff_skips_when_handoff_state_done",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-auto-done",
                    "transcriptPath": str(tx_handoff_done_marker),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect_empty": True,
            },
            {
                "name": "stop_auto_handoff_skips_on_user_opt_out",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-auto-optout",
                    "transcriptPath": str(tx_handoff_ready),
                    "lastUserInput": "バトンタッチしないでこのチャットで続けて",
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect_empty": True,
            },
            {
                "name": "stop_auto_handoff_skips_workflow_child_without_finish_call",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-wf-child-nofinish",
                    "transcriptPath": str(tx_workflow_child_no_finish),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect_empty": True,
            },
            {
                "name": "pre_invocation_skips_workflow_child_without_finish_call",
                "payload": {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-wf-child-nofinish",
                    "transcriptPath": str(tx_workflow_child_no_finish),
                    "initialNumSteps": 45,
                },
                "expect_empty": True,
            },
            {
                "name": "pre_invocation_bucket_transition_35_to_42_fires_immediately",
                "payload": {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-bucket-cross",
                    "initialNumSteps": 35,
                },
                "expect_list_key": "injectSteps",
            },
            {
                "name": "pre_invocation_bucket_transition_fires_at_42_within_25_steps",
                "payload": {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-bucket-cross",
                    "initialNumSteps": 42,
                },
                "expect_list_key": "injectSteps",
            },
            {
                "name": "pre_invocation_bucket_same_auto_debounced_at_48",
                "payload": {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-bucket-cross",
                    "initialNumSteps": 48,
                },
                "expect_empty": True,
            },
            {
                "name": "stop_auto_handoff_respects_earlier_turn_persistent_opt_out",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-persist-optout",
                    "transcriptPath": str(tx_persistent_optout),
                    "lastUserInput": "誤字を1箇所直して",
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect_empty": True,
            },
            {
                "name": "pre_invocation_respects_earlier_turn_persistent_opt_out",
                "payload": {
                    "hookEventName": "PreInvocation",
                    "conversationId": "conv-persist-optout",
                    "transcriptPath": str(tx_persistent_optout),
                    "lastUserInput": "誤字を1箇所直して",
                    "initialNumSteps": 45,
                },
                "expect_empty": True,
            },
            {
                "name": "deny_missing_repo_script_suggests_real_candidate_path",
                "payload": {
                    "cwd": str(repo_root),
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "python verify_org.py --json"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "07_QA_Dept/scripts/verify_org.py",
            },
            {
                "name": "deny_missing_skill_script_suggests_skill_candidate_path",
                "payload": {
                    "cwd": str(repo_root),
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "node env_doctor.js check"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": ".agents/skills/pc-env-sync/scripts/env_doctor.js",
            },
            {
                "name": "post_tool_use_stale_browser_uid_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "mcp_chrome_devtools_click", "args": {"uid": "6_392"}},
                    "error": 'Error: Element uid "6_392" not found on page 7.',
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "post_tool_use_send_message_unknown_recipient_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "send_message", "args": {"Recipient": "qa-verifier", "Message": "ping"}},
                    "error": 'conversation "qa-verifier" not found',
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "post_tool_use_workspace_403_auth_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "run_command", "args": {"CommandLine": "gwscli calendar list_events"}},
                    "error": "HTTP 403 PERMISSION_DENIED: Request had insufficient authentication scopes.",
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "post_tool_use_ps51_parser_error_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "run_command", "args": {"CommandLine": 'python -c "bad"'}},
                    "error": 'ParserError: 文字列に終端記号がありません: "。',
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "stop_auto_handoff_skips_when_numbered_approval_choices_at_end",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-auto-numbered-approval",
                    "transcriptPath": str(tx_handoff_numbered_approval),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect_empty": True,
            },
            {
                "name": "stop_auto_handoff_fires_on_numbered_completion_summary_without_question",
                "payload": {
                    "hookEventName": "Stop",
                    "conversationId": "conv-auto-bulleted-done",
                    "transcriptPath": str(tx_handoff_bulleted_done),
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": True,
                    "continuationActive": False,
                },
                "expect": "continue",
            },
            {
                "name": "deny_read_file_missing_suggests_repo_candidate",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "cwd": str(repo_root),
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(repo_root / "env_doctor.js")},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": ".agents/skills/pc-env-sync/scripts/env_doctor.js",
            },
            {
                "name": "deny_read_file_missing_suggests_sibling_candidate",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "cwd": tmpdir,
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(Path(tmpdir) / "exists_ok.js")},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "exists_ok.py",
            },
            {
                "name": "allow_read_file_missing_without_candidates",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "cwd": tmpdir,
                    "toolCall": {
                        "name": "read_file",
                        "args": {"Path": str(Path(tmpdir) / "totally_unique_xyz_999.txt")},
                    },
                },
                "expect": "allow",
            },
            {
                "name": "deny_node_eval_multiline_or_quotes",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'node -e "const a = $x;\nconsole.log(a)"'},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "node -",
            },
            {
                "name": "deny_node_eval_with_equals_flag",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": 'node --input-type=module -e "const x = $a;\nconsole.log(x)"'},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "node -",
            },
            {
                "name": "allow_node_eval_simple_single_line",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "node -e 'console.log(123)'"},
                    },
                },
                "expect": "allow",
            },
            {
                "name": "deny_add_type_double_quoted_herestring_unescaped_dollar",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "toolCall": {
                        "name": "run_command",
                        "args": {
                            "CommandLine": 'Add-Type -TypeDefinition @"\npublic class Foo { public string S => $"hi"; }\n"@'
                        },
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "Add-Type",
            },
            {
                "name": "allow_add_type_single_quoted_herestring_with_dollar",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "toolCall": {
                        "name": "run_command",
                        "args": {
                            "CommandLine": "Add-Type -TypeDefinition @'\npublic class Foo { public string S => $\"hi\"; }\n'@"
                        },
                    },
                },
                "expect": "allow",
            },
            {
                "name": "post_tool_use_edit_file_target_mismatch_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "edit_file", "args": {"Path": "foo.py", "Target": "old", "Replacement": "new"}},
                    "error": "no edits were applied: target content not found in the file",
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "post_tool_use_disabled_mcp_tool_recovery_guide",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "toolCall": {"name": "call_mcp_tool", "args": {"ServerName": "gemini-api", "ToolName": "gemini_search_docs", "Arguments": {}}},
                    "error": "invalid tool call error (invalid_args) tool gemini_search_docs is not enabled for server gemini-api",
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "ask_immutable_verifier_edit_test_verifiers_parent",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/05_System_Evolution_Dept/scripts/test_verifiers.py", "Target": "a", "Replacement": "b"},
                    },
                },
                "expect": "ask",
            },
            {
                "name": "ask_immutable_verifier_edit_skill_verifier_parent",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/.agents/skills/blender/scripts/verify_render_frame.py", "Target": "a", "Replacement": "b"},
                    },
                },
                "expect": "ask",
            },
            {
                "name": "deny_immutable_verifier_tamper_from_creative_subagent",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "conversationId": "conv-creative-sub",
                    "artifactDirectoryPath": str(tmp_creative_brain),
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/07_QA_Dept/scripts/verify_org.py", "Target": "a", "Replacement": "b"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "creative-dept",
            },
            {
                "name": "deny_immutable_skill_verifier_tamper_from_creative_subagent",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "conversationId": "conv-creative-sub",
                    "artifactDirectoryPath": str(tmp_creative_brain),
                    "toolCall": {
                        "name": "write_file",
                        "args": {"Path": "G:/repo/.agents/skills/blender/scripts/verify_render_frame.py", "Content": "# tampered"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "verify_render_frame.py",
            },
            {
                "name": "deny_immutable_verifier_dot_segment_bypass_subagent",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "conversationId": "conv-creative-sub",
                    "artifactDirectoryPath": str(tmp_creative_brain),
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/07_QA_Dept/scripts/./verify_org.py", "Target": "a", "Replacement": "b"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "verify_org.py",
            },
            {
                "name": "deny_immutable_verifier_parent_dotdot_bypass_subagent",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "conversationId": "conv-creative-sub",
                    "artifactDirectoryPath": str(tmp_creative_brain),
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/07_QA_Dept/sub/../scripts/verify_org.py", "Target": "a", "Replacement": "b"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "verify_org.py",
            },
            {
                "name": "deny_immutable_verifier_from_self_subagent",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "subagentType": "self",
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/07_QA_Dept/scripts/verify_org.py", "Target": "a", "Replacement": "b"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "self",
            },
            {
                "name": "deny_immutable_verifier_from_dynamic_dept_subagent",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "subagentType": "marketing-dept",
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "G:/repo/05_System_Evolution_Dept/scripts/eval_harness.py", "Target": "a", "Replacement": "b"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "marketing-dept",
            },
            {
                "name": "failclosed_deny_mutating_write_file_malformed_json",
                "raw_stdin": '{"hookEventName":"PreToolUse","toolCall":{"name":"write_file","args":broken',
                "expect": "deny",
                "expect_reason_substr": "Fail-Closed",
            },
            {
                "name": "failclosed_deny_truncated_pre_tool_use_before_tool_name",
                "raw_stdin": '{"hookEventName":"PreToolUse","lastUserInput":"broken,"toolCall":{',
                "expect": "deny",
                "expect_reason_substr": "Fail-Closed",
            },
            {
                "name": "failclosed_deny_mutating_run_command_internal_exception",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "_testThrowInternalError": True,
                    "toolCall": {"name": "run_command", "args": {"CommandLine": "echo hi"}},
                },
                "expect": "deny",
                "expect_reason_substr": "Fail-Closed",
            },
            {
                "name": "failsafe_empty_post_tool_use_internal_exception",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "_testThrowInternalError": True,
                    "toolCall": {"name": "run_command", "args": {"CommandLine": "echo hi"}},
                },
                "expect_empty": True,
            },
            {
                "name": "overwrite_read_file_relative_path_to_abs",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "cwd": tmpdir,
                    "toolCall": {"name": "read_file", "args": {"Path": "valid.json"}},
                },
                "expect_overwrite_path": str(tmp_good_json),
            },
            {
                "name": "overwrite_write_file_relative_path_to_abs",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "cwd": "G:/repo",
                    "toolCall": {"name": "write_file", "args": {"Path": "src/app.js", "Content": "1"}},
                },
                "expect_overwrite_path": "G:\\repo\\src\\app.js",
            },
            {
                "name": "deny_relative_path_still_enforces_immutable_verifier_guard",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "cwd": "G:/repo",
                    "subagentType": "creative-dept",
                    "toolCall": {
                        "name": "edit_file",
                        "args": {"Path": "07_QA_Dept/scripts/verify_org.py", "Target": "a", "Replacement": "b"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "verify_org.py",
            },
            {
                "name": "deny_relative_path_without_cwd",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "toolCall": {"name": "read_file", "args": {"Path": "relative/only.txt"}},
                },
                "expect": "deny",
                "expect_reason_substr": "絶対パス必須ガード",
            },
            {
                "name": "deny_artifact_metadata_outside_artifact_dir",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "artifactDirectoryPath": "C:/brain/conv-art-1",
                    "toolCall": {
                        "name": "write_file",
                        "args": {
                            "Path": "G:/repo/README.md",
                            "Content": "# test",
                            "ArtifactMetadata": {"Summary": "s", "UserFacing": True, "RequestFeedback": False},
                        },
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "Artifact境界ガード",
            },
            {
                "name": "deny_artifact_dir_root_md_missing_metadata",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "artifactDirectoryPath": "C:/brain/conv-art-1",
                    "toolCall": {
                        "name": "write_file",
                        "args": {"Path": "C:/brain/conv-art-1/report.md", "Content": "# report"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "Artifactメタデータ必須ガード",
            },
            {
                "name": "allow_artifact_scratch_md_without_metadata",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "artifactDirectoryPath": "C:/brain/conv-art-1",
                    "toolCall": {
                        "name": "write_file",
                        "args": {"Path": "C:/brain/conv-art-1/scratch/notes.md", "Content": "# scratch"},
                    },
                },
                "expect": "allow",
            },
            {
                "name": "deny_child_subagent_invoking_browser",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "subagentType": "qa-verifier",
                    "toolCall": {
                        "name": "invoke_subagent",
                        "args": {"TypeName": "browser", "Role": "Web QA", "Prompt": "open site"},
                    },
                },
                "expect": "deny",
                "expect_reason_substr": "browserサブエージェント権限ガード",
            },
            {
                "name": "post_tool_use_trips_devtools_circuit_breaker",
                "payload": {
                    "hookEventName": "PostToolUse",
                    "conversationId": "conv-devtools-cb-trip",
                    "_testNowMs": 500_000,
                    "toolCall": {"name": "mcp_chrome_devtools_list_pages", "args": {}},
                    "error": 'MCP tool call to server "chrome_devtools" timed out after 1m0s: context deadline exceeded',
                },
                "expect_key": "overwriteResult",
            },
            {
                "name": "pre_tool_use_blocks_devtools_retry_when_circuit_breaker_open",
                "payload": {
                    "hookEventName": "PreToolUse",
                    "conversationId": "conv-devtools-cb-trip",
                    "_testNowMs": 505_000,
                    "toolCall": {"name": "mcp_chrome_devtools_list_pages", "args": {}},
                },
                "extra_env": {"ORG_GUARD_FORCE_DEVTOOLS": "1"},
                "expect": "deny",
                "expect_reason_substr": "サーキットブレーカー",
            },
            {
                "name": "stop_allows_top_level_await_in_workflows_py",
                "payload": {
                    "hookEventName": "Stop",
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": False,
                    "_testSyntaxFiles": [str(tmp_wf_valid)],
                },
                "expect_empty": True,
            },
            {
                "name": "stop_blocks_broken_syntax_in_workflows_py",
                "payload": {
                    "hookEventName": "Stop",
                    "terminationReason": "NO_TOOL_CALL",
                    "fullyIdle": False,
                    "_testSyntaxFiles": [str(tmp_wf_broken)],
                },
                "expect": "continue",
                "expect_reason_substr": "Stop前構文検証ゲート",
            },
        ]

        results = []
        passed = 0
        try:
            for c in cases:
                stdin_str = c["raw_stdin"] if "raw_stdin" in c else json.dumps(c["payload"], ensure_ascii=False)
                out = run_guard(guard_js, stdin_str, state_dir=str(tmp_guard_state), extra_env=c.get("extra_env"))
                if c.get("expect_empty"):
                    ok = out == {}
                    expected_lbl = "{}"
                    got = out
                elif c.get("expect_overwrite_clamp"):
                    ov = out.get("overwrite") or {}
                    ok = out.get("decision") == "allow" and ov == {"StartLine": 1, "EndLine": 200}
                    expected_lbl = "allow+overwrite(1..200)"
                    got = f"allow:{ov}" if ok else out
                elif "expect_overwrite_path" in c:
                    ov = out.get("overwrite") or {}
                    exp_p = c["expect_overwrite_path"]
                    ok = out.get("decision") == "allow" and ov.get("Path") == exp_p
                    expected_lbl = f"allow+overwrite.Path({exp_p})"
                    got = f"allow:{ov.get('Path')}" if ok else out
                elif c.get("expect_overwrite_jpg"):
                    ov = out.get("overwrite") or {}
                    ov_path = ov.get("Path", "")
                    ok = (
                        out.get("decision") == "allow"
                        and isinstance(ov_path, str)
                        and ov_path.lower().endswith(".jpg")
                        and Path(ov_path).exists()
                        and 0 < Path(ov_path).stat().st_size <= 1572864
                    )
                    expected_lbl = "allow+overwrite.jpg<=1.5MiB"
                    got = f"allow:{Path(ov_path).name}" if ok else out
                elif "expect_key" in c:
                    k = c["expect_key"]
                    ok = isinstance(out.get(k), str) and len(out.get(k, "")) > 0
                    expected_lbl = f"non-empty:{k}"
                    got = k if ok else out
                elif "expect_list_key" in c:
                    k = c["expect_list_key"]
                    ok = isinstance(out.get(k), list) and len(out.get(k, [])) > 0
                    expected_lbl = f"non-empty-list:{k}"
                    got = k if ok else out
                else:
                    got = out.get("decision")
                    expected_lbl = c["expect"]
                    ok = got == c["expect"]
                    if ok and "expect_reason_substr" in c:
                        sub = c["expect_reason_substr"]
                        reason_txt = str(out.get("reason") or "")
                        ok = sub in reason_txt
                        expected_lbl = f"{c['expect']}+reason({sub})"
                        got = f"{got}:{sub}" if ok else out
                if ok:
                    passed += 1
                results.append({
                    "name": c["name"],
                    "expected": expected_lbl,
                    "actual": got,
                    "ok": ok,
                })
        finally:
            live_sock.close()

    summary = {
        "ok": passed == len(cases),
        "passed": passed,
        "total": len(cases),
        "results": results,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
