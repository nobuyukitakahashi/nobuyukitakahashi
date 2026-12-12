#!/usr/bin/env python3
"""
Obsidian x Google Flow Bidirectional Bridge (`obsidian_bridge.py`)
=================================================================
Connects Obsidian Vault brainstorming/pre-production documents with the
`/gemini-video` 3-layer hybrid production pipeline (Gemini API + Google Flow + FFmpeg):

- Cross-platform Obsidian Vault resolution (CLI arg -> OBSIDIAN_VAULT_PATH -> mcp_config.json -> Drive sibling)
- Video Studio Vault scaffolding (`Video_Studio/00_Video_Studio_Dashboard.md`, `Video_Projects.base`, `_templates/`)
- Project scaffolding (`obsidian-init`): Hub note, Proposal, Scenario, Storyboard draft, and JSON Canvas
- Reverse export (`obsidian-export`): Convert `storyboard.json` into editable Obsidian brainstorming notes
- Deterministic compilation (`obsidian-compile`): Parse Obsidian notes -> `02_Creative_Dept/<genre>/drafts/<slug>/storyboard.json`
- Status write-back (`obsidian-sync`): Idempotently sync production status, scene table, audit board embed, and delivery path back to Obsidian

Zero third-party dependencies (standard library only) so it works reliably on Windows & macOS.
"""
from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
from typing import Any

from project_scaffold import VALID_VIDEO_GENRES, find_repo_root, resolve_project_dirs, safe_slug

VIDEO_STUDIO_DIRNAME = "Video_Studio"
PROJECTS_SUBDIR = "Projects"
TEMPLATES_SUBDIR = "_templates"
ASSETS_SUBDIR = "_assets"

SYNC_MARKER_START = "<!-- AGY_PRODUCTION_SYNC_START -->"
SYNC_MARKER_END = "<!-- AGY_PRODUCTION_SYNC_END -->"

VALID_STATUSES = (
    "drafting",
    "storyboard_ready",
    "in_production",
    "qa_review",
    "delivered",
    "archived",
)


# ---------------------------------------------------------------------------
# Cross-platform Obsidian Vault Resolution
# ---------------------------------------------------------------------------


def _extract_vault_from_mcp_config(config_path: Path) -> Path | None:
    if not config_path.is_file():
        return None
    try:
        raw = config_path.read_text(encoding="utf-8").lstrip("\ufeff")
        data = json.loads(raw)
        obs = (data.get("mcpServers") or {}).get("obsidian") or {}
        args = obs.get("args") or []
        for item in reversed(args):
            if not isinstance(item, str) or not item.strip():
                continue
            cand = Path(item).expanduser()
            if cand.is_dir():
                return cand.resolve()
    except Exception:
        return None
    return None


def resolve_obsidian_vault(custom_vault: str | Path | None = None) -> Path | None:
    """
    Resolves the local Obsidian Vault directory across Windows & macOS:
    1. Explicit `custom_vault` argument
    2. `OBSIDIAN_VAULT_PATH` environment variable
    3. `mcpServers.obsidian.args` in `~/.gemini/{config,antigravity,antigravity-obsidian}/mcp_config.json`
    4. `<DriveRoot>/obsidian` sibling of `nobuyukitakahashi` repo
    """
    if custom_vault:
        return Path(custom_vault).expanduser().resolve()

    env_path = os.environ.get("OBSIDIAN_VAULT_PATH", "").strip()
    if env_path:
        return Path(env_path).expanduser().resolve()

    home = Path.home()
    for rel in (
        Path(".gemini") / "config" / "mcp_config.json",
        Path(".gemini") / "antigravity" / "mcp_config.json",
        Path(".gemini") / "antigravity-obsidian" / "mcp_config.json",
    ):
        found = _extract_vault_from_mcp_config(home / rel)
        if found:
            return found

    repo = find_repo_root()
    if repo:
        # e.g. <DriveRoot>/git/nobuyukitakahashi -> <DriveRoot>/obsidian
        for anc in (repo.parent, repo.parent.parent):
            cand = anc / "obsidian"
            if cand.is_dir():
                return cand.resolve()

    return None


def require_obsidian_vault(custom_vault: str | Path | None = None) -> Path:
    vault = resolve_obsidian_vault(custom_vault)
    if vault is None or not vault.exists():
        raise FileNotFoundError(
            "Obsidian Vault directory could not be located. "
            "Pass --vault <path>, set OBSIDIAN_VAULT_PATH, or run /pc-env-sync to configure obsidian MCP."
        )
    return vault


# ---------------------------------------------------------------------------
# Lightweight Zero-Dependency YAML Frontmatter Parser & Serializer
# ---------------------------------------------------------------------------


def _parse_yaml_scalar(raw: str) -> Any:
    s = raw.strip()
    if not s or s in ("null", "Null", "NULL", "~"):
        return None
    if s in ("true", "True", "TRUE"):
        return True
    if s in ("false", "False", "FALSE"):
        return False
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        quote = s[0]
        inner = s[1:-1]
        if quote == '"':
            _unescape_map = {'"': '"', "\\": "\\", "n": "\n", "t": "\t", "r": "\r"}
            inner = re.sub(r'\\(["\\ntr])', lambda m: _unescape_map[m.group(1)], inner)
        else:
            inner = inner.replace("''", "'")
        return inner
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_parse_yaml_scalar(part) for part in inner.split(",")]
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if re.fullmatch(r"-?\d+\.\d+", s):
        return float(s)
    return s


def _format_yaml_scalar(val: Any) -> str:
    if val is None:
        return '""'
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    s = str(val)
    if s == "":
        return '""'
    # Quote dates/identifiers safely if they contain special YAML characters or look ambiguous
    needs_quote = (
        any(ch in s for ch in (":", "#", "[", "]", "{", "}", ",", "&", "*", "!", "|", ">", "'", '"', "%", "@", "`", "\\"))
        or s.strip() != s
        or s.lower() in ("true", "false", "null", "yes", "no", "on", "off")
        or s.startswith("-")
    )
    if needs_quote or "\n" in s or "\r" in s or "\t" in s:
        escaped = (
            s.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\n", "\\n")
            .replace("\r", "\\r")
            .replace("\t", "\\t")
        )
        return f'"{escaped}"'
    return s


