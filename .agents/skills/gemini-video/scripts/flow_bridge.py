#!/usr/bin/env python3
"""
Cross-platform Google Flow x Gemini API 3-Layer Hybrid Bridge (Windows & macOS)
===============================================================================
Bridges:
- Layer 1 (Planner & API Assets): Gemini 4 storyboard + Nano Banana keyframes + 3.8 TTS + Lyria BGM
- Layer 2 (Browser Subagent / Flow Web Studio): Structured brief & session state for `flow.google.com`
- Layer 3 (Python Factory): Smart clip ingestion (Downloads/Inbox), FFmpeg normalization, MA & QA audit

Supports Windows 10/11 (PowerShell, Known Folder Downloads, LocalAppData Chrome) and
macOS (Apple Silicon/Intel, Homebrew paths, Application Support Chrome, TCC EPERM diagnostics).
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import sys
import time
from typing import Any

from media_ops import prep_video, probe_media

FLOW_URL = "https://labs.google/fx/tools/flow"
FLOW_STUDIO_URL = "https://flow.google.com/"
TEMP_DOWNLOAD_SUFFIXES = (".crdownload", ".part", ".download", ".tmp", ".opdownload")
VIDEO_EXTENSIONS = (".mp4", ".mov", ".webm", ".m4v")


def get_platform_id() -> str:
    if sys.platform == "win32":
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"


def resolve_downloads_dir(custom_dir: str | Path | None = None) -> Path:
    """Resolves the user's Downloads directory across Windows (including redirected Known Folders) and macOS."""
    if custom_dir:
        return Path(custom_dir).expanduser().resolve()
    env_override = os.environ.get("FLOW_DOWNLOADS_DIR")
    if env_override:
        return Path(env_override).expanduser().resolve()

    if sys.platform == "win32":
        try:
            import winreg  # type: ignore[import-not-found]

            sub_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            downloads_guid = "{374DE290-123F-4565-9164-39C4925E467B}"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub_key) as key:
                val, _ = winreg.QueryValueEx(key, downloads_guid)
                if val:
                    expanded = os.path.expandvars(str(val))
                    cand = Path(expanded).expanduser()
                    if cand.exists():
                        return cand.resolve()
        except Exception:
            pass

    xdg = os.environ.get("XDG_DOWNLOAD_DIR")
    if xdg:
        cand = Path(os.path.expandvars(xdg)).expanduser()
        if cand.exists():
            return cand.resolve()

    return (Path.home() / "Downloads").resolve()


def find_chrome_executable() -> str | None:
    """Locates Google Chrome binary across macOS, Windows, and Linux."""
    candidates: list[Path] = []
    if sys.platform == "darwin":
        candidates.extend(
            [
                Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                Path("/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary"),
            ]
        )
    elif sys.platform == "win32":
        for env_key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env_key)
            if base:
                candidates.append(Path(base) / "Google/Chrome/Application/chrome.exe")
    else:
        for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
            found = shutil.which(name)
            if found:
                return found

    for c in candidates:
        if c.exists():
            return str(c)

    for name in ("google-chrome", "chrome", "Google Chrome"):
        found = shutil.which(name)
        if found:
            return found
    return None


def default_devtools_port_candidates() -> list[Path]:
    """Returns candidate paths for Chrome's DevToolsActivePort file on the current OS."""
    home = Path.home()
    if sys.platform == "darwin":
        base = home / "Library/Application Support/Google"
        return [
            base / "Chrome/DevToolsActivePort",
            base / "Chrome Canary/DevToolsActivePort",
            base / "Chrome Beta/DevToolsActivePort",
        ]
    if sys.platform == "win32":
        local_app = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData/Local")))
        base = local_app / "Google"
        return [
            base / "Chrome/User Data/DevToolsActivePort",
            base / "Chrome SxS/User Data/DevToolsActivePort",
            base / "Chrome Beta/User Data/DevToolsActivePort",
        ]
    cfg = Path(os.environ.get("XDG_CONFIG_HOME", str(home / ".config")))
    return [
        cfg / "google-chrome/DevToolsActivePort",
        cfg / "chromium/DevToolsActivePort",
    ]


def _probe_tcp_port(host: str, port: int, timeout_sec: float = 0.4) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout_sec):
            return True
    except OSError:
        return False


