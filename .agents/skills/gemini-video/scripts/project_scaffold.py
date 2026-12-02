#!/usr/bin/env python3
"""
Organization integration helpers for nobuyukitakahashi (02_Creative_Dept / 07_QA_Dept / 04_Delivery_Dept).
Manages project workspace scaffolding, interaction history manifests, and QA hooks.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

VALID_VIDEO_GENRES = ("davinci", "premiere", "aftereffects", "blender", "moho")


def find_repo_root(start: Path | None = None) -> Path | None:
    candidates = []
    if start:
        candidates.append(start.resolve())
    candidates.append(Path.cwd().resolve())
    candidates.append(Path(__file__).resolve())

    for base in candidates:
        cur = base if base.is_dir() else base.parent
        for _ in range(10):
            if (cur / "02_Creative_Dept").is_dir() and (cur / "04_Delivery_Dept").is_dir():
                return cur
            if cur.parent == cur:
                break
            cur = cur.parent
    return None


def safe_slug(text: str, max_len: int = 48) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|]+", "_", text.strip())
    cleaned = re.sub(r"\s+", "_", cleaned)
    cleaned = cleaned.strip("._")
    return cleaned[:max_len] or "untitled"


def resolve_project_dirs(
    project: str,
    genre: str = "davinci",
    repo_root: Path | None = None,
    create_dir: bool = True,
) -> dict[str, Path]:
    if genre not in VALID_VIDEO_GENRES:
        raise ValueError(f"Unsupported video genre '{genre}'. Choose from: {', '.join(VALID_VIDEO_GENRES)}")
    root = repo_root or find_repo_root()
    if root is None:
        base = Path.cwd() / "gemini_video_projects" / safe_slug(project)
        draft_dir = base / "drafts"
        delivery_dir = base / "outputs"
    else:
        slug = safe_slug(project, max_len=80)
        draft_dir = root / "02_Creative_Dept" / genre / "drafts" / slug
        delivery_dir = root / "04_Delivery_Dept" / "outputs" / genre / slug

    if create_dir:
        draft_dir.mkdir(parents=True, exist_ok=True)
    return {
        "repo_root": root or Path.cwd(),
        "draft_dir": draft_dir,
        "delivery_dir": delivery_dir,
        "manifest_path": draft_dir / "manifest.json",
    }


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    if manifest_path.exists():
        try:
            return json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "schema_version": 1,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "records": [],
    }


def append_manifest_record(manifest_path: Path, record: dict[str, Any]) -> Path:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    data = load_manifest(manifest_path)
    entry = dict(record)
    entry.setdefault("timestamp", datetime.now().isoformat(timespec="seconds"))
    data["records"].append(entry)
    data["updated_at"] = datetime.now().isoformat(timespec="seconds")
    manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest_path


def run_qa_verify_media(video_path: Path, repo_root: Path | None = None, loudness: bool = True) -> dict[str, Any]:
    root = repo_root or find_repo_root()
    if root:
        script = root / "07_QA_Dept" / "scripts" / "verify_media.py"
        if script.exists():
            cmd = [sys.executable, str(script), str(video_path)]
            if loudness:
                cmd.append("--loudness")
            proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if proc.returncode == 0 and proc.stdout.strip():
                try:
                    parsed = json.loads(proc.stdout)
                    return {"source": "07_QA_Dept/scripts/verify_media.py", "data": parsed}
                except json.JSONDecodeError:
                    return {"source": "07_QA_Dept/scripts/verify_media.py", "raw": proc.stdout.strip()}
            return {
                "source": "07_QA_Dept/scripts/verify_media.py",
                "error": proc.stderr.strip() or proc.stdout.strip(),
            }
    return {"source": "unavailable", "note": "07_QA_Dept/scripts/verify_media.py not found"}