def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Splits YAML frontmatter and Markdown body without external libraries."""
    normalized = text.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        return {}, normalized

    lines = normalized.split("\n")
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, normalized

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")

    data: dict[str, Any] = {}
    current_list_key: str | None = None
    for line in fm_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if current_list_key and re.match(r"^\s*-\s+", line):
            item_raw = re.sub(r"^\s*-\s+", "", line, count=1)
            data[current_list_key].append(_parse_yaml_scalar(item_raw))
            continue
        m = re.match(r"^([A-Za-z0-9_\-]+)\s*:\s*(.*)$", line)
        if not m:
            current_list_key = None
            continue
        key, rest = m.group(1), m.group(2).strip()
        if rest == "":
            data[key] = []
            current_list_key = key
        else:
            data[key] = _parse_yaml_scalar(rest)
            current_list_key = None

    return data, body


def dump_frontmatter(data: dict[str, Any], body: str) -> str:
    lines = ["---"]
    for key, val in data.items():
        if isinstance(val, list):
            if not val:
                lines.append(f"{key}: []")
            else:
                lines.append(f"{key}:")
                for item in val:
                    lines.append(f"  - {_format_yaml_scalar(item)}")
        else:
            lines.append(f"{key}: {_format_yaml_scalar(val)}")
    lines.append("---")
    clean_body = body.lstrip("\n")
    return "\n".join(lines) + "\n\n" + clean_body.rstrip() + "\n"


def update_note_frontmatter(note_path: Path, updates: dict[str, Any]) -> dict[str, Any]:
    raw = note_path.read_text(encoding="utf-8") if note_path.exists() else ""
    fm, body = split_frontmatter(raw)
    for k, v in updates.items():
        if v is not None:
            fm[k] = v
    note_path.write_text(dump_frontmatter(fm, body), encoding="utf-8")
    return fm


def replace_marked_section(note_path: Path, new_block: str) -> None:
    """Idempotently replaces content between AGY_PRODUCTION_SYNC_START/END markers."""
    raw = note_path.read_text(encoding="utf-8")
    wrapped = f"{SYNC_MARKER_START}\n{new_block.strip()}\n{SYNC_MARKER_END}"
    pattern = re.compile(
        re.escape(SYNC_MARKER_START) + r"[\s\S]*?" + re.escape(SYNC_MARKER_END),
        re.MULTILINE,
    )
    if pattern.search(raw):
        updated = pattern.sub(lambda _: wrapped, raw, count=1)
    else:
        updated = raw.rstrip() + "\n\n---\n\n" + wrapped + "\n"
    note_path.write_text(updated, encoding="utf-8")


# ---------------------------------------------------------------------------
# Video Studio Vault Scaffolding (Dashboard, Base, Templates)
# ---------------------------------------------------------------------------


def _build_video_projects_base_yaml() -> str:
    return """filters:
  and:
    - file.inFolder("Video_Studio/Projects")
    - 'type == "video_project_hub"'
    - 'file.ext == "md"'
formulas:
  status_badge: 'if(status == "delivered", "✅ 納品済", if(status == "qa_review", "🔍 QA検証中", if(status == "in_production", "🎬 制作中", if(status == "storyboard_ready", "📋 コンテ確定", if(status == "archived", "📦 アーカイブ", "💡 企画・壁打ち中")))))'
  format_spec: 'if(aspect_ratio && resolution, aspect_ratio + " / " + resolution, "")'
  updated_days: 'if(updated, (today() - if(updated.isType("date"), updated, date(updated.toString()))).days.round(0), "")'
properties:
  title:
    displayName: 案件タイトル
  client:
    displayName: クライアント
  genre:
    displayName: ジャンル
  engine:
    displayName: エンジン
  scene_count:
    displayName: カット数
  formula.status_badge:
    displayName: ステータス
  formula.format_spec:
    displayName: 規格
  updated:
    displayName: 更新日
  formula.updated_days:
    displayName: 経過日数
views:
  - type: table
    name: Active Video Projects
    filters:
      and:
        - 'status != "archived"'
    groupBy:
      property: status
      direction: ASC
    order:
      - file.name
      - title
      - client
      - formula.status_badge
      - engine
      - formula.format_spec
      - scene_count
      - updated
    limit: 50
  - type: cards
    name: Project Cards
    filters:
      and:
        - 'status != "archived"'
    order:
      - title
      - formula.status_badge
      - client
      - formula.format_spec
      - engine
      - updated
    limit: 24
  - type: table
    name: Delivered Archive
    filters:
      and:
        - 'status == "delivered"'
    order:
      - file.name
      - title
      - client
      - genre
      - delivery_path
      - updated
    limit: 50
"""


def _build_video_studio_dashboard_md() -> str:
    today_str = datetime.now().strftime("%Y-%m-%d")
    return f"""---
title: "Video Studio — Obsidian × Google Flow Command Hub"
date: {today_str}
type: dashboard
assistant: JIN
tags:
  - video-studio
  - gemini-video
  - google-flow
aliases:
  - "動画制作ハブ"
  - "Video Studio Dashboard"
---

# 🎬 Video Studio — Obsidian × Google Flow 統合制作ハブ

> [!abstract]+ Obsidian 壁打ち ⇄ Google Flow 3層ハイブリッド制作フロー
> 1. **壁打ち（Obsidian 正本）**: `Video_Studio/Projects/<案件名>/` の `01_企画書` ➔ `02_シナリオ案` ➔ `03_コンテ原案` を AGY と対話しながら仕上げる。
> 2. **コンパイル（片方向ハンドオフ）**: コンテ確定後、`gemini_video.py obsidian-compile`（またはチャットで「コンテ確定、制作開始」）で `02_Creative_Dept/<genre>/drafts/<案件>/storyboard.json` を自動生成。
> 3. **ハイブリッド生成（Google Flow + Gemini API）**: `flow-prep` ➔ AGY `browser` サブエージェントで Google Flow 生成 ➔ `flow-ingest --compose --audit`。
> 4. **自動還流 ＆ QA納品**: 制作ステータス・進捗表・`audit_board.png`・最終納品先（`04_Delivery_Dept`）が自動で各案件の `00_プロジェクトハブ.md` に反映されます。

---

## 1. 進行中・全動画案件（Obsidian Base）

