#!/usr/bin/env python3
"""
Batch preview & synchronization helper for official Google Workspace CLI (gwscli).
Features:
- Auto-resolves sibling `<minutes>.gdoc.json` URL when `--minutes-md` is supplied
- Validates gwscli date/time constraints (local ISO 8601 without Z/offset; Asia/Tokyo timezone on tasks)
- Deduplicates Google Tasks against `gwscli tasks list_tasks` (skips already-open identical titles)
- Checks Google Calendar schedule overlaps via `gwscli calendar list_events` before creating events
- Batch-creates Google Tasks (`--apply-tasks`); outputs ready-to-run `gwscli calendar create_event` commands
  so Antigravity can handle HITL (`ALLOW_ONCE`) natively.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LOCAL_DT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")
TIME_RE = re.compile(r"^\d{2}:\d{2}:\d{2}$")


def find_gwscli() -> str | None:
    which_p = shutil.which("gwscli")
    if which_p:
        return which_p
    home = Path.home()
    cand = home / ".local" / "bin" / ("gwscli.exe" if os.name == "nt" else "gwscli")
    if cand.exists():
        return str(cand)
    cand_bin = home / "bin" / ("gwscli.exe" if os.name == "nt" else "gwscli")
    if cand_bin.exists():
        return str(cand_bin)
    return None


def run_gws(gws_bin: str, args: list[str], timeout: int = 20) -> tuple[int, str, str]:
    proc = subprocess.run(
        [gws_bin, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip()


def resolve_doc_url(plan: dict, minutes_md: str) -> str:
    if plan.get("doc_url"):
        return str(plan["doc_url"]).strip()
    if minutes_md:
        md_p = Path(minutes_md)
        gdoc_meta = md_p.with_suffix(".gdoc.json")
        if gdoc_meta.exists():
            try:
                meta = json.loads(gdoc_meta.read_text(encoding="utf-8"))
                if meta.get("url"):
                    return str(meta["url"]).strip()
                if meta.get("doc_id"):
                    return f"https://docs.google.com/document/d/{meta['doc_id']}/edit"
            except Exception:
                pass
    return ""


def validate_plan(plan: dict) -> list[str]:
    errs: list[str] = []
    for idx, t in enumerate(plan.get("tasks", []), 1):
        title = str(t.get("title", "")).strip()
        if not title:
            errs.append(f"tasks[{idx}]: missing 'title'")
        for df in ("deadlineDate", "scheduledDate"):
            val = str(t.get(df, "")).strip()
            if val and not DATE_RE.match(val):
                errs.append(f"tasks[{idx}].{df}: '{val}' must be YYYY-MM-DD")
        st = str(t.get("scheduledTime", "")).strip()
        if st:
            if not TIME_RE.match(st):
                errs.append(f"tasks[{idx}].scheduledTime: '{st}' must be HH:MM:SS")
            if not str(t.get("scheduledDate", "")).strip():
                errs.append(f"tasks[{idx}].scheduledTime requires scheduledDate")
    for idx, ev in enumerate(plan.get("events", []), 1):
        if not str(ev.get("summary", "")).strip():
            errs.append(f"events[{idx}]: missing 'summary'")
        for tf in ("startTime", "endTime"):
            val = str(ev.get(tf, "")).strip()
            if not LOCAL_DT_RE.match(val):
                errs.append(
                    f"events[{idx}].{tf}: '{val}' must be local ISO 8601 YYYY-MM-DDTHH:MM:SS without Z or UTC offset"
                )
    return errs


def ps_quote(val: str) -> str:
    escaped = val.replace("`", "``").replace('"', '`"').replace("$", "`$").replace("\r\n", "\n").replace("\n", "`n")
    return f'"{escaped}"'


def build_task_args(task: dict, doc_url: str, default_tz: str, meeting_label: str) -> list[str]:
    title = str(task["title"]).strip()
    assignee = str(task.get("assignee", "")).strip()
    if assignee and assignee not in title:
        title = f"{title}（担当：{assignee}）"

    desc_parts: list[str] = []
    if task.get("description"):
        desc_parts.append(str(task["description"]).strip())
    elif meeting_label:
        desc_parts.append(f"会議：{meeting_label}")
    if doc_url and doc_url not in "\n".join(desc_parts):
        desc_parts.append(f"議事録：{doc_url}")

    cmd = ["tasks", "create_task", f"--title={title}"]
    deadline = str(task.get("deadlineDate", "")).strip()
    scheduled = str(task.get("scheduledDate", "")).strip()
    sched_time = str(task.get("scheduledTime", "")).strip()
    tz = str(task.get("timeZone") or default_tz).strip()
    if deadline:
        cmd.append(f"--deadlineDate={deadline}")
    if scheduled:
        cmd.append(f"--scheduledDate={scheduled}")
    if sched_time:
        cmd.append(f"--scheduledTime={sched_time}")
    if deadline or scheduled or sched_time:
        cmd.append(f"--timeZone={tz}")
    if task.get("taskListId"):
        cmd.append(f"--taskListId={task['taskListId']}")
    if desc_parts:
        cmd.append(f"--description=" + "\n".join(desc_parts))
    return cmd


def build_event_args(ev: dict, doc_url: str) -> list[str]:
    desc_parts: list[str] = []
    if ev.get("description"):
        desc_parts.append(str(ev["description"]).strip())
    if doc_url and doc_url not in "\n".join(desc_parts):
        desc_parts.append(f"関連議事録：{doc_url}")

    cmd = [
        "calendar",
        "create_event",
        f"--summary={str(ev['summary']).strip()}",
        f"--startTime={str(ev['startTime']).strip()}",
        f"--endTime={str(ev['endTime']).strip()}",
    ]
    if ev.get("location"):
        cmd.append(f"--location={str(ev['location']).strip()}")
    if ev.get("timeZone"):
        cmd.append(f"--timeZone={str(ev['timeZone']).strip()}")
    if ev.get("calendarId"):
        cmd.append(f"--calendarId={str(ev['calendarId']).strip()}")
    if ev.get("allDay"):
        cmd.append("--allDay")
    if ev.get("addGoogleMeetUrl"):
        cmd.append("--addGoogleMeetUrl")
    if desc_parts:
        cmd.append("--description=" + "\n".join(desc_parts))
    return cmd


def main() -> int:
    parser = argparse.ArgumentParser(description="Preview & batch-sync Google Tasks and Calendar events via gwscli")
    parser.add_argument("--plan", default="", help="Path to JSON plan file")
    parser.add_argument("--minutes-md", default="", help="Optional path to Markdown minutes (auto-detects .gdoc.json)")
    parser.add_argument("--timezone", default="Asia/Tokyo", help="Default IANA timezone for tasks with dates")
    parser.add_argument("--apply-tasks", action="store_true", help="Execute gwscli tasks create_task for non-duplicate tasks")
    parser.add_argument("--preflight-only", action="store_true", help="Check gwscli binary, auth status, and optional input paths without plan execution")
    parser.add_argument("--out", default="", help="Optional output JSON report path")
    args = parser.parse_args()

    gws_bin = find_gwscli()
    auth_ready = False
    auth_status_text = "gwscli binary not found"
    if gws_bin:
        rc, out, err = run_gws(gws_bin, ["auth", "status"])
        auth_status_text = out or err
        auth_ready = (rc == 0) and ("No logged in user" not in auth_status_text)

    file_errors: list[str] = []
    if args.minutes_md and not Path(args.minutes_md).exists():
        file_errors.append(f"--minutes-md file not found: {args.minutes_md}")
    if not args.preflight_only:
        if not args.plan:
            file_errors.append("--plan is required unless --preflight-only is set")
        elif not Path(args.plan).exists():
            file_errors.append(f"--plan file not found: {args.plan}")

    if args.preflight_only:
        res = {
            "ok": bool(gws_bin and auth_ready and not file_errors),
            "stage": "preflight",
            "gwscli_binary": gws_bin,
            "authenticated": auth_ready,
            "auth_status": auth_status_text,
            "errors": file_errors,
            "remediation": "" if (gws_bin and auth_ready) else "Run human 2-step OAuth setup in .agents/skills/gwscli/references/gwscli-commands-and-setup.md (never run gwscli auth login from background scripts).",
        }
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["ok"] else 1

    if file_errors:
        res = {"ok": False, "stage": "preflight_file_check", "errors": file_errors}
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1

    plan_path = Path(args.plan).resolve()
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except Exception as exc:
        res = {"ok": False, "stage": "plan_json_parse", "errors": [f"Invalid JSON in {plan_path}: {exc}"]}
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1

    validation_errors = validate_plan(plan)
    if validation_errors:
        res = {"ok": False, "stage": "validation", "errors": validation_errors}
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1

    if args.apply_tasks and (not gws_bin or not auth_ready):
        res = {
            "ok": False,
            "stage": "auth_preflight",
            "gwscli_binary": gws_bin,
            "authenticated": auth_ready,
            "auth_status": auth_status_text,
            "remediation": "gwscli is not authenticated. Guide the user through .agents/skills/gwscli/references/gwscli-commands-and-setup.md §3.",
        }
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 2

    doc_url = resolve_doc_url(plan, args.minutes_md)
    meeting_label = str(plan.get("meeting_title", "")).strip()

    existing_task_titles: set[str] = set()
    if gws_bin and auth_ready:
        rc, out, _ = run_gws(gws_bin, ["tasks", "list_tasks"])
        if rc == 0 and out:
            try:
                parsed_tasks = json.loads(out)
                for item in parsed_tasks.get("tasks", []):
                    t_title = str(item.get("title", "")).strip()
                    if t_title and not item.get("completed") and not item.get("deleted"):
                        existing_task_titles.add(t_title)
            except Exception:
                pass

    task_reports: list[dict] = []
    for t in plan.get("tasks", []):
        cmd_args = build_task_args(t, doc_url, args.timezone, meeting_label)
        resolved_title = next((a.split("=", 1)[1] for a in cmd_args if a.startswith("--title=")), "")
        is_dup = resolved_title in existing_task_titles
        entry: dict = {
            "title": resolved_title,
            "deadlineDate": t.get("deadlineDate", ""),
            "scheduledDate": t.get("scheduledDate", ""),
            "duplicate_open_task": is_dup,
            "status": "skipped_duplicate" if is_dup else "planned",
        }
        if args.apply_tasks and not is_dup:
            if not gws_bin or not auth_ready:
                entry["status"] = "blocked_unauthenticated"
            else:
                rc, out, err = run_gws(gws_bin, cmd_args)
                if rc == 0:
                    entry["status"] = "created"
                    try:
                        created_obj = json.loads(out)
                        entry["task_id"] = created_obj.get("id", "")
                        entry["link"] = created_obj.get("link", "")
                    except Exception:
                        entry["raw_output"] = out
                else:
                    entry["status"] = "error"
                    entry["error"] = err or out
        task_reports.append(entry)

    event_reports: list[dict] = []
    for ev in plan.get("events", []):
        cmd_args = build_event_args(ev, doc_url)
        overlaps: list[dict] = []
        if gws_bin and auth_ready:
            rc, out, _ = run_gws(
                gws_bin,
                [
                    "calendar",
                    "list_events",
                    f"--startTime={ev['startTime']}",
                    f"--endTime={ev['endTime']}",
                ],
            )
            if rc == 0 and out:
                try:
                    ev_data = json.loads(out)
                    for item in ev_data.get("events", []):
                        if item.get("status") != "cancelled":
                            overlaps.append({
                                "summary": item.get("summary", "(予定あり)"),
                                "start": item.get("start", {}),
                                "end": item.get("end", {}),
                            })
                except Exception:
                    pass
        ps_cmd = "gwscli " + " ".join(
            (a.split("=", 1)[0] + "=" + ps_quote(a.split("=", 1)[1])) if "=" in a else a
            for a in cmd_args
        )
        event_reports.append({
            "summary": ev["summary"],
            "startTime": ev["startTime"],
            "endTime": ev["endTime"],
            "location": ev.get("location", ""),
            "overlapping_events": overlaps,
            "powershell_command": ps_cmd,
        })

    report = {
        "ok": True,
        "gwscli_binary": gws_bin,
        "authenticated": auth_ready,
        "auth_status": auth_status_text,
        "resolved_doc_url": doc_url,
        "tasks": task_reports,
        "events": event_reports,
    }
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(payload + "\n", encoding="utf-8", newline="\n")
    print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