def diagnose_flow_browser(
    port_file: str | Path | None = None,
    check_socket: bool = True,
) -> dict[str, Any]:
    """
    Diagnoses Chrome Remote Debugging readiness for AGY's `browser` subagent across macOS & Windows.
    Detects ENOENT (not enabled), EPERM (macOS TCC privacy block), stale port files, and live CDP ports.
    """
    plat = get_platform_id()
    chrome_bin = find_chrome_executable()
    candidates = [Path(port_file)] if port_file else default_devtools_port_candidates()
    primary = candidates[0]

    report: dict[str, Any] = {
        "platform": plat,
        "chrome_installed": bool(chrome_bin),
        "chrome_executable": chrome_bin,
        "devtools_port_file": str(primary),
        "status": "NOT_ENABLED",
        "ready": False,
        "port": None,
        "ws_endpoint_present": False,
        "remediation": None,
    }

    for cand in candidates:
        try:
            raw = cand.read_text(encoding="utf-8", errors="replace").strip().splitlines()
        except PermissionError as exc:
            report["devtools_port_file"] = str(cand)
            report["status"] = "PERMISSION_BLOCKED"
            report["error"] = f"PermissionError ({exc})"
            if plat == "macos":
                report["remediation"] = (
                    "macOS blocked reading DevToolsActivePort (EPERM). Open System Settings > "
                    "Privacy & Security > Full Disk Access, enable Antigravity (and Terminal if used), then retry."
                )
            else:
                report["remediation"] = (
                    f"Access denied reading {cand}. Check file permissions or run under the same user account as Chrome."
                )
            return report
        except FileNotFoundError:
            continue
        except OSError as exc:
            report["devtools_port_file"] = str(cand)
            report["status"] = "IO_ERROR"
            report["error"] = str(exc)
            return report

        report["devtools_port_file"] = str(cand)
        if not raw or not raw[0].strip().isdigit():
            report["status"] = "INVALID_PORT_FILE"
            report["remediation"] = (
                "DevToolsActivePort is empty or malformed. Restart Chrome and enable remote debugging at "
                "chrome://inspect/#remote-debugging."
            )
            return report

        port = int(raw[0].strip())
        ws_path = raw[1].strip() if len(raw) > 1 else ""
        report["port"] = port
        report["ws_endpoint_present"] = bool(ws_path)

        if check_socket and not _probe_tcp_port("127.0.0.1", port):
            report["status"] = "STALE_PORT_FILE"
            report["remediation"] = (
                f"DevToolsActivePort points to 127.0.0.1:{port}, but Chrome is not listening. "
                "Launch Google Chrome and verify chrome://inspect/#remote-debugging is enabled."
            )
            return report

        report["status"] = "READY"
        report["ready"] = True
        return report

    report["status"] = "NOT_ENABLED"
    report["remediation"] = (
        "DevToolsActivePort not found. Launch Google Chrome, open chrome://inspect/#remote-debugging, "
        "and enable Remote Debugging (also sign in to https://labs.google/fx/tools/flow)."
    )
    return report


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot_directory_videos(directory: Path) -> dict[str, dict[str, int]]:
    """Records existing video files (name -> size & mtime_ns) so pre-existing downloads are never mis-ingested."""
    snap: dict[str, dict[str, int]] = {}
    if not directory.exists():
        return snap
    try:
        for item in directory.iterdir():
            if not item.is_file():
                continue
            if item.suffix.lower() in VIDEO_EXTENSIONS:
                st = item.stat()
                snap[item.name] = {"size_bytes": st.st_size, "mtime_ns": st.st_mtime_ns}
    except OSError:
        pass
    return snap


def find_pending_temp_downloads(directory: Path, since_epoch: float | None = None) -> list[str]:
    """Detects active incomplete browser downloads (.crdownload, .part, etc.)."""
    pending: list[str] = []
    if not directory.exists():
        return pending
    try:
        for item in directory.iterdir():
            if not item.is_file():
                continue
            low = item.name.lower()
            if low.endswith(TEMP_DOWNLOAD_SUFFIXES):
                if since_epoch is None or item.stat().st_mtime >= (since_epoch - 60.0):
                    pending.append(item.name)
    except OSError:
        pass
    return sorted(pending)