![[Video_Studio/Video_Projects.base#Active Video Projects]]

---

## 2. 納品済みアーカイブ

![[Video_Studio/Video_Projects.base#Delivered Archive]]

---

## 3. クイック呼び出しチートシート（AGY チャット / CLI）

> [!tip]- チャットからの指示パターン（クリックで展開）
> - **新規案件を Obsidian で立ち上げて壁打ち開始**:
>   `「〇〇の30秒PR動画」を Obsidian の Video Studio に立ち上げて、企画書から壁打ちして`
> - **AI で初稿コンテを作って Obsidian へ流し込む**:
>   `「〇〇のPR動画」の絵コンテを /gemini-video plan で作って Obsidian にエクスポートして`
> - **壁打ち完了 ➔ Google Flow 制作へ移行**:
>   `Video_Studio/Projects/<案件名> のコンテが確定した。storyboard.json にコンパイルして flow-prep まで進めて`
> - **進捗・納品先を Obsidian に同期**:
>   `この動画案件の最新ステータスと監査ボードを Obsidian に同期して`

- **関連ダッシュボード**: [[JIN_PA/00_JIN_Dashboard|🤖 JIN Command Dashboard へ戻る]]
- **手動作成用テンプレート**:
  - [[Video_Studio/_templates/tpl_01_企画書|企画書テンプレート]]
  - [[Video_Studio/_templates/tpl_02_シナリオ案|シナリオ案テンプレート]]
  - [[Video_Studio/_templates/tpl_03_コンテ原案|コンテ原案テンプレート]]
"""


def _build_template_proposal() -> str:
    return """---
title: "{{title}} — 企画書"
project: "{{project}}"
doc_role: proposal
status: drafting
updated: "{{date}}"
tags:
  - video-studio/proposal
---

# 企画書：{{title}}

## 1. 背景・目的（Why）
- **制作背景**:
- **達成したいゴール / KPI**:

## 2. ターゲット・配信媒体（Who / Where）
- **想定視聴者**:
- **配信先・尺・画面比率**: `16:9` / `1080p` / `30秒`

## 3. コアメッセージ ＆ コンセプト（What）
- **一言コンセプト**:
- **視聴後に残したい印象**:

## 4. トーン＆マナー / ビジュアル方針
- **映像テイスト**:
- **音楽・ナレーションの雰囲気**:
- **参考動画・資料リンク**:

## 5. 制約事項・法務/権利チェック（`06_Legal_Dept` 連携）
- [ ] 第三者商標・著作物の映り込み確認
- [ ] 誇大表現・景表法/薬機法トリガー確認
- [ ] 実在人物・施設撮影の許諾確認

## 6. 壁打ちメモ・意思決定ログ
- {{date}}: 案件立ち上げ
"""


def _build_template_scenario() -> str:
    return """---
title: "{{title}} — シナリオ案"
project: "{{project}}"
doc_role: scenario
status: drafting
narration_voice: Kore
narration_style: "clear, warm, professional Japanese narration"
bgm_prompt: "Warm uplifting acoustic guitar and soft piano corporate background music, instrumental"
updated: "{{date}}"
tags:
  - video-studio/scenario
---

# シナリオ案：{{title}}

## 構成サマリー（起承転結・尺配分）
1. **導入（0–8秒）**: 視線を掴むフック
2. **展開（8–16秒）**: 課題や価値の提示
3. **山場（16–24秒）**: 象徴的なヒーローカット
4. **結び（24–30秒）**: 余韻とロゴ・CTA

## ナレーション原稿
<!-- AGY `obsidian-compile` は以下のコードブロックまたは本文を `narration_script_ja` として自動抽出します -->
```text
ここにナレーション原稿を記入してください。
```

## テロップ・画面文字案
- Cut 01:
- Cut 02:
- Cut 03:

## BGM・SE 演出メモ
- **BGM イメージ**:
- **効果音（SE）メモ**:
"""


def _build_template_storyboard() -> str:
    return """---
title: "{{title}} — コンテ原案"
project: "{{project}}"
doc_role: storyboard
status: drafting
genre: davinci
engine: hybrid
aspect_ratio: "16:9"
resolution: "1080p"
transition: fade
transition_duration: 0.4
narration_voice: Kore
narration_style: "clear, warm, professional Japanese narration"
bgm_prompt: "Warm uplifting acoustic guitar and soft piano corporate background music, instrumental"
updated: "{{date}}"
tags:
  - video-studio/storyboard
---

# コンテ原案：{{title}}

> [!info]+ `obsidian-compile` 記述ルール
> 各カットは `### Cut 01: カット名` 見出しで区切ります。
> - `engine`: `flow`（Google Flow / Veo ヒーローカット） または `api`（Gemini Omni 高速補助カット）
> - `duration`: `3`〜`15`（秒）
> - **英語動画プロンプト**: ` ```prompt ` コードブロック内をそのまま Google Flow / Gemini API へ渡します。
> - **キーフレーム画像プロンプト**: ` ```keyframe ` コードブロック内を最新 Nano Banana（動的解決）へ渡します（省略時は動画プロンプトを流用）。

### Cut 01: オープニング（ヒーローカット）
- engine: flow
- duration: 8
- flow_model: Veo 3.1
- flow_mode: text_to_video
- flow_thinking: 高
- flow_count: 1
- first_frame:
- ingredients:
- visual_ja: 朝の柔らかな光が差し込む象徴的な導入カット。
- narration_ja: （導入ナレーション）

```prompt
Cinematic golden-hour wide shot establishing the main scene, smooth slow drone push-in, 35mm cinema lens, natural volumetric sunlight, filmic color grading
```

```keyframe
Photorealistic wide establishing frame at golden sunrise, crisp detail, natural lighting, 16:9 cinematic composition
```

### Cut 02: 展開カット（API 高速インサート）
- engine: api
- duration: 6
- first_frame:
- visual_ja: 細部や人の動きに寄ったインサートカット。
- narration_ja: （展開ナレーション）

```prompt
Close-up cinematic tracking shot capturing fine motion and authentic texture, shallow depth of field, warm natural daylight
```

```keyframe
Photorealistic close-up frame with shallow depth of field and warm natural light
```

### Cut 03: クライマックス・結び（ヒーローカット）
- engine: flow
- duration: 8
- flow_model: Veo 3.1
- flow_mode: text_to_video
- flow_thinking: 高
- flow_count: 1
- first_frame:
- ingredients:
- visual_ja: 希望と余韻を残すフィナーレカット。
- narration_ja: （結びナレーション）

```prompt
Sweeping uplifting finale shot pulling gently back as warm sunlight illuminates the horizon, serene cinematic mood, 35mm film aesthetic
```

```keyframe
Uplifting sunlit finale frame with clean negative space for closing title card
```
"""


def ensure_video_studio_workspace(vault_path: Path, overwrite: bool = False) -> dict[str, Any]:
    """Ensures `Video_Studio/` Dashboard, Bases DB, Projects dir, and Templates exist in the Obsidian Vault."""
    studio_dir = vault_path / VIDEO_STUDIO_DIRNAME
    projects_dir = studio_dir / PROJECTS_SUBDIR
    templates_dir = studio_dir / TEMPLATES_SUBDIR
    assets_dir = studio_dir / ASSETS_SUBDIR

    for d in (studio_dir, projects_dir, templates_dir, assets_dir):
        d.mkdir(parents=True, exist_ok=True)

    files_to_write: list[tuple[Path, str]] = [
        (studio_dir / "00_Video_Studio_Dashboard.md", _build_video_studio_dashboard_md()),
        (studio_dir / "Video_Projects.base", _build_video_projects_base_yaml()),
        (templates_dir / "tpl_01_企画書.md", _build_template_proposal()),
        (templates_dir / "tpl_02_シナリオ案.md", _build_template_scenario()),
        (templates_dir / "tpl_03_コンテ原案.md", _build_template_storyboard()),
    ]

    created: list[str] = []
    skipped: list[str] = []
    for path, content in files_to_write:
        if path.exists() and not overwrite:
            skipped.append(str(path))
            continue
        path.write_text(content.rstrip() + "\n", encoding="utf-8")
        created.append(str(path))

    return {
        "vault_path": str(vault_path),
        "studio_dir": str(studio_dir),
        "projects_dir": str(projects_dir),
        "templates_dir": str(templates_dir),
        "created": created,
        "skipped": skipped,
    }


# ---------------------------------------------------------------------------
# Project Scaffolding (`obsidian-init`) & Reverse Export (`obsidian-export`)
# ---------------------------------------------------------------------------


def _build_project_canvas(project_rel: str, title: str) -> dict[str, Any]:
    return {
        "nodes": [
            {
                "id": "vs00000000000001",
                "type": "group",
                "x": -40,
                "y": -60,
                "width": 1620,
                "height": 820,
                "label": f"Video Production Board — {title}",
                "color": "5",
            },
            {
                "id": "vs00000000000002",
                "type": "file",
                "x": 0,
                "y": 0,
                "width": 360,
                "height": 700,
                "color": "6",
                "file": f"{project_rel}/00_プロジェクトハブ.md",
            },
            {
                "id": "vs00000000000003",
                "type": "file",
                "x": 400,
                "y": 0,
                "width": 360,
                "height": 330,
                "color": "2",
                "file": f"{project_rel}/01_企画書.md",
            },
            {
                "id": "vs00000000000004",
                "type": "file",
                "x": 400,
                "y": 370,
                "width": 360,
                "height": 330,
                "color": "3",
                "file": f"{project_rel}/02_シナリオ案.md",
            },
            {
                "id": "vs00000000000005",
                "type": "file",
                "x": 800,
                "y": 0,
                "width": 740,
                "height": 700,
                "color": "4",
                "file": f"{project_rel}/03_コンテ原案.md",
            },
        ],
        "edges": [
            {
                "id": "vse0000000000001",
                "fromNode": "vs00000000000002",
                "fromSide": "right",
                "toNode": "vs00000000000003",
                "toSide": "left",
                "toEnd": "arrow",
                "label": "1. 企画壁打ち",
            },
            {
                "id": "vse0000000000002",
                "fromNode": "vs00000000000003",
                "fromSide": "bottom",
                "toNode": "vs00000000000004",
                "toSide": "top",
                "toEnd": "arrow",
                "label": "2. シナリオ化",
            },
            {
                "id": "vse0000000000003",
                "fromNode": "vs00000000000004",
                "fromSide": "right",
                "toNode": "vs00000000000005",
                "toSide": "left",
                "toEnd": "arrow",
                "label": "3. コンテ確定 ➔ Google Flow",
            },
        ],
    }


def _build_hub_note(
    project_slug: str,
    title: str,
    client: str,
    concept_ja: str,
    genre: str,
    engine: str,
    aspect_ratio: str,
    resolution: str,
    scene_count: int,
    project_rel: str,
    status: str = "drafting",
    draft_dir: str = "",
    storyboard_json_path: str = "",
) -> str:
    today_str = datetime.now().strftime("%Y-%m-%d")
    fm = {
        "title": title,
        "project": project_slug,
        "client": client or "社内・自社",
        "type": "video_project_hub",
        "status": status,
        "genre": genre,
        "engine": engine,
        "aspect_ratio": aspect_ratio,
        "resolution": resolution,
        "scene_count": scene_count,
        "created": today_str,
        "updated": today_str,
        "draft_dir": draft_dir,
        "storyboard_json": storyboard_json_path,
        "delivery_path": "",
        "tags": ["video-studio/project", f"genre/{genre}"],
    }
    body = f"""# 🎬 {title}

> [!summary]+ 案件コンセプト
> {concept_ja or "（AGY と壁打ちしながらコンセプトを記入）"}

## 1. ドキュメント一式（Obsidian 正本）
- **01 企画書**: [[{project_rel}/01_企画書|01_企画書]]
- **02 シナリオ案**: [[{project_rel}/02_シナリオ案|02_シナリオ案]]
- **03 コンテ原案**: [[{project_rel}/03_コンテ原案|03_コンテ原案]]
- **ビジュアルボード**: [[{project_rel}/Story_Board.canvas|Story_Board.canvas]]
- **全体ハブ**: [[Video_Studio/00_Video_Studio_Dashboard|🎬 Video Studio Dashboard]]

## 2. 制作チェックリスト
- [ ] `01_企画書.md` の目的・ターゲット・制約事項を確定
- [ ] `02_シナリオ案.md` のナレーション原稿・BGM イメージを確定
- [ ] `03_コンテ原案.md` の各カット（尺・英語プロンプト・`flow`/`api` 割当）を確定
- [ ] `obsidian-compile` で `storyboard.json` へ変換 ➔ `flow-prep` 実行
- [ ] Google Flow（`browser` サブエージェント）で対象カットを生成・回収
- [ ] `flow-ingest --compose --audit` で結合・MA・監査ボード確認
- [ ] `qa-verifier` 独立検収 PASS ➔ `04_Delivery_Dept` 単一正本納品

---

{SYNC_MARKER_START}
## 3. 制作・Google Flow 同期ステータス（AGY 自動更新）
- **状態**: `{status}`（未コンパイル — コンテ確定後に `obsidian-compile` を実行してください）
- **制作フォルダ**: `{draft_dir or "（未生成）"}`
- **storyboard.json**: `{storyboard_json_path or "（未生成）"}`
{SYNC_MARKER_END}
"""
    return dump_frontmatter(fm, body)


def _render_storyboard_markdown_from_board(
    board: dict[str, Any],
    project_slug: str,
    title: str,
    genre: str,
    default_engine: str,
) -> str:
    today_str = datetime.now().strftime("%Y-%m-%d")
    fm = {
        "title": f"{title} — コンテ原案",
        "project": project_slug,
        "doc_role": "storyboard",
        "status": "drafting",
        "genre": genre,
        "engine": default_engine,
        "aspect_ratio": board.get("aspect_ratio", "16:9"),
        "resolution": board.get("resolution", "1080p"),
        "transition": board.get("transition", "fade"),
        "transition_duration": float(board.get("transition_duration", 0.4)),
        "narration_voice": board.get("narration_voice", "Kore"),
        "narration_style": board.get("narration_style", "clear, warm, professional Japanese narration"),
        "bgm_prompt": board.get("bgm_prompt", ""),
        "updated": today_str,
        "tags": ["video-studio/storyboard"],
    }

    lines = [
        f"# コンテ原案：{title}",
        "",
        "> [!info]+ `obsidian-compile` 記述ルール",
        "> 各カットは `### Cut 01: カット名` 見出しで区切ります。",
        "> - `engine`: `flow`（Google Flow / Veo）または `api`（Gemini Omni）",
        "> - `duration`: `3`〜`15`（秒）",
        "> - ` ```prompt ` に動画生成プロンプト、` ```keyframe ` に参照キーフレーム画像プロンプトを記述します。",
        "",
    ]

    scenes = board.get("scenes") or []
    for idx, sc in enumerate(scenes, start=1):
        sid = int(sc.get("scene_id") or idx)
        title_ja = sc.get("title_ja") or f"カット {sid}"
        eng = str(sc.get("engine") or default_engine or "flow").strip().lower()
        if eng not in ("flow", "api"):
            eng = "flow"
        dur = int(sc.get("duration") or 8)
        fset = sc.get("flow_settings") or {}
        flow_model = fset.get("model_family", "Veo 3.1")
        flow_mode = fset.get("flow_mode") or ""
        flow_thinking = fset.get("thinking", "高")
        flow_count = fset.get("count", 1)
        flow_upscale_4k = bool(fset.get("upscale_4k"))
        first_frame = sc.get("first_frame") or ""
        last_frame = sc.get("last_frame") or ""
        ingredients = sc.get("ingredients") or []
        if isinstance(ingredients, list):
            ingredients_str = ", ".join(str(x).strip() for x in ingredients if str(x).strip())
        else:
            ingredients_str = str(ingredients).strip()
        visual_ja = sc.get("visual_ja") or sc.get("description_ja") or ""
        narration_ja = sc.get("narration_ja") or ""
        prompt_text = (sc.get("prompt") or "").strip()
        kf_text = (sc.get("keyframe_prompt") or "").strip()

        lines.append(f"### Cut {sid:02d}: {title_ja}")
        lines.append(f"- engine: {eng}")
        lines.append(f"- duration: {dur}")
        if eng == "flow":
            lines.append(f"- flow_model: {flow_model}")
            if flow_mode:
                lines.append(f"- flow_mode: {flow_mode}")
            lines.append(f"- flow_thinking: {flow_thinking}")
            lines.append(f"- flow_count: {flow_count}")
            if flow_upscale_4k:
                lines.append("- flow_upscale_4k: true")
        if first_frame:
            lines.append(f"- first_frame: {first_frame}")
        else:
            lines.append("- first_frame:")
        if last_frame:
            lines.append(f"- last_frame: {last_frame}")
        if ingredients_str:
            lines.append(f"- ingredients: {ingredients_str}")
        lines.append(f"- visual_ja: {visual_ja}")
        lines.append(f"- narration_ja: {narration_ja}")
        lines.append("")
        lines.append("```prompt")
        lines.append(prompt_text)
        lines.append("```")
        lines.append("")
        if kf_text:
            lines.append("```keyframe")
            lines.append(kf_text)
            lines.append("```")
            lines.append("")

    return dump_frontmatter(fm, "\n".join(lines))


def init_obsidian_project(
    project_name: str,
    title: str | None = None,
    client: str = "",
    concept_ja: str = "",
    genre: str = "davinci",
    engine: str = "hybrid",
    aspect_ratio: str = "16:9",
    resolution: str = "1080p",
    scenes: int = 3,
    vault_path: Path | None = None,
    board: dict[str, Any] | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Creates a complete Obsidian Video Studio project folder ready for brainstorming with AGY."""
    if genre not in VALID_VIDEO_GENRES:
        raise ValueError(f"Unsupported video genre '{genre}'. Choose from: {', '.join(VALID_VIDEO_GENRES)}")

    vault = require_obsidian_vault(vault_path)
    studio_info = ensure_video_studio_workspace(vault, overwrite=False)

    slug = safe_slug(project_name, max_len=80)
    display_title = (title or (board or {}).get("title") or project_name).strip()
    today_str = datetime.now().strftime("%Y-%m-%d")

    project_rel = f"{VIDEO_STUDIO_DIRNAME}/{PROJECTS_SUBDIR}/{slug}"
    proj_dir = vault / VIDEO_STUDIO_DIRNAME / PROJECTS_SUBDIR / slug
    proj_dir.mkdir(parents=True, exist_ok=True)

    # Prepare default or imported board
    if board is None:
        default_scenes = []
        for i in range(1, max(1, int(scenes)) + 1):
            sc_eng = "api" if (engine == "api" or (engine == "hybrid" and i == 2 and scenes >= 3)) else "flow"
            default_scenes.append(
                {
                    "scene_id": i,
                    "title_ja": f"カット {i}（{'API補助' if sc_eng == 'api' else 'Flowヒーロー'}）",
                    "engine": sc_eng,
                    "duration": 8 if sc_eng == "flow" else 6,
                    "visual_ja": f"シーン {i} の映像演出メモ（AGY と壁打ちして具体化）",
                    "narration_ja": "",
                    "prompt": f"Cinematic scene {i} for {display_title}, natural lighting, 35mm film aesthetic",
                    "keyframe_prompt": f"Photorealistic keyframe for scene {i} of {display_title}",
                    "flow_settings": {"model_family": "Veo 3.1", "thinking": "高", "count": 1},
                }
            )
        effective_board: dict[str, Any] = {
            "title": display_title,
            "concept_ja": concept_ja,
            "aspect_ratio": aspect_ratio,
            "resolution": resolution,
            "transition": "fade",
            "transition_duration": 0.4,
            "narration_script_ja": "",
            "narration_voice": "Kore",
            "narration_style": "clear, warm, professional Japanese narration",
            "bgm_prompt": "Warm uplifting acoustic guitar and soft piano corporate background music, instrumental",
            "scenes": default_scenes,
        }
    else:
        effective_board = dict(board)
        aspect_ratio = effective_board.get("aspect_ratio", aspect_ratio)
        resolution = effective_board.get("resolution", resolution)
        concept_ja = concept_ja or effective_board.get("concept_ja", "")

    scene_count = len(effective_board.get("scenes") or [])

    # 00 Hub
    hub_md = _build_hub_note(
        project_slug=slug,
        title=display_title,
        client=client,
        concept_ja=concept_ja,
        genre=genre,
        engine=engine,
        aspect_ratio=aspect_ratio,
        resolution=resolution,
        scene_count=scene_count,
        project_rel=project_rel,
    )

    # 01 Proposal
    prop_md = (
        _build_template_proposal()
        .replace("{{title}}", display_title)
        .replace("{{project}}", slug)
        .replace("{{date}}", today_str)
    )
    if concept_ja:
        prop_md = prop_md.replace("- **一言コンセプト**:", f"- **一言コンセプト**: {concept_ja}")

    # 02 Scenario
    scen_fm = {
        "title": f"{display_title} — シナリオ案",
        "project": slug,
        "doc_role": "scenario",
        "status": "drafting",
        "narration_voice": effective_board.get("narration_voice", "Kore"),
        "narration_style": effective_board.get("narration_style", "clear, warm, professional Japanese narration"),
        "bgm_prompt": effective_board.get("bgm_prompt", ""),
        "updated": today_str,
        "tags": ["video-studio/scenario"],
    }
    narr_text = (effective_board.get("narration_script_ja") or "").strip() or "ここにナレーション原稿を記入してください。"
    scen_body = f"""# シナリオ案：{display_title}

## 構成サマリー（起承転結・尺配分）
{chr(10).join(f"- **Cut {int(s.get('scene_id') or i):02d}（{s.get('duration', 8)}秒）**: {s.get('title_ja') or f'Cut {i}'}" for i, s in enumerate(effective_board.get("scenes") or [], start=1))}

## ナレーション原稿
<!-- `obsidian-compile` は以下のコードブロック内を `narration_script_ja` として自動抽出します -->
```text
{narr_text}
```

## テロップ・画面文字案
{chr(10).join(f"- Cut {int(s.get('scene_id') or i):02d}: " for i, s in enumerate(effective_board.get("scenes") or [], start=1))}

## BGM・SE 演出メモ
- **BGM プロンプト**: `{effective_board.get("bgm_prompt", "")}`
- **効果音（SE）メモ**:
"""
    scen_md = dump_frontmatter(scen_fm, scen_body)

    # 03 Storyboard
    sb_md = _render_storyboard_markdown_from_board(
        board=effective_board,
        project_slug=slug,
        title=display_title,
        genre=genre,
        default_engine=engine,
    )

    # Story_Board.canvas
    canvas_json = json.dumps(_build_project_canvas(project_rel, display_title), ensure_ascii=False, indent=2) + "\n"

    targets: list[tuple[Path, str]] = [
        (proj_dir / "00_プロジェクトハブ.md", hub_md),
        (proj_dir / "01_企画書.md", prop_md),
        (proj_dir / "02_シナリオ案.md", scen_md),
        (proj_dir / "03_コンテ原案.md", sb_md),
        (proj_dir / "Story_Board.canvas", canvas_json),
    ]

    written: list[str] = []
    skipped: list[str] = []
    for p, content in targets:
        if p.exists() and not overwrite:
            skipped.append(str(p))
            continue
        p.write_text(content, encoding="utf-8")
        written.append(str(p))

    return {
        "status": "OBSIDIAN_PROJECT_READY",
        "vault_path": str(vault),
        "studio_setup": studio_info,
        "project": slug,
        "title": display_title,
        "project_rel_dir": project_rel,
        "project_dir": str(proj_dir),
        "hub_note": str(proj_dir / "00_プロジェクトハブ.md"),
        "proposal_note": str(proj_dir / "01_企画書.md"),
        "scenario_note": str(proj_dir / "02_シナリオ案.md"),
        "storyboard_note": str(proj_dir / "03_コンテ原案.md"),
        "canvas_path": str(proj_dir / "Story_Board.canvas"),
        "written": written,
        "skipped": skipped,
    }


# ---------------------------------------------------------------------------
# Deterministic Markdown -> `storyboard.json` Compiler (`obsidian-compile`)
# ---------------------------------------------------------------------------


def _extract_narration_from_scenario(scenario_path: Path) -> tuple[dict[str, Any], str]:
    if not scenario_path.is_file():
        return {}, ""
    fm, body = split_frontmatter(scenario_path.read_text(encoding="utf-8"))
    # Locate `## ナレーション原稿` (or `## Narration`) section
    sec_match = re.search(
        r"^##\s*(?:ナレーション原稿|Narration[^\n]*)\s*\n([\s\S]*?)(?=^##\s|\Z)",
        body,
        re.MULTILINE,
    )
    if not sec_match:
        return fm, ""
    sec_body = sec_match.group(1)
    code_match = re.search(r"```(?:text|txt|narration)?\s*\n([\s\S]*?)```", sec_body)
    if code_match:
        text = code_match.group(1).strip()
    else:
        # Fallback: non-comment non-empty lines
        cleaned = re.sub(r"<!--[\s\S]*?-->", "", sec_body).strip()
        text = cleaned
    if text == "ここにナレーション原稿を記入してください。":
        text = ""
    return fm, text


def _extract_concept_from_proposal(proposal_path: Path) -> str:
    if not proposal_path.is_file():
        return ""
    _, body = split_frontmatter(proposal_path.read_text(encoding="utf-8"))
    m = re.search(r"-\s*\*\*一言コンセプト\*\*\s*:\s*(.+)", body)
    if m:
        return m.group(1).strip()
    return ""


def resolve_obsidian_project_dir(target: str | Path, vault_path: Path | None = None) -> tuple[Path, Path]:
    """
    Resolves `(vault_root, project_dir)` from either:
    - An absolute/relative path to the project directory or one of its notes (`03_コンテ原案.md`, `00_プロジェクトハブ.md`)
    - A Vault-relative path (`Video_Studio/Projects/<slug>`)
    - A bare project slug (`2026-12-06_demo`)
    """
    raw_p = Path(target).expanduser()
    if raw_p.exists():
        resolved = raw_p.resolve()
        proj_dir = resolved.parent if resolved.is_file() else resolved
        # Infer vault root if inside Video_Studio/Projects/<slug>
        vault = resolve_obsidian_vault(vault_path)
        if vault is None:
            for anc in proj_dir.parents:
                if (anc / VIDEO_STUDIO_DIRNAME).is_dir():
                    vault = anc
                    break
        return (vault or proj_dir.parent), proj_dir

    vault = require_obsidian_vault(vault_path)
    candidates = [
        vault / str(target),
        vault / VIDEO_STUDIO_DIRNAME / PROJECTS_SUBDIR / str(target),
        vault / VIDEO_STUDIO_DIRNAME / PROJECTS_SUBDIR / safe_slug(str(target), max_len=80),
    ]
    for cand in candidates:
        if cand.exists():
            resolved = cand.resolve()
            return vault, (resolved.parent if resolved.is_file() else resolved)

    raise FileNotFoundError(
        f"Obsidian video project not found for '{target}' under vault '{vault}'."
    )


def parse_obsidian_storyboard_project(
    target: str | Path,
    vault_path: Path | None = None,
) -> dict[str, Any]:
    """Parses `00_プロジェクトハブ.md`, `01_企画書.md`, `02_シナリオ案.md`, and `03_コンテ原案.md` into a validated storyboard dict."""
    vault, proj_dir = resolve_obsidian_project_dir(target, vault_path=vault_path)
    hub_path = proj_dir / "00_プロジェクトハブ.md"
    proposal_path = proj_dir / "01_企画書.md"
    scenario_path = proj_dir / "02_シナリオ案.md"
    sb_note_path = proj_dir / "03_コンテ原案.md"

    if not sb_note_path.is_file():
        # Allow passing a single custom markdown storyboard file directly
        cand_raw = Path(target).expanduser()
        if cand_raw.is_file():
            sb_note_path = cand_raw.resolve()
        else:
            raise FileNotFoundError(f"Storyboard draft note not found: {sb_note_path}")

    hub_fm = split_frontmatter(hub_path.read_text(encoding="utf-8"))[0] if hub_path.is_file() else {}
    scen_fm, narr_script = _extract_narration_from_scenario(scenario_path)
    concept_ja = _extract_concept_from_proposal(proposal_path)

    sb_fm, sb_body = split_frontmatter(sb_note_path.read_text(encoding="utf-8"))

    # Parse `### Cut 01: Title` or `### Scene 01: Title` blocks
    heading_re = re.compile(r"^###\s+(?:Cut|Scene|カット|シーン)\s*(\d+)\s*[:：\-]?\s*(.*)$", re.MULTILINE | re.IGNORECASE)
    matches = list(heading_re.finditer(sb_body))
    if not matches:
        raise ValueError(
            f"No cut/scene headings found in {sb_note_path}. "
            "Use `### Cut 01: <タイトル>` format for each scene."
        )

    default_engine = str(sb_fm.get("engine") or hub_fm.get("engine") or "hybrid").strip().lower()
    scenes: list[dict[str, Any]] = []
    warnings: list[str] = []

    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sb_body)
        block = sb_body[start:end]

        sid = int(m.group(1))
        title_ja = m.group(2).strip() or f"カット {sid}"

        # Extract bullet key: value pairs before/outside fenced code blocks
        no_code = re.sub(r"```[\s\S]*?```", "", block)
        meta: dict[str, str] = {}
        for line in no_code.splitlines():
            bm = re.match(r"^\s*[-*]\s*([A-Za-z0-9_\-]+)\s*[:：]\s*(.*)$", line)
            if bm:
                meta[bm.group(1).strip().lower()] = bm.group(2).strip()

        # Extract fenced ```prompt and ```keyframe blocks
        prompt_m = re.search(r"```prompt\s*\n([\s\S]*?)```", block, re.IGNORECASE)
        kf_m = re.search(r"```keyframe\s*\n([\s\S]*?)```", block, re.IGNORECASE)
        prompt_text = prompt_m.group(1).strip() if prompt_m else meta.get("prompt", "").strip()
        kf_text = kf_m.group(1).strip() if kf_m else meta.get("keyframe_prompt", "").strip()

        if not prompt_text:
            raise ValueError(f"Cut {sid:02d} ({title_ja}) is missing a ```prompt code block in {sb_note_path.name}.")

        sc_engine = (meta.get("engine") or ("api" if default_engine == "api" else "flow")).strip().lower()
        if sc_engine not in ("flow", "api"):
            raise ValueError(f"Cut {sid:02d} has invalid engine '{sc_engine}'. Must be 'flow' or 'api'.")

        raw_dur = meta.get("duration") or "8"
        dur_m = re.match(r"^(\d+)", raw_dur)
        if not dur_m:
            raise ValueError(f"Cut {sid:02d} has invalid duration '{raw_dur}'. Expected integer seconds (3-15).")
        duration = int(dur_m.group(1))
        if not (3 <= duration <= 15):
            raise ValueError(f"Cut {sid:02d} duration {duration}s is out of supported range (3-15s).")

        scene_obj: dict[str, Any] = {
            "scene_id": sid,
            "title_ja": title_ja,
            "engine": sc_engine,
            "duration": duration,
            "prompt": prompt_text,
        }
        if kf_text:
            scene_obj["keyframe_prompt"] = kf_text
        if meta.get("visual_ja"):
            scene_obj["visual_ja"] = meta["visual_ja"]
        if meta.get("narration_ja"):
            scene_obj["narration_ja"] = meta["narration_ja"]
        if meta.get("first_frame"):
            scene_obj["first_frame"] = meta["first_frame"]
        if meta.get("last_frame"):
            scene_obj["last_frame"] = meta["last_frame"]
        if meta.get("ingredients"):
            ing_list = [x.strip() for x in meta["ingredients"].split(",") if x.strip()]
            if ing_list:
                scene_obj["ingredients"] = ing_list

        if sc_engine == "flow":
            flow_settings: dict[str, Any] = {}
            if meta.get("flow_model"):
                flow_settings["model_family"] = meta["flow_model"]
            if meta.get("flow_mode"):
                flow_settings["flow_mode"] = meta["flow_mode"]
            if meta.get("flow_thinking"):
                flow_settings["thinking"] = meta["flow_thinking"]
            if meta.get("flow_count") and meta["flow_count"].isdigit():
                flow_settings["count"] = int(meta["flow_count"])
            if str(meta.get("flow_upscale_4k") or "").strip().lower() in ("true", "yes", "1"):
                flow_settings["upscale_4k"] = True
            if flow_settings:
                scene_obj["flow_settings"] = flow_settings

        scenes.append(scene_obj)

    # Sort scenes by scene_id and verify uniqueness
    seen_ids: set[int] = set()
    for sc in scenes:
        if sc["scene_id"] in seen_ids:
            raise ValueError(f"Duplicate Cut/Scene number {sc['scene_id']} in {sb_note_path.name}.")
        seen_ids.add(sc["scene_id"])
    scenes.sort(key=lambda s: s["scene_id"])

    # Fallback narration from per-scene narration_ja if scenario note had no full script
    if not narr_script:
        per_scene_narr = [s["narration_ja"] for s in scenes if s.get("narration_ja") and not s["narration_ja"].startswith("（")]
        if per_scene_narr:
            narr_script = "\n".join(per_scene_narr)

    project_slug = safe_slug(
        str(sb_fm.get("project") or hub_fm.get("project") or proj_dir.name),
        max_len=80,
    )
    title = str(hub_fm.get("title") or sb_fm.get("title") or project_slug).replace(" — コンテ原案", "").strip()
    genre = str(sb_fm.get("genre") or hub_fm.get("genre") or "davinci").strip().lower()
    if genre not in VALID_VIDEO_GENRES:
        warnings.append(f"Unknown genre '{genre}' in frontmatter; falling back to 'davinci'.")
        genre = "davinci"

    ar = str(sb_fm.get("aspect_ratio") or hub_fm.get("aspect_ratio") or "16:9").strip()
    if ar not in ("16:9", "9:16"):
        raise ValueError(f"Invalid aspect_ratio '{ar}' in {sb_note_path.name}. Choose '16:9' or '9:16'.")

    res = str(sb_fm.get("resolution") or hub_fm.get("resolution") or "1080p").strip().lower()
    if res not in ("360p", "720p", "1080p", "4k"):
        raise ValueError(f"Invalid resolution '{res}' in {sb_note_path.name}. Choose 360p, 720p, 1080p, or 4k.")

    try:
        project_rel_dir = proj_dir.relative_to(vault).as_posix()
    except ValueError:
        project_rel_dir = proj_dir.name

    board: dict[str, Any] = {
        "title": title,
        "concept_ja": concept_ja,
        "aspect_ratio": ar,
        "resolution": res,
        "transition": str(sb_fm.get("transition") or "fade"),
        "transition_duration": float(sb_fm.get("transition_duration") or 0.4),
        "narration_script_ja": narr_script,
        "narration_voice": str(sb_fm.get("narration_voice") or scen_fm.get("narration_voice") or "Kore"),
        "narration_style": str(
            sb_fm.get("narration_style")
            or scen_fm.get("narration_style")
            or "clear, warm, professional Japanese narration"
        ),
        "bgm_prompt": str(sb_fm.get("bgm_prompt") or scen_fm.get("bgm_prompt") or ""),
        "scenes": scenes,
        "obsidian_source": {
            "vault_path": str(vault),
            "project_slug": project_slug,
            "project_rel_dir": project_rel_dir,
            "project_dir": str(proj_dir),
            "hub_note": str(hub_path) if hub_path.is_file() else "",
            "storyboard_note": str(sb_note_path),
            "compiled_at": datetime.now().isoformat(timespec="seconds"),
        },
    }

    return {
        "vault_path": vault,
        "project_dir": proj_dir,
        "project_slug": project_slug,
        "genre": genre,
        "engine": default_engine,
        "board": board,
        "warnings": warnings,
    }


def compile_obsidian_to_storyboard(
    target: str | Path,
    vault_path: Path | None = None,
    project_override: str | None = None,
    genre_override: str | None = None,
    output_path: str | Path | None = None,
    repo_root: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Compiles Obsidian project notes into `storyboard.json` and updates Obsidian Hub frontmatter."""
    parsed = parse_obsidian_storyboard_project(target, vault_path=vault_path)
    board = parsed["board"]
    project_slug = safe_slug(project_override or parsed["project_slug"], max_len=80)
    genre = (genre_override or parsed["genre"] or "davinci").strip().lower()

    if output_path:
        sb_out = Path(output_path).expanduser().resolve()
        draft_dir = sb_out.parent
        delivery_dir = draft_dir.parent / "outputs" / project_slug
    else:
        dirs = resolve_project_dirs(project_slug, genre=genre, repo_root=repo_root, create_dir=not dry_run)
        draft_dir = dirs["draft_dir"]
        delivery_dir = dirs["delivery_dir"]
        sb_out = draft_dir / "storyboard.json"

    if not dry_run:
        sb_out.parent.mkdir(parents=True, exist_ok=True)
        sb_out.write_text(json.dumps(board, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        # Update Obsidian Hub note metadata to `storyboard_ready`
        hub_note = Path(board["obsidian_source"]["hub_note"]) if board["obsidian_source"].get("hub_note") else None
        if hub_note and hub_note.is_file():
            today_str = datetime.now().strftime("%Y-%m-%d")
            update_note_frontmatter(
                hub_note,
                {
                    "status": "storyboard_ready",
                    "genre": genre,
                    "aspect_ratio": board["aspect_ratio"],
                    "resolution": board["resolution"],
                    "scene_count": len(board["scenes"]),
                    "updated": today_str,
                    "draft_dir": str(draft_dir),
                    "storyboard_json": str(sb_out),
                },
            )
            sync_block = _render_production_sync_block(
                status="storyboard_ready",
                draft_dir=str(draft_dir),
                storyboard_json=str(sb_out),
                board=board,
            )
            replace_marked_section(hub_note, sync_block)

    return {
        "status": "DRY_RUN" if dry_run else "COMPILED",
        "project": project_slug,
        "genre": genre,
        "engine": parsed["engine"],
        "scene_count": len(board["scenes"]),
        "draft_dir": str(draft_dir),
        "delivery_dir": str(delivery_dir),
        "storyboard_path": str(sb_out),
        "obsidian_project_dir": str(parsed["project_dir"]),
        "warnings": parsed["warnings"],
        "board": board,
    }


# ---------------------------------------------------------------------------
# Status Write-Back to Obsidian (`obsidian-sync` + Auto-Hook)
# ---------------------------------------------------------------------------


def _render_production_sync_block(
    status: str,
    draft_dir: str,
    storyboard_json: str,
    board: dict[str, Any] | None = None,
    session: dict[str, Any] | None = None,
    master_video: str | None = None,
    audit_board_embed: str | None = None,
    delivery_path: str | None = None,
    notes: str | None = None,
) -> str:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "## 3. 制作・Google Flow 同期ステータス（AGY 自動更新）",
        f"- **最終同期**: `{now_str}`",
        f"- **ステータス**: `{status}`",
        f"- **制作フォルダ（`02_Creative_Dept`）**: `{draft_dir}`",
        f"- **設計図（`storyboard.json`）**: `{storyboard_json}`",
    ]
    if session and session.get("brief_path"):
        lines.append(f"- **Google Flow 指示書**: `{session['brief_path']}`")
    if master_video:
        lines.append(f"- **結合マスター動画**: `{master_video}`")
    if delivery_path:
        lines.append(f"- **最終納品先（`04_Delivery_Dept`）**: `{delivery_path}`")
    if notes:
        lines.append(f"- **メモ**: {notes}")

    # Scene progress table
    scenes = (session or {}).get("scenes") or (board or {}).get("scenes") or []
    if scenes:
        lines.extend(
            [
                "",
                "### カット別制作ステータス",
                "| Cut | タイトル | エンジン | 尺 | 状態 |",
                "| :---: | :--- | :---: | :---: | :--- |",
            ]
        )
        for idx, sc in enumerate(scenes, start=1):
            sid = int(sc.get("scene_id") or idx)
            tja = str(sc.get("title_ja") or f"Cut {sid}").replace("|", "｜")
            eng = sc.get("engine") or "-"
            dur = f"{sc.get('duration', '-')}s"
            st = sc.get("status") or ("compiled" if status == "storyboard_ready" else "pending")
            lines.append(f"| {sid:02d} | {tja} | `{eng}` | {dur} | `{st}` |")

    if audit_board_embed:
        lines.extend(
            [
                "",
                "### QA 視覚監査ボード（6分割コンタクトシート）",
                f"![[{audit_board_embed}]]",
            ]
        )

    return "\n".join(lines)


def sync_production_to_obsidian(
    board: dict[str, Any] | None = None,
    session: dict[str, Any] | None = None,
    status: str | None = None,
    draft_dir: str | Path | None = None,
    storyboard_path: str | Path | None = None,
    master_video: str | Path | None = None,
    audit_board: str | Path | None = None,
    delivery_path: str | Path | None = None,
    notes: str | None = None,
    vault_path: Path | None = None,
    obsidian_project: str | Path | None = None,
    copy_audit_board: bool = True,
) -> dict[str, Any]:
    """
    Writes production status, scene progress table, audit board embed, and delivery path
    back into the linked Obsidian `00_プロジェクトハブ.md`. Safe no-op if no Obsidian link exists.
    """
    obs_src = (board or {}).get("obsidian_source") or {}
    hub_path: Path | None = None
    vault: Path | None = None
    proj_slug = ""

    if obsidian_project:
        vault, proj_dir = resolve_obsidian_project_dir(obsidian_project, vault_path=vault_path)
        hub_path = proj_dir / "00_プロジェクトハブ.md"
        proj_slug = proj_dir.name
    elif obs_src:
        if vault_path is not None:
            vault = resolve_obsidian_vault(vault_path)
            if vault and obs_src.get("project_rel_dir"):
                cand = vault / obs_src["project_rel_dir"] / "00_プロジェクトハブ.md"
                if cand.is_file():
                    hub_path = cand.resolve()
            if hub_path is None and obs_src.get("hub_note") and Path(obs_src["hub_note"]).is_file():
                hub_path = Path(obs_src["hub_note"]).resolve()
        else:
            if obs_src.get("vault_path") and Path(obs_src["vault_path"]).is_dir():
                vault = Path(obs_src["vault_path"]).resolve()
            else:
                vault = resolve_obsidian_vault(None)
            if obs_src.get("hub_note") and Path(obs_src["hub_note"]).is_file():
                hub_path = Path(obs_src["hub_note"]).resolve()
            elif vault and obs_src.get("project_rel_dir"):
                cand = vault / obs_src["project_rel_dir"] / "00_プロジェクトハブ.md"
                if cand.is_file():
                    hub_path = cand.resolve()
        proj_slug = obs_src.get("project_slug") or (hub_path.parent.name if hub_path else "")

    if not hub_path or not hub_path.is_file():
        return {"status": "SKIPPED", "reason": "no_linked_obsidian_hub"}

    if vault is None:
        vault = resolve_obsidian_vault(vault_path) or hub_path.parent.parent.parent

    # Infer status if omitted
    effective_status = status
    if not effective_status:
        if delivery_path:
            effective_status = "delivered"
        elif master_video:
            effective_status = "qa_review"
        elif session:
            effective_status = "in_production"
        else:
            effective_status = "storyboard_ready"

    if effective_status not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{effective_status}'. Choose from: {', '.join(VALID_STATUSES)}")

    # Copy audit_board.png into Vault `_assets/` so Obsidian can embed it natively
    audit_embed_rel: str | None = None
    copied_audit_path: str | None = None
    if audit_board and copy_audit_board and Path(audit_board).is_file():
        assets_dir = vault / VIDEO_STUDIO_DIRNAME / ASSETS_SUBDIR
        assets_dir.mkdir(parents=True, exist_ok=True)
        dest_name = f"{safe_slug(proj_slug or 'video', 60)}_audit_board.png"
        dest_img = assets_dir / dest_name
        shutil.copy2(Path(audit_board), dest_img)
        copied_audit_path = str(dest_img)
        try:
            audit_embed_rel = dest_img.relative_to(vault).as_posix()
        except ValueError:
            audit_embed_rel = f"{VIDEO_STUDIO_DIRNAME}/{ASSETS_SUBDIR}/{dest_name}"

    today_str = datetime.now().strftime("%Y-%m-%d")
    fm_updates: dict[str, Any] = {
        "status": effective_status,
        "updated": today_str,
    }
    if draft_dir:
        fm_updates["draft_dir"] = str(draft_dir)
    if storyboard_path:
        fm_updates["storyboard_json"] = str(storyboard_path)
    if delivery_path:
        fm_updates["delivery_path"] = str(delivery_path)
    scenes = (session or {}).get("scenes") or (board or {}).get("scenes") or []
    if scenes:
        fm_updates["scene_count"] = len(scenes)

    update_note_frontmatter(hub_path, fm_updates)

    eff_draft = str(draft_dir or (session or {}).get("draft_dir") or "")
    eff_sb = str(storyboard_path or (session or {}).get("storyboard_path") or "")
    sync_block = _render_production_sync_block(
        status=effective_status,
        draft_dir=eff_draft,
        storyboard_json=eff_sb,
        board=board,
        session=session,
        master_video=str(master_video) if master_video else None,
        audit_board_embed=audit_embed_rel,
        delivery_path=str(delivery_path) if delivery_path else None,
        notes=notes,
    )
    replace_marked_section(hub_path, sync_block)

    return {
        "status": "SYNCED",
        "obsidian_status": effective_status,
        "hub_note": str(hub_path),
        "audit_board_copied": copied_audit_path,
        "audit_board_embed": audit_embed_rel,
    }
