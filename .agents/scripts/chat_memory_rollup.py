#!/usr/bin/env python3
"""
AGY Chat Memory Rollup -> Local Index MD + NotebookLM Memory Bank
- Zero external Python dependencies (Python 3.9+ stdlib only, Win/Mac cross-platform)
- Zero LLM token cost: pure deterministic parsing of local brain/*/transcript.jsonl
- Excludes subagent transcripts and empty handoff-only threads from rollup body
- Enforces Tier-4 quarantine (aligned with memory_ctl.py) and secret redaction
- Weekly (default) or daily rollup, SHA-256 ledger deduplication, safe push gate
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

JST = dt.timezone(dt.timedelta(hours=9))

# Aligned with memory_ctl.py TIER4_BLOCK_PATTERNS
TIER4_BLOCK_PATTERNS = (
    "70_法的責任調査",
    "中田前区長専用",
    "nb-99",
    "quarantine",
    "未提出",
)

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("pem_private_key", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----", re.DOTALL)),
    ("google_oauth_access", re.compile(r"\bya29\.[A-Za-z0-9\-_]{20,}")),
    ("google_oauth_refresh", re.compile(r"\b1//[A-Za-z0-9\-_]{20,}")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z\-_]{25,}")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9\-_]{20,}")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9\-_]{10,}\.[A-Za-z0-9\-_]{10,}\.[A-Za-z0-9\-_]{10,}")),
    ("bearer_token", re.compile(r"(?i)(Bearer\s+)([A-Za-z0-9\-._~+/]{20,}=*)")),
    ("basic_auth", re.compile(r"(?i)(Basic\s+)([A-Za-z0-9+/]{12,}={0,2})")),
    (
        "url_query_secret",
        re.compile(
            r"(?i)([?&](?:api_key|apikey|key|access_token|refresh_token|client_secret|token)=)([^&\s\"'<>]{8,})"
        ),
    ),
    (
        "json_secret_value",
        re.compile(
            r'(?i)("(?:client_secret|refresh_token|access_token|api_key|apikey|password|secret)"\s*:\s*")([^"\r\n]{8,})(")'
        ),
    ),
    (
        "kv_secret_value",
        re.compile(
            r"(?i)(\b(?:client_secret|refresh_token|access_token|api_key|apikey|password|secret)\b\s*[:=]\s*['\"]?)([A-Za-z0-9\-._~+/=!@#\$%\^&\*]{8,})"
        ),
    ),
]

PROJECT_PATH_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("kiribayashi-cc", re.compile(r"kiribayashi|桐林", re.IGNORECASE)),
    ("nobuyukitakahashi-org", re.compile(r"nobuyukitakahashi-org|nobuyukitakahashi\.org", re.IGNORECASE)),
    ("iidajob-com", re.compile(r"iidajob", re.IGNORECASE)),
    ("iiden-co-jp", re.compile(r"iiden", re.IGNORECASE)),
    ("cvn", re.compile(r"[/\\]cvn|cvn[_-]|iich|iinet", re.IGNORECASE)),
    ("pa", re.compile(r"[/\\]antigravity[/\\]pa(?:[/\\]|$)|m365-personal-mcp|JIN_Daily_Briefing", re.IGNORECASE)),
    ("agy-system", re.compile(r"[/\\]\.agents(?:[/\\]|$)|[/\\]\.gemini[/\\]config|memory_ctl\.py|handoff_stop\.js", re.IGNORECASE)),
]

HANDOFF_PROMPT_RE = re.compile(r"前セッション（`?([0-9a-f]{8,})`?）から自動バトンタッチされました")
HANDOFF_REPLY_RE = re.compile(r"自動バトンタッチしました|会話が長期化（\d+\s*steps）したため")
UUID_RE = re.compile(
    r"conversationId[^a-zA-Z0-9]+([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"
)
CONVERSATION_LINK_RE = re.compile(r"conversation://([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})")


def detect_repo_root() -> Path:
    env_repo = os.environ.get("AGY_REPO_ROOT", "").strip()
    if env_repo:
        ep = Path(env_repo).expanduser().resolve()
        if (ep / "AGENTS.md").is_file() and (ep / "00_COO").is_dir():
            return ep
    cand = Path(__file__).resolve().parents[2]
    if (cand / "AGENTS.md").is_file() and (cand / "00_COO").is_dir():
        return cand
    for dc in (
        Path("G:/マイドライブ/git/nobuyukitakahashi"),
        Path("G:/My Drive/git/nobuyukitakahashi"),
        Path.home() / "Library/CloudStorage/GoogleDrive-nobuyukitakahashi@gmail.com/マイドライブ/git/nobuyukitakahashi",
        Path.home() / "git/nobuyukitakahashi",
    ):
        if (dc / "AGENTS.md").is_file() and (dc / "00_COO").is_dir():
            return dc.resolve()
    return cand


def detect_brain_dir() -> Path:
    env_brain = os.environ.get("AGY_BRAIN_DIR", "").strip()
    if env_brain:
        return Path(env_brain).expanduser().resolve()
    return (Path.home() / ".gemini" / "antigravity" / "brain").resolve()


def write_text_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    path.write_text(normalized, encoding="utf-8", newline="\n")


def atomic_write_text_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(normalized, encoding="utf-8", newline="\n")
    os.replace(tmp_path, path)


def redact_secrets(text: str) -> tuple[str, dict[str, int]]:
    counts: dict[str, int] = {}
    out = text
    for label, pat in SECRET_PATTERNS:
        if label in ("bearer_token", "basic_auth", "url_query_secret", "kv_secret_value"):
            def _rep_prefix(m: re.Match[str], lbl: str = label) -> str:
                val = m.group(2)
                if val.startswith("[REDACTED:"):
                    return m.group(0)
                counts[lbl] = counts.get(lbl, 0) + 1
                return f"{m.group(1)}[REDACTED:{lbl}]"
            out = pat.sub(_rep_prefix, out)
        elif label == "json_secret_value":
            def _rep_json(m: re.Match[str], lbl: str = label) -> str:
                val = m.group(2)
                if val.startswith("[REDACTED:"):
                    return m.group(0)
                counts[lbl] = counts.get(lbl, 0) + 1
                return f"{m.group(1)}[REDACTED:{lbl}]{m.group(3)}"
            out = pat.sub(_rep_json, out)
        else:
            def _rep_plain(m: re.Match[str], lbl: str = label) -> str:
                counts[lbl] = counts.get(lbl, 0) + 1
                return f"[REDACTED:{lbl}]"
            out = pat.sub(_rep_plain, out)
    return out, counts


def extract_user_request_text(raw: str) -> str:
    m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw, flags=re.DOTALL)
    text = m.group(1).strip() if m else raw.strip()
    if "<SYSTEM_MESSAGE>" in text and not m:
        text = text.split("<SYSTEM_MESSAGE>", 1)[0].strip()
    # Strip trailing metadata blocks if somehow embedded
    text = re.sub(r"<ADDITIONAL_METADATA>.*?</ADDITIONAL_METADATA>", "", text, flags=re.DOTALL)
    text = re.sub(r"<USER_SETTINGS_CHANGE>.*?</USER_SETTINGS_CHANGE>", "", text, flags=re.DOTALL)
    return text.strip()


def infer_project_tags(
    touched_files: list[str],
    read_files: list[str],
    combined_text: str,
) -> list[str]:
    # Ignore boilerplate global rule/skill reads when scoring agy-system
    filtered_reads = [
        p for p in read_files
        if not re.search(r"global-master-rules|[/\\]skills[/\\].*SKILL\.md$|[/\\]AGENTS\.md$", p, re.IGNORECASE)
    ]
    scores: dict[str, int] = {}
    joined_touched = "\n".join(touched_files)
    joined_reads = "\n".join(filtered_reads)
    for tag, pat in PROJECT_PATH_RULES:
        hits_t = len(pat.findall(joined_touched))
        hits_r = len(pat.findall(joined_reads))
        if tag == "agy-system":
            # Only boost agy-system from touched files or explicit non-boilerplate reads
            score = hits_t * 4 + hits_r * 1
        else:
            score = hits_t * 4 + hits_r * 2
        if score:
            scores[tag] = score
    if not scores:
        for tag, pat in PROJECT_PATH_RULES:
            hits_txt = len(pat.findall(combined_text))
            if hits_txt:
                scores[tag] = scores.get(tag, 0) + hits_txt
    if not scores:
        return ["general"]
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    # Suppress secondary agy-system when another concrete project dominates
    if len(ranked) >= 2 and ranked[0][0] != "agy-system" and ranked[1][0] == "agy-system":
        if not any(PROJECT_PATH_RULES[-1][1].search(p) for p in touched_files):
            return [ranked[0][0]]
    return [k for k, _ in ranked[:2]]


def check_tier4_hit(
    paths: list[str],
    user_texts: list[str],
    reply_texts: list[str],
    tool_arg_blobs: list[str],
) -> list[str]:
    hits: list[str] = []
    haystack = "\n".join([*paths, *user_texts, *reply_texts, *tool_arg_blobs]).lower()
    for pat in TIER4_BLOCK_PATTERNS:
        if pat.lower() in haystack:
            hits.append(pat)
    return hits


def parse_iso_jst(ts: str) -> dt.datetime | None:
    if not ts:
        return None
    try:
        d = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.astimezone(JST)
    except ValueError:
        return None


def compact_text(text: str, max_chars: int) -> str:
    text = re.sub(r"\n{3,}", "\n\n", text.strip())
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip() + f"\n...(以降 {len(text) - max_chars} 文字省略)"


def one_line(text: str, max_chars: int = 72) -> str:
    s = re.sub(r"\s+", " ", text).strip()
    s = s.replace("|", "\\|")
    if len(s) <= max_chars:
        return s
    return s[:max_chars].rstrip() + "…"


def period_key_and_range(d: dt.date, granularity: str) -> tuple[str, dt.date, dt.date]:
    if granularity == "daily":
        return d.isoformat(), d, d
    iso_year, iso_week, iso_weekday = d.isocalendar()
    start = d - dt.timedelta(days=iso_weekday - 1)
    end = start + dt.timedelta(days=6)
    return f"{iso_year}-W{iso_week:02d}", start, end


def collect_subagent_ids(brain_dir: Path) -> tuple[set[str], list[Path]]:
    transcripts = sorted(brain_dir.glob("*/.system_generated/logs/transcript.jsonl"))
    subagent_ids: set[str] = set()
    for tp in transcripts:
        try:
            text = tp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for m in UUID_RE.finditer(text):
            subagent_ids.add(m.group(1))
    return subagent_ids, transcripts


def parse_conversation(
    tp: Path,
    max_user_chars: int,
    max_reply_chars: int,
) -> tuple[dict[str, Any] | None, int]:
    cid = tp.parents[2].name
    if len(cid) < 32:
        return None, 0

    try:
        raw_lines = tp.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None, 1

    parse_errors = 0
    first_dt: dt.datetime | None = None
    last_dt: dt.datetime | None = None
    user_turns: list[dict[str, Any]] = []
    assistant_replies: list[dict[str, Any]] = []
    touched_files: list[str] = []
    read_files: list[str] = []
    tool_arg_blobs: list[str] = []
    raw_user_count = 0
    handoff_from = ""
    handoff_to = ""
    total_steps = 0
    latest_model = ""
    redaction_counts: dict[str, int] = {}

    def _merge_redactions(rc: dict[str, int]) -> None:
        for k, v in rc.items():
            redaction_counts[k] = redaction_counts.get(k, 0) + v

    for raw_line in raw_lines:
        line = raw_line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            parse_errors += 1
            continue
        total_steps += 1
        d = parse_iso_jst(str(obj.get("created_at", "")))
        if d:
            if first_dt is None:
                first_dt = d
            last_dt = d
        stype = str(obj.get("type", ""))
        step_idx = obj.get("step_index", total_steps)

        if stype == "USER_INPUT":
            raw_user_count += 1
            req_txt = extract_user_request_text(str(obj.get("content", "")))
            if not req_txt:
                continue
            mh = HANDOFF_PROMPT_RE.search(req_txt)
            if mh and raw_user_count == 1:
                handoff_from = mh.group(1)[:8]
                # Skip boilerplate handoff instruction prompt
                continue
            cleaned, rc = redact_secrets(req_txt)
            _merge_redactions(rc)
            user_turns.append({
                "step": step_idx,
                "at": d.strftime("%H:%M") if d else "",
                "text": compact_text(cleaned, max_user_chars),
                "raw_text": cleaned,
            })

        elif stype == "PLANNER_RESPONSE":
            mdl = str(obj.get("model", "")).strip()
            if mdl:
                latest_model = mdl
            content = str(obj.get("content", "")).strip()
            if content:
                ml = CONVERSATION_LINK_RE.search(content)
                if ml and HANDOFF_REPLY_RE.search(content):
                    handoff_to = ml.group(1)[:8]
                cleaned, rc = redact_secrets(content)
                _merge_redactions(rc)
                assistant_replies.append({
                    "step": step_idx,
                    "at": d.strftime("%H:%M") if d else "",
                    "text": compact_text(cleaned, max_reply_chars),
                    "raw_text": cleaned,
                })
            for tc in obj.get("tool_calls", []) or []:
                if not isinstance(tc, dict):
                    continue
                tname = str(tc.get("name", ""))
                targs = tc.get("args", {}) or {}
                if not isinstance(targs, dict):
                    continue
                # Inspect ALL tool call arguments for Tier-4 quarantine compliance
                tool_arg_blobs.append(json.dumps(targs, ensure_ascii=False))
                raw_p = str(targs.get("Path", "")).strip().strip('"').replace("\\\\", "\\")
                if not raw_p:
                    continue
                if tname in ("write_file", "edit_file"):
                    if raw_p not in touched_files:
                        touched_files.append(raw_p)
                elif tname == "read_file":
                    if raw_p not in read_files:
                        read_files.append(raw_p)

    if first_dt is None:
        return None, parse_errors

    all_paths = [*touched_files, *read_files]
    user_raw_list = [t["raw_text"] for t in user_turns]
    reply_raw_list = [r["raw_text"] for r in assistant_replies]
    tier4_hits = check_tier4_hit(all_paths, user_raw_list, reply_raw_list, tool_arg_blobs)
    # Note: Do not retain raw_text in returned dict to keep memory tight
    for t in user_turns:
        t.pop("raw_text", None)
    for r in assistant_replies:
        r.pop("raw_text", None)

    tags = infer_project_tags(touched_files, read_files, "\n".join(user_raw_list[:3]))

    # Strip trailing pure-handoff boilerplate reply if there is more than one reply
    meaningful_replies = [
        r for r in assistant_replies
        if not (HANDOFF_REPLY_RE.search(r["text"]) and len(r["text"]) < 300)
    ]

    conv = {
        "cid": cid,
        "short_id": cid[:8],
        "start_dt": first_dt,
        "end_dt": last_dt or first_dt,
        "date": first_dt.date(),
        "total_steps": total_steps,
        "latest_model": latest_model,
        "raw_user_count": raw_user_count,
        "user_turns": user_turns,
        "assistant_replies": meaningful_replies,
        "touched_files": touched_files[:20],
        "read_files": read_files[:10],
        "handoff_from": handoff_from,
        "handoff_to": handoff_to,
        "tags": tags,
        "tier4_hits": tier4_hits,
        "redaction_counts": redaction_counts,
        "is_empty_handoff": len(user_turns) == 0 and bool(handoff_from),
    }
    return conv, parse_errors


def render_conversation_block(c: dict[str, Any]) -> str:
    start_s = c["start_dt"].strftime("%Y-%m-%d %H:%M")
    end_s = c["end_dt"].strftime("%H:%M")
    chain_parts = []
    if c["handoff_from"]:
        chain_parts.append(f"前={c['handoff_from']}")
    if c["handoff_to"]:
        chain_parts.append(f"次={c['handoff_to']}")
    chain_str = " / ".join(chain_parts) if chain_parts else "単独"
    tags_str = ", ".join(c["tags"])

    lines = [
        f"### [{start_s}–{end_s}] `{c['short_id']}` | 案件: `{tags_str}` | 連鎖: {chain_str} | {c['total_steps']} steps",
        f"- conversation_id: `{c['cid']}`",
    ]
    if c["touched_files"]:
        basenames = [Path(p).name for p in c["touched_files"][:10]]
        lines.append(f"- 作成/編集ファイル: {', '.join(f'`{b}`' for b in basenames)}")

    lines.append("")
    lines.append("#### ユーザー依頼")
    for idx, ut in enumerate(c["user_turns"], 1):
        lines.append(f"- **[{idx}] ({ut['at']})** {ut['text']}")

    if c["assistant_replies"]:
        lines.append("")
        lines.append("#### 主要応答（抜粋）")
        # Keep up to 6 key replies (first + last if longer)
        replies = c["assistant_replies"]
        if len(replies) > 6:
            selected = [*replies[:2], None, *replies[-4:]]
        else:
            selected = replies
        for rep in selected:
            if rep is None:
                lines.append(f"- *(中略: {len(replies) - 6} 件の応答)*")
                continue
            lines.append(f"**[{rep['at']} / Step {rep['step']}]**")
            lines.append(rep["text"])
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_period_rollups(
    period_key: str,
    p_start: dt.date,
    p_end: dt.date,
    since_d: dt.date,
    until_d: dt.date,
    granularity: str,
    convs: list[dict[str, Any]],
    max_source_bytes: int,
    today: dt.date,
) -> list[dict[str, Any]]:
    eff_start = max(p_start, since_d)
    eff_end = min(p_end, until_d)
    is_partial = (p_end >= today) or (since_d > p_start) or (until_d < p_end)
    label = "週次" if granularity == "weekly" else "日次"
    all_tags = sorted({t for c in convs for t in c["tags"]})
    date_span = f"{p_start.isoformat()}〜{p_end.isoformat()}" if p_start != p_end else p_start.isoformat()
    covered_span = f"{eff_start.isoformat()}〜{eff_end.isoformat()}" if eff_start != eff_end else eff_start.isoformat()
    status = "partial（未確定/部分抽出）" if is_partial else "final（確定）"

    header_tpl = (
        "---\n"
        f'period: "{period_key}"\n'
        f'granularity: "{granularity}"\n'
        f'date_span: "{date_span}"\n'
        f'covered_span: "{covered_span}"\n'
        f'status: "{status}"\n'
        f'conversation_count: {len(convs)}\n'
        f'tags: [{", ".join(json.dumps(t, ensure_ascii=False) for t in all_tags)}]\n'
        "---\n\n"
        f"# AGY 会話記憶バンク {label}ロールアップ：{period_key}（{covered_span}）{{part_suffix}}\n\n"
        f"- 暦期間: {date_span} ／ 実抽出範囲: {covered_span}\n"
        f"- 収録会話数: {len(convs)} 件（サブエージェント・空ハンドオフ・Tier-4隔離対象を除外済）\n"
        f"- 関連案件タグ: {', '.join(f'`{t}`' for t in all_tags)}\n"
        f"- 区分: {status}\n\n"
        "---\n\n"
    )

    blocks = [render_conversation_block(c) for c in convs]
    chunks: list[list[str]] = []
    cur: list[str] = []
    base_bytes = len(header_tpl.encode("utf-8"))
    cur_bytes = base_bytes

    for blk in blocks:
        b_len = len(blk.encode("utf-8")) + 8
        if cur and cur_bytes + b_len > max_source_bytes:
            chunks.append(cur)
            cur = [blk]
            cur_bytes = base_bytes + b_len
        else:
            cur.append(blk)
            cur_bytes += b_len
    if cur:
        chunks.append(cur)

    outputs: list[dict[str, Any]] = []
    total_parts = len(chunks)
    for idx, ch in enumerate(chunks, 1):
        part_suffix = f" [part {idx}/{total_parts}]" if total_parts > 1 else ""
        fname = f"{period_key}_part{idx}.md" if total_parts > 1 else f"{period_key}.md"
        key_id = f"{period_key}#part{idx}" if total_parts > 1 else period_key
        title = f"[AGY会話記憶 {period_key}]{part_suffix} ({covered_span})"
        body = header_tpl.format(part_suffix=part_suffix) + "\n---\n\n".join(ch).rstrip() + "\n"
        digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
        outputs.append({
            "ledger_key": key_id,
            "period": period_key,
            "part": idx,
            "total_parts": total_parts,
            "filename": fname,
            "title": title,
            "date_span": date_span,
            "covered_span": covered_span,
            "is_partial": is_partial,
            "conversation_count": len(ch),
            "bytes": len(body.encode("utf-8")),
            "sha256": digest,
            "content": body,
        })
    return outputs


def render_index_md(
    granularity: str,
    since_str: str,
    until_str: str,
    included: list[dict[str, Any]],
    empty_handoffs: list[dict[str, Any]],
    tier4_excluded: list[dict[str, Any]],
    subagent_count: int,
) -> str:
    rows = sorted([*included, *empty_handoffs], key=lambda c: c["start_dt"])
    lines = [
        "# 00_Chat_Index — AGY 会話目次・連鎖インデックス",
        "",
        f"- 対象期間 (JST): `{since_str}` 〜 `{until_str}`",
        f"- 粒度: `{granularity}`",
        f"- 本文収録: **{len(included)}** 件 ／ 空ハンドオフ(目次のみ): **{len(empty_handoffs)}** 件 ／ Tier-4隔離除外: **{len(tier4_excluded)}** 件 ／ サブエージェント除外: **{subagent_count}** 件",
        "",
        "| 日時 (JST) | ID | 前→次 | 案件タグ | 種別 | 依頼冒頭 / 備考 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for c in rows:
        ts = c["start_dt"].strftime("%Y-%m-%d %H:%M")
        chain = f"{c['handoff_from'] or '-'}→{c['handoff_to'] or '-'}"
        tags = ",".join(c["tags"])
        if c["is_empty_handoff"]:
            kind = "空引き継ぎ"
            summary = "（引き継ぎ案内のみで終了）"
        else:
            kind = f"収録({len(c['user_turns'])})"
            summary = one_line(c["user_turns"][0]["text"], 64) if c["user_turns"] else "-"
        lines.append(f"| {ts} | `{c['short_id']}` | `{chain}` | `{tags}` | {kind} | {summary} |")

    if tier4_excluded:
        lines.extend([
            "",
            "## Tier-4 隔離除外ログ（本文非収録）",
            "",
            "| 日時 (JST) | ID | 案件タグ | 除外件数（ヒット語数は秘密保護のため件数のみ） |",
            "| :--- | :--- | :--- | :--- |",
        ])
        for c in sorted(tier4_excluded, key=lambda x: x["start_dt"]):
            ts = c["start_dt"].strftime("%Y-%m-%d %H:%M")
            tags = ",".join(c["tags"])
            lines.append(f"| {ts} | `{c['short_id']}` | `{tags}` | {len(c['tier4_hits'])} 語該当 |")

    return "\n".join(lines).rstrip() + "\n"


def push_to_notebook(
    cli_js: Path,
    notebook_id: str,
    title: str,
    file_path: Path,
) -> dict[str, Any]:
    node_bin = shutil.which("node") or "node"
    try:
        proc = subprocess.run(
            [
                node_bin,
                str(cli_js),
                "add-text",
                "--notebook",
                notebook_id,
                "--title",
                title,
                "--file",
                str(file_path),
                "--wait",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
    except subprocess.TimeoutExpired as exc:
        return {
            "ok": False,
            "error": f"timeout_expired after {exc.timeout}s",
        }
    except OSError as exc:
        return {
            "ok": False,
            "error": f"os_error: {exc}",
        }
    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip()[:600],
        "stderr": proc.stderr.strip()[:600],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Roll up AGY transcripts into weekly/daily MD and NotebookLM.")
    parser.add_argument("--granularity", choices=("weekly", "daily"), default="weekly")
    parser.add_argument("--since", default="", help="Start date YYYY-MM-DD (JST)")
    parser.add_argument("--until", default="", help="End date YYYY-MM-DD (JST)")
    parser.add_argument("--output-dir", default="", help="Output directory (defaults to 00_COO/task_logs/sessions/rollups)")
    parser.add_argument("--brain-dir", default="", help="Override brain directory")
    parser.add_argument("--dry-run", action="store_true", help="Generate local rollups/index only; do not push")
    parser.add_argument("--push", action="store_true", help="Push unpushed final rollups to NotebookLM via cli.js")
    parser.add_argument("--notebook", default="", help="Target notebook resource name (notebooks/<id>)")
    parser.add_argument("--allow-partial", action="store_true", help="Allow pushing an incomplete current week/day")
    parser.add_argument("--max-source-bytes", type=int, default=380000)
    parser.add_argument("--max-user-chars", type=int, default=800)
    parser.add_argument("--max-reply-chars", type=int, default=1500)
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on parse or push errors")
    args = parser.parse_args()

    if args.push and not args.notebook.strip():
        print(json.dumps({"ok": False, "error": "--push requires --notebook notebooks/<id>"}, ensure_ascii=False))
        return 2
    if args.push and args.dry_run:
        print(json.dumps({"ok": False, "error": "Specify either --dry-run or --push, not both"}, ensure_ascii=False))
        return 2
    if not args.push and not args.dry_run:
        args.dry_run = True

    repo_root = detect_repo_root()
    brain_dir = Path(args.brain_dir).expanduser().resolve() if args.brain_dir else detect_brain_dir()
    out_dir = (
        Path(args.output_dir).expanduser().resolve()
        if args.output_dir
        else repo_root / "00_COO" / "task_logs" / "sessions" / "rollups"
    )
    today = dt.datetime.now(JST).date()
    since_d = dt.date.fromisoformat(args.since) if args.since else dt.date(2000, 1, 1)
    until_d = dt.date.fromisoformat(args.until) if args.until else (today - dt.timedelta(days=1))

    if not brain_dir.is_dir():
        print(json.dumps({"ok": False, "error": f"Brain directory not found: {brain_dir}"}, ensure_ascii=False))
        return 1

    subagent_ids, all_transcripts = collect_subagent_ids(brain_dir)

    included: list[dict[str, Any]] = []
    empty_handoffs: list[dict[str, Any]] = []
    tier4_excluded: list[dict[str, Any]] = []
    excluded_subagents = 0
    total_parse_errors = 0
    out_of_range_parse_errors = 0
    total_redactions: dict[str, int] = {}

    for tp in all_transcripts:
        cid = tp.parents[2].name
        conv, perrs = parse_conversation(tp, args.max_user_chars, args.max_reply_chars)
        if conv is None:
            out_of_range_parse_errors += perrs
            continue
        if not (since_d <= conv["date"] <= until_d):
            out_of_range_parse_errors += perrs
            continue
        if cid in subagent_ids or conv["raw_user_count"] == 0:
            excluded_subagents += 1
            out_of_range_parse_errors += perrs
            continue
        total_parse_errors += perrs
        for k, v in conv["redaction_counts"].items():
            total_redactions[k] = total_redactions.get(k, 0) + v
        if conv["is_empty_handoff"]:
            empty_handoffs.append(conv)
            continue
        if conv["tier4_hits"]:
            tier4_excluded.append(conv)
            continue
        included.append(conv)

    # Backfill handoff_to via reverse lookup of handoff_from across all non-subagent conversations
    all_nodes = [*included, *empty_handoffs, *tier4_excluded]
    child_by_parent: dict[str, str] = {}
    for c in sorted(all_nodes, key=lambda x: x["start_dt"]):
        if c["handoff_from"] and c["handoff_from"] not in child_by_parent:
            child_by_parent[c["handoff_from"]] = c["short_id"]
    for c in all_nodes:
        if not c["handoff_to"] and c["short_id"] in child_by_parent:
            c["handoff_to"] = child_by_parent[c["short_id"]]

    included.sort(key=lambda c: c["start_dt"])

    # Group by weekly/daily period
    groups: dict[tuple[str, dt.date, dt.date], list[dict[str, Any]]] = {}
    for c in included:
        pkey, pstart, pend = period_key_and_range(c["date"], args.granularity)
        groups.setdefault((pkey, pstart, pend), []).append(c)

    period_dir = out_dir / args.granularity
    period_dir.mkdir(parents=True, exist_ok=True)
    ledger_path = out_dir / "ledger.json"
    ledger: dict[str, Any] = {"entries": {}}
    if ledger_path.exists():
        try:
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            if args.strict:
                print(json.dumps({"ok": False, "error": f"Corrupt ledger.json: {ledger_path}"}, ensure_ascii=False))
                return 1
            ledger = {"entries": {}}
    entries = ledger.setdefault("entries", {})

    cli_js = repo_root / ".agents" / "mcp" / "gemini-notebook-mcp" / "cli.js"
    output_files: list[dict[str, Any]] = []
    push_errors = 0

    for (pkey, pstart, pend), convs in sorted(groups.items()):
        docs = render_period_rollups(
            pkey, pstart, pend, since_d, until_d, args.granularity, convs, args.max_source_bytes, today
        )
        doc_keys = {d["ledger_key"] for d in docs}
        existing_period_keys = {
            k for k in entries.keys()
            if k == pkey or k.startswith(f"{pkey}#part")
        }
        # Detect split-layout change (e.g. single <-> part1/part2) to prevent duplicate pushes
        layout_conflict = bool(existing_period_keys) and (existing_period_keys != doc_keys)

        for doc in docs:
            fpath = period_dir / doc["filename"]
            write_text_lf(fpath, doc["content"])

            ledger_entry = entries.get(doc["ledger_key"])
            already_same = bool(
                not layout_conflict and ledger_entry and ledger_entry.get("sha256") == doc["sha256"]
            )
            conflict_diff = bool(
                layout_conflict or (ledger_entry and ledger_entry.get("sha256") != doc["sha256"])
            )

            info: dict[str, Any] = {
                "ledger_key": doc["ledger_key"],
                "file": str(fpath),
                "title": doc["title"],
                "date_span": doc["date_span"],
                "covered_span": doc["covered_span"],
                "is_partial": doc["is_partial"],
                "conversations": doc["conversation_count"],
                "bytes": doc["bytes"],
                "sha256": doc["sha256"],
                "ledger_status": (
                    "already_pushed_same" if already_same
                    else ("conflict_changed_since_push" if conflict_diff else "unpushed")
                ),
            }

            if args.push:
                if already_same:
                    info["push_result"] = {"skipped": True, "reason": "identical sha256 already in ledger"}
                elif conflict_diff:
                    reason = (
                        "period split layout changed since prior push (no delete/overwrite API)"
                        if layout_conflict
                        else "period already pushed with different sha256 (no delete/overwrite API)"
                    )
                    info["push_result"] = {"skipped": True, "reason": reason}
                    push_errors += 1
                elif doc["is_partial"] and not args.allow_partial:
                    info["push_result"] = {
                        "skipped": True,
                        "reason": "partial/incomplete period blocked (pass --allow-partial to override)",
                    }
                elif not cli_js.is_file():
                    info["push_result"] = {"ok": False, "error": f"Missing CLI bridge: {cli_js}"}
                    push_errors += 1
                else:
                    res = push_to_notebook(cli_js, args.notebook.strip(), doc["title"], fpath)
                    info["push_result"] = res
                    if res.get("ok"):
                        entries[doc["ledger_key"]] = {
                            "title": doc["title"],
                            "file": str(fpath.relative_to(out_dir)).replace("\\", "/"),
                            "notebook_id": args.notebook.strip(),
                            "sha256": doc["sha256"],
                            "is_partial": doc["is_partial"],
                            "covered_span": doc["covered_span"],
                            "pushed_at": dt.datetime.now(JST).isoformat(timespec="seconds"),
                        }
                        # Persist immediately per successful push to prevent duplicate uploads on later failure
                        atomic_write_text_lf(ledger_path, json.dumps(ledger, ensure_ascii=False, indent=2) + "\n")
                    else:
                        push_errors += 1
            output_files.append(info)

    index_md = render_index_md(
        args.granularity,
        since_d.isoformat(),
        until_d.isoformat(),
        included,
        empty_handoffs,
        tier4_excluded,
        excluded_subagents,
    )
    index_path = out_dir / "00_Chat_Index.md"
    write_text_lf(index_path, index_md)

    report = {
        "ok": (push_errors == 0) and (not args.strict or total_parse_errors == 0),
        "mode": "push" if args.push else "dry-run",
        "granularity": args.granularity,
        "since": since_d.isoformat(),
        "until": until_d.isoformat(),
        "brain_dir": str(brain_dir),
        "output_dir": str(out_dir),
        "index_file": str(index_path),
        "ledger_file": str(ledger_path),
        "total_transcripts_scanned": len(all_transcripts),
        "root_conversations_included": len(included),
        "excluded_subagents": excluded_subagents,
        "excluded_empty_handoffs": len(empty_handoffs),
        "excluded_tier4": len(tier4_excluded),
        "excluded_tier4_ids": [c["short_id"] for c in tier4_excluded],
        "redacted_secrets_total": sum(total_redactions.values()),
        "redacted_secrets_by_type": total_redactions,
        "parse_errors": total_parse_errors,
        "out_of_range_parse_errors": out_of_range_parse_errors,
        "push_errors": push_errors,
        "output_files": output_files,
    }
    report_path = out_dir / "last_run_report.json"
    write_text_lf(report_path, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