def resolve_scene_engine(scene: dict[str, Any], default_engine: str = "hybrid") -> str:
    """
    Determines whether a scene should be generated via Google Flow UI ('flow') or Gemini API ('api').
    Scene-level `engine` ('flow' | 'api') overrides the command-level default.
    """
    explicit = str(scene.get("engine") or "").strip().lower()
    if explicit in ("flow", "api"):
        return explicit
    if scene.get("use_api") is True:
        return "api"
    if scene.get("use_flow") is True:
        return "flow"
    mode = str(default_engine or "hybrid").strip().lower()
    if mode == "api":
        return "api"
    return "flow"


def build_flow_agent_brief(session: dict[str, Any]) -> str:
    """
    Generates a deterministic, copy-ready / subagent-ready Markdown instruction sheet for AGY's `browser` subagent.
    Uses native OS paths so file uploads work seamlessly on both Windows and macOS.
    """
    title = session.get("title") or session.get("project") or "Untitled Flow Project"
    ar = session.get("aspect_ratio", "16:9")
    res = session.get("resolution", "1080p")
    flow_scenes = [s for s in session.get("scenes", []) if s.get("engine") == "flow"]
    pending_scenes = [s for s in flow_scenes if s.get("status") != "ingested"]

    lines: list[str] = [
        f"# Google Flow Browser Subagent Brief: {title}",
        "",
        "## 1. 実行ルール・完了条件（browser サブエージェント用）",
        f"- **対象URL**: `{FLOW_URL}` （`{FLOW_STUDIO_URL}` へリダイレクト）",
        "- **事前ガードレール**:",
        "  1. Google アカウント未ログイン・利用規約同意・CAPTCHA 等が表示された場合は、自力で突破せず即座に一時停止してユーザーへ報告すること。",
        "  2. 指定された生成数（原則 `x1`）を超えて余分なクレジットを消費しないこと。",
        f"- **プロジェクト共通設定**: 生成種別=`動画` / アスペクト比=`{ar}` / 目標解像度=`{res}`",
        f"- **保存先**: ブラウザ既定のダウンロードフォルダ（`{session.get('downloads_dir')}`）へ各シーン順番通りに MP4 をダウンロードすること。",
        "- **完了条件**: 下記すべての対象シーンの動画を順番に生成・ダウンロードし、`.crdownload` 等の未完了ファイルが残っていないことを確認して報告すること。",
        "",
        f"## 2. 生成対象シーン一覧（全 {len(pending_scenes)} カット / Flow担当 {len(flow_scenes)} カット）",
        "",
    ]

    if not pending_scenes:
        lines.append("すべての Flow 担当シーンは回収済み（`ingested`）です。追加のブラウザ生成は不要です。")
        return "\n".join(lines) + "\n"

    for sc in pending_scenes:
        sid = sc["scene_id"]
        dur = sc.get("duration", 8)
        fset = sc.get("flow_settings") or {}
        thinking = fset.get("thinking", "高")
        count = fset.get("count", 1)
        model_fam = fset.get("model_family", "Veo 3.1")
        flow_mode = fset.get("flow_mode") or sc.get("flow_mode") or "text_to_video"
        upscale_4k = bool(fset.get("upscale_4k")) or str(res).lower() == "4k"
        kf_path = sc.get("keyframe_path")
        kf_exists = bool(kf_path and Path(kf_path).exists())
        lf_path = sc.get("last_frame_path")
        lf_exists = bool(lf_path and Path(lf_path).exists())
        ingredients = list(sc.get("ingredient_paths") or [])

        mode_label_map = {
            "text_to_video": "Text-to-Video（テキストから動画）",
            "frames_to_video": "Frames-to-Video（開始・終了フレーム指定）",
            "ingredients_to_video": "Ingredients-to-Video（動画の素材・複数要素統合）",
            "nano_banana_3_canvas": "Nano Banana 3 統合キャンバス編集 ➔ Veo 3.1 動画化",
        }
        mode_label = mode_label_map.get(flow_mode, flow_mode)

        lines.extend(
            [
                f"### Scene {sid:02d}: {sc.get('title_ja') or f'Cut {sid}'} （目標尺: {dur}秒）",
                f"- **設定トリガー**: モード `{mode_label}` / アスペクト比 `{ar}` / モデル `{model_fam}` / 思考レベル `{thinking}` / 生成数 `x{count}`"
                + (" / **4Kアップスケール有効**" if upscale_4k else ""),
            ]
        )
        if ingredients:
            lines.append(f"- **Ingredients-to-Video 参照素材（計 {len(ingredients)} 点）**:")
            for idx_ing, ing_p in enumerate(ingredients, start=1):
                ing_st = "存在確認済" if Path(ing_p).exists() else "予定パス"
                lines.append(f"  {idx_ing}. `{ing_p}` （{ing_st}）")
            lines.append("  - Google Flow の `Ingredients-to-Video`（動画の素材）モードで上記キャラクター・背景・小物画像をすべて投入して一貫性を維持する。")
        if kf_path:
            status_note = "生成済み・添付可" if kf_exists else "予定パス（必要時添付）"
            lines.append(f"- **開始フレーム / 参照キーフレーム（{status_note}）**: `{kf_path}`")
            lines.append("  - 「プロンプト ボックスに素材を追加」から上記画像ファイルを指定して開始フレーム／参照素材にする。")
        if lf_path:
            lf_note = "生成済み・添付可" if lf_exists else "予定パス（必要時添付）"
            lines.append(f"- **終了フレーム（Last Frame / {lf_note}）**: `{lf_path}`")
            lines.append("  - 開始フレームと終了フレームの両方を指定し、Veo 3.1 の滑らかなフレーム間遷移を生成する。")
        if not ingredients and not kf_path and not lf_path:
            lines.append("- **参照素材・フレーム添付**: なし（Text-to-Video）")
        if flow_mode == "nano_banana_3_canvas":
            lines.append(
                "- **Nano Banana 3 キャンバス事前修正**: Flow 内の投げ縄ツール／ブラシまたは部分指定プロンプトで不要オブジェクト削除・パーツ差し替えを確定してから Veo 3.1 動画化を実行する。"
            )
        if upscale_4k:
            lines.append("- **4K書き出し**: クリップ生成後、Flow UI の 4K アップスケーリングを適用してからダウンロードする。")

        lines.extend(
            [
                "- **入力プロンプト**（「何を作成しますか？」欄へそのまま入力）:",
                "```text",
                sc["prompt"].strip(),
                "```",
                f"- **ダウンロード後の期待配置先（Layer 3 自動回収先）**: `{sc['target_clip_path']}`",
                "",
            ]
        )

    py_cmd = "python" if session.get("platform") == "windows" else "python3"
    target_ref = session.get("session_path") or session.get("storyboard_path")
    lines.extend(
        [
            "## 3. ダウンロード完了後の Layer 3 自動回収・仕上げコマンド",
            "```bash",
            f'{py_cmd} "{Path(__file__).resolve().parent / "gemini_video.py"}" flow-ingest "{target_ref}" '
            f'--work-dir "{session.get("draft_dir")}" --from-downloads --compose --audit',
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def resolve_scene_asset_path(
    raw_value: str | None,
    work_dir: Path,
    storyboard_path: Path,
) -> Path | None:
    """Resolves relative `first_frame` / asset paths against `work_dir` or `storyboard_path.parent` before `cwd`."""
    if not raw_value:
        return None
    s = str(raw_value).strip()
    if not s or "files/" in s or s.startswith(("http://", "https://")):
        return None
    p = Path(s).expanduser()
    if p.is_absolute():
        return p.resolve()
    for base in (work_dir, storyboard_path.parent):
        cand = (base / p).resolve()
        if cand.exists():
            return cand
    return (storyboard_path.parent / p).resolve()


def load_flow_session(session_path: Path) -> dict[str, Any]:
    if not session_path.exists():
        raise FileNotFoundError(f"Flow session file not found: {session_path}. Run `flow-prep` first.")
    return json.loads(session_path.read_text(encoding="utf-8"))


def save_flow_session(session_path: Path, session: dict[str, Any]) -> Path:
    session_path.parent.mkdir(parents=True, exist_ok=True)
    session["updated_at"] = datetime.now().isoformat(timespec="seconds")
    session_path.write_text(json.dumps(session, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return session_path


def init_or_update_flow_session(
    board: dict[str, Any],
    storyboard_path: Path,
    work_dir: Path,
    project_name: str,
    genre: str,
    default_engine: str = "hybrid",
    downloads_dir: Path | None = None,
    keyframe_paths: dict[int, Path] | None = None,
    reset_baseline: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Creates or updates `flow_session.json`, `flow_inbox/`, and `flow_agent_brief.md`."""
    dl_dir = resolve_downloads_dir(downloads_dir)
    inbox_dir = work_dir / "flow_inbox"
    session_path = work_dir / "flow_session.json"
    brief_path = work_dir / "flow_agent_brief.md"

    existing: dict[str, Any] = {}
    if session_path.exists():
        try:
            existing = json.loads(session_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    existing_scenes_by_id: dict[int, dict[str, Any]] = {
        int(s["scene_id"]): s for s in existing.get("scenes", []) if "scene_id" in s
    }

    ar = board.get("aspect_ratio", "16:9")
    res = board.get("resolution", "1080p")
    scenes_in = board.get("scenes") or []
    keyframe_paths = keyframe_paths or {}

    scenes_out: list[dict[str, Any]] = []
    for idx, sc in enumerate(scenes_in, start=1):
        sid = int(sc.get("scene_id") or idx)
        eng = resolve_scene_engine(sc, default_engine=default_engine)
        target_clip = work_dir / f"scene_{idx:02d}.mp4"
        raw_clip = work_dir / f"scene_{idx:02d}_flow_raw.mp4"

        kf_candidate = keyframe_paths.get(idx)
        if kf_candidate is None and sc.get("first_frame"):
            kf_candidate = resolve_scene_asset_path(sc["first_frame"], work_dir, storyboard_path)
        elif kf_candidate is None:
            default_kf = work_dir / f"scene_{idx:02d}_keyframe.png"
            if default_kf.exists():
                kf_candidate = default_kf

        lf_candidate = (
            resolve_scene_asset_path(sc.get("last_frame"), work_dir, storyboard_path)
            if sc.get("last_frame")
            else None
        )
        raw_ingredients = sc.get("ingredients") or sc.get("reference_images") or []
        if isinstance(raw_ingredients, str):
            raw_ingredients = [x.strip() for x in raw_ingredients.split(",") if x.strip()]
        ingredient_paths: list[str] = []
        for item_ing in raw_ingredients:
            resolved_ing = resolve_scene_asset_path(str(item_ing), work_dir, storyboard_path)
            if resolved_ing is not None:
                ingredient_paths.append(str(resolved_ing.resolve()))

        prev = existing_scenes_by_id.get(sid, {})
        if target_clip.exists():
            status = "ingested" if eng == "flow" else "ready_api"
        else:
            status = prev.get("status") if prev.get("status") in ("ingested", "ready_api") and Path(prev.get("target_clip_path", "")).exists() else (
                "pending_flow" if eng == "flow" else "pending_api"
            )

        flow_cfg = dict(board.get("flow_settings") or {})
        flow_cfg.update(sc.get("flow_settings") or {})
        flow_cfg.setdefault("thinking", "高")
        flow_cfg.setdefault("count", 1)
        flow_cfg.setdefault("model_family", "Veo 3.1")
        if "flow_mode" not in flow_cfg:
            if ingredient_paths:
                flow_cfg["flow_mode"] = "ingredients_to_video"
            elif kf_candidate and lf_candidate:
                flow_cfg["flow_mode"] = "frames_to_video"
            else:
                flow_cfg["flow_mode"] = "text_to_video"
        if str(res).lower() == "4k":
            flow_cfg.setdefault("upscale_4k", True)

        scenes_out.append(
            {
                "index": idx,
                "scene_id": sid,
                "title_ja": sc.get("title_ja", f"Scene {idx}"),
                "engine": eng,
                "duration": int(sc.get("duration", 8)),
                "prompt": sc["prompt"],
                "keyframe_prompt": sc.get("keyframe_prompt") or sc["prompt"],
                "keyframe_path": str(kf_candidate.resolve()) if kf_candidate else None,
                "last_frame_path": str(lf_candidate.resolve()) if lf_candidate else None,
                "ingredient_paths": ingredient_paths,
                "flow_mode": flow_cfg["flow_mode"],
                "flow_settings": flow_cfg,
                "raw_clip_path": str(raw_clip.resolve()),
                "target_clip_path": str(target_clip.resolve()),
                "status": status,
                "ingested_from": prev.get("ingested_from"),
                "sha256": prev.get("sha256"),
            }
        )

    use_existing_baseline = bool(existing.get("baseline_epoch")) and not reset_baseline
    baseline_epoch = float(existing["baseline_epoch"]) if use_existing_baseline else time.time()
    baseline_files = (
        existing.get("baseline_download_files", {})
        if use_existing_baseline
        else snapshot_directory_videos(dl_dir)
    )

    session: dict[str, Any] = {
        "schema_version": 1,
        "created_at": existing.get("created_at") or datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "platform": get_platform_id(),
        "project": project_name,
        "genre": genre,
        "title": board.get("title", project_name),
        "aspect_ratio": ar,
        "resolution": res,
        "storyboard_path": str(storyboard_path.resolve()),
        "draft_dir": str(work_dir.resolve()),
        "inbox_dir": str(inbox_dir.resolve()),
        "downloads_dir": str(dl_dir),
        "brief_path": str(brief_path.resolve()),
        "session_path": str(session_path.resolve()),
        "baseline_epoch": baseline_epoch,
        "baseline_download_files": baseline_files,
        "ingested_hashes": list(existing.get("ingested_hashes") or []),
        "scenes": scenes_out,
    }

    brief_md = build_flow_agent_brief(session)
    if not dry_run:
        work_dir.mkdir(parents=True, exist_ok=True)
        inbox_dir.mkdir(parents=True, exist_ok=True)
        save_flow_session(session_path, session)
        brief_path.write_text(brief_md, encoding="utf-8")

    return {
        "session": session,
        "brief_markdown": brief_md,
    }


def _extract_scene_number_hint(filename: str, max_scenes: int) -> int | None:
    """
    Matches ONLY explicit scene/cut markers (`scene_02.mp4`, `cut-2.mp4`).
    Never matches generic `clip_1` or leading prompt numbers like `2_hikers_walking.mp4`.
    """
    stem = Path(filename).stem.lower()
    m = re.search(r"(?:^|[_\-\s])(?:scene|cut)[_\-\s]*0*([1-9]\d*)(?:$|[_\-\s])", stem)
    if m:
        num = int(m.group(1))
        if 1 <= num <= max_scenes:
            return num
    return None


def discover_new_download_videos(
    downloads_dir: Path,
    baseline_epoch: float,
    baseline_files: dict[str, dict[str, int]],
    seen_hashes: set[str],
) -> list[Path]:
    """
    Finds newly downloaded video files created/modified after `flow-prep` baseline,
    sorted chronologically and deduplicated by SHA256 within and across batches.
    """
    if not downloads_dir.exists():
        return []
    raw_items: list[tuple[int, str, Path]] = []
    for item in downloads_dir.iterdir():
        if not item.is_file() or item.suffix.lower() not in VIDEO_EXTENSIONS:
            continue
        st = item.stat()
        if st.st_size <= 0:
            continue
        base_entry = baseline_files.get(item.name)
        if base_entry and base_entry.get("size_bytes") == st.st_size and base_entry.get("mtime_ns") == st.st_mtime_ns:
            continue
        if st.st_mtime < (baseline_epoch - 2.0):
            continue
        raw_items.append((st.st_mtime_ns, item.name, item))

    raw_items.sort(key=lambda t: (t[0], t[1]))
    unique_paths: list[Path] = []
    for _, _, item in raw_items:
        fhash = sha256_file(item)
        if fhash in seen_hashes:
            continue
        seen_hashes.add(fhash)
        unique_paths.append(item)
    return unique_paths


def _resolution_box(resolution: str, aspect_ratio: str) -> tuple[int, int]:
    res_map = {
        "360p": (640, 360),
        "720p": (1280, 720),
        "1080p": (1920, 1080),
        "4k": (3840, 2160),
    }
    w, h = res_map.get(str(resolution).lower(), (1920, 1080))
    if aspect_ratio == "9:16":
        return h, w
    return w, h


def ingest_flow_clips(
    session_path: Path,
    explicit_clips: list[str] | None = None,
    inbox_dir: str | Path | None = None,
    from_downloads: bool = False,
    downloads_dir: str | Path | None = None,
    wait_downloads_sec: float = 0.0,
    ignore_temp_downloads: bool = False,
    normalize: bool = True,
    trim_to_duration: bool = False,
    fps: int = 24,
    strip_audio: bool = False,
    move_source: bool = False,
    force_reingest: bool = False,
) -> dict[str, Any]:
    """
    Collects generated Google Flow MP4 clips from explicit paths, `flow_inbox/`, or OS `Downloads/`,
    validates & normalizes them with FFmpeg, and maps them to `scene_XX.mp4`.
    """
    session = load_flow_session(session_path)
    scenes: list[dict[str, Any]] = session.get("scenes", [])
    total_scenes = len(scenes)
    ar = session.get("aspect_ratio", "16:9")
    res = session.get("resolution", "1080p")
    max_w, max_h = _resolution_box(res, ar)

    ingested_hashes: set[str] = set(session.get("ingested_hashes") or [])
    seen_hashes: set[str] = set() if force_reingest else set(ingested_hashes)
    dl_dir = resolve_downloads_dir(downloads_dir or session.get("downloads_dir"))
    ib_dir = Path(inbox_dir).expanduser().resolve() if inbox_dir else Path(session["inbox_dir"])

    pending_temp: list[str] = []
    if from_downloads:
        deadline = time.time() + max(0.0, float(wait_downloads_sec))
        while True:
            pending_temp = find_pending_temp_downloads(dl_dir, since_epoch=float(session.get("baseline_epoch", 0)))
            if not pending_temp or time.time() >= deadline:
                break
            time.sleep(0.25)

    target_flow_scenes = [
        s
        for s in scenes
        if s.get("engine") == "flow"
        and (force_reingest or s.get("status") != "ingested" or not Path(s["target_clip_path"]).exists())
    ]

    # Gather candidate source files in deterministic order with cross-source SHA256 deduplication
    assigned: dict[int, Path] = {}
    unassigned_pool: list[Path] = []

    if explicit_clips:
        for raw_p in explicit_clips:
            p = Path(raw_p).expanduser().resolve()
            if not p.exists():
                raise FileNotFoundError(f"Specified clip not found: {p}")
            h = sha256_file(p)
            if h in seen_hashes:
                continue
            seen_hashes.add(h)
            unassigned_pool.append(p)
    else:
        if ib_dir.exists():
            inbox_vids = sorted(
                [p for p in ib_dir.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS],
                key=lambda p: (p.stat().st_mtime_ns, p.name),
            )
            for p in inbox_vids:
                h = sha256_file(p)
                if h in seen_hashes:
                    continue
                seen_hashes.add(h)
                hint = _extract_scene_number_hint(p.name, total_scenes)
                if hint is not None and any(s["index"] == hint for s in target_flow_scenes) and hint not in assigned:
                    assigned[hint] = p
                else:
                    unassigned_pool.append(p)

        if from_downloads:
            dl_vids = discover_new_download_videos(
                downloads_dir=dl_dir,
                baseline_epoch=float(session.get("baseline_epoch", 0.0)),
                baseline_files=session.get("baseline_download_files") or {},
                seen_hashes=seen_hashes,
            )
            for p in dl_vids:
                hint = _extract_scene_number_hint(p.name, total_scenes)
                if hint is not None and any(s["index"] == hint for s in target_flow_scenes) and hint not in assigned:
                    assigned[hint] = p
                else:
                    unassigned_pool.append(p)

    # Fill remaining target flow scenes sequentially from unassigned_pool
    pool_iter = iter(unassigned_pool)
    for sc in target_flow_scenes:
        idx = int(sc["index"])
        if idx not in assigned:
            nxt = next(pool_iter, None)
            if nxt is not None:
                assigned[idx] = nxt

    ingested_records: list[dict[str, Any]] = []
    unfulfilled_force_scenes: set[int] = set()
    for sc in scenes:
        idx = int(sc["index"])
        target_path = Path(sc["target_clip_path"])
        if idx not in assigned:
            if force_reingest and sc.get("engine") == "flow":
                sc["status"] = "pending_flow"
                unfulfilled_force_scenes.add(int(sc["scene_id"]))
            elif target_path.exists():
                sc["status"] = "ingested" if sc.get("engine") == "flow" else "ready_api"
            continue

        src_file = assigned[idx]
        raw_dst = Path(sc["raw_clip_path"])
        raw_dst.parent.mkdir(parents=True, exist_ok=True)
        file_hash = sha256_file(src_file)

        if src_file.resolve() != raw_dst.resolve():
            if move_source:
                shutil.move(str(src_file), str(raw_dst))
            else:
                shutil.copy2(str(src_file), str(raw_dst))

        if normalize:
            dur_limit = float(sc["duration"]) if trim_to_duration and sc.get("duration") else None
            media_meta = prep_video(
                input_path=raw_dst,
                output_path=target_path,
                start=0.0,
                duration=dur_limit,
                max_width=max_w,
                max_height=max_h,
                fps=fps,
                strip_audio=strip_audio,
            )
        else:
            if raw_dst.resolve() != target_path.resolve():
                shutil.copy2(str(raw_dst), str(target_path))
            media_meta = probe_media(target_path)

        sc["status"] = "ingested"
        sc["ingested_from"] = str(src_file)
        sc["sha256"] = file_hash
        sc["media_info"] = media_meta
        ingested_hashes.add(file_hash)
        ingested_records.append(
            {
                "scene_id": sc["scene_id"],
                "index": idx,
                "source": str(src_file),
                "target_clip_path": str(target_path),
                "duration_sec": media_meta.get("duration_sec"),
                "width": media_meta.get("width"),
                "height": media_meta.get("height"),
            }
        )

    session["ingested_hashes"] = sorted(ingested_hashes)
    save_flow_session(session_path, session)

    # Re-write brief so remaining pending scenes stay accurate
    brief_path = Path(session["brief_path"])
    brief_path.write_text(build_flow_agent_brief(session), encoding="utf-8")

    missing_scenes = [
        {"scene_id": s["scene_id"], "engine": s["engine"], "expected": s["target_clip_path"]}
        for s in scenes
        if not Path(s["target_clip_path"]).exists() or int(s["scene_id"]) in unfulfilled_force_scenes
    ]
    blocked_by_temp = bool(from_downloads and pending_temp and not ignore_temp_downloads)
    ready = (len(missing_scenes) == 0) and (not blocked_by_temp)
    if blocked_by_temp:
        status_label = "PENDING_DOWNLOADS"
    elif ready:
        status_label = "READY_TO_COMPOSE"
    else:
        status_label = "PARTIAL"

    return {
        "status": status_label,
        "ready_to_compose": ready,
        "ingested_count": len(ingested_records),
        "ingested": ingested_records,
        "missing_scenes": missing_scenes,
        "pending_temp_downloads": pending_temp,
        "session_path": str(session_path),
        "brief_path": str(brief_path),
    }


def summarize_flow_status(session_path: Path) -> dict[str, Any]:
    session = load_flow_session(session_path)
    scenes = session.get("scenes", [])
    scene_rows = []
    ready_count = 0
    for s in scenes:
        tpath = Path(s["target_clip_path"])
        exists = tpath.exists()
        if exists:
            ready_count += 1
        scene_rows.append(
            {
                "scene_id": s["scene_id"],
                "title_ja": s.get("title_ja"),
                "engine": s["engine"],
                "clip_exists": exists,
                "status": ("ready" if exists else s.get("status", "pending")),
                "target_clip_path": str(tpath),
                "keyframe_exists": bool(s.get("keyframe_path") and Path(s["keyframe_path"]).exists()),
            }
        )
    work_dir = Path(session["draft_dir"])
    return {
        "project": session.get("project"),
        "genre": session.get("genre"),
        "platform": session.get("platform"),
        "total_scenes": len(scenes),
        "ready_scenes": ready_count,
        "ready_to_compose": ready_count == len(scenes) and len(scenes) > 0,
        "narration_exists": (work_dir / "narration.wav").exists(),
        "bgm_exists": (work_dir / "bgm.mp3").exists(),
        "brief_path": session.get("brief_path"),
        "inbox_dir": session.get("inbox_dir"),
        "downloads_dir": session.get("downloads_dir"),
        "scenes": scene_rows,
    }
