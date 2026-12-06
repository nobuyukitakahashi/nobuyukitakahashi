#!/usr/bin/env python3
"""
05_System_Evolution_Dept: Governance Guardrail Regression Eval Suite (eval_harness.py)
- Executes deterministic unit tests against .agents/plugins/global-master-rules/scripts/org_guard.js
- Verifies PreToolUse allow / deny / ask decisions and fail-safe handling without mutating real files.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run_guard(guard_js: Path, stdin_str: str) -> dict:
    import os
    env = dict(os.environ)
    env["ORG_GUARD_FORCE_WIN"] = "1"
    proc = subprocess.run(
        ["node", str(guard_js)],
        input=stdin_str,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=5,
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

    if not guard_js.exists():
        print(json.dumps({"ok": False, "error": f"Missing {guard_js}"}))
        return 1

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_agents_md = Path(tmpdir) / "AGENTS.md"
        tmp_agents_md.write_text("x" * 23_500, encoding="utf-8")
        tmp_bad_json = Path(tmpdir) / "broken.json"
        tmp_bad_json.write_text("{invalid json", encoding="utf-8")
        tmp_good_json = Path(tmpdir) / "valid.json"
        tmp_good_json.write_text('{"ok": true}\n', encoding="utf-8")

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
        ]

        results = []
        passed = 0
        for c in cases:
            stdin_str = c["raw_stdin"] if "raw_stdin" in c else json.dumps(c["payload"], ensure_ascii=False)
            out = run_guard(guard_js, stdin_str)
            if c.get("expect_empty"):
                ok = out == {}
                expected_lbl = "{}"
                got = out
            elif "expect_key" in c:
                k = c["expect_key"]
                ok = isinstance(out.get(k), str) and len(out.get(k, "")) > 0
                expected_lbl = f"non-empty:{k}"
                got = k if ok else out
            else:
                got = out.get("decision")
                expected_lbl = c["expect"]
                ok = got == c["expect"]
            if ok:
                passed += 1
            results.append({
                "name": c["name"],
                "expected": expected_lbl,
                "actual": got,
                "ok": ok,
            })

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
