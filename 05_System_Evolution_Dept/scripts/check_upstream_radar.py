#!/usr/bin/env python3
"""
05_System_Evolution_Dept: Official Antigravity Upstream Differential Radar
- Fetches https://antigravity.google/llms.txt and https://antigravity.google/docs/changelog.md
- Diffs official doc URLs, product release versions, local agy CLI version,
  built-in skills inventory, and optional model list against upstream_state.json
- Flags Native Supersession candidates (overlap between builtin skills and custom .agents/skills)
- Read-only by default; pass --update-state to persist the new baseline snapshot.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import html
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

LLMS_TXT_URL = "https://antigravity.google/llms.txt"
CHANGELOG_MD_URL = "https://antigravity.google/docs/changelog.md"
GOOGLE_DEV_BLOG_RSS_URL = "https://developers.googleblog.com/rss/"
BLOG_GOOGLE_FEEDS: dict[str, str] = {
    "developers_tools": "https://blog.google/innovation-and-ai/technology/developers-tools/rss/",
    "gemini": "https://blog.google/products/gemini/rss/",
    "google_labs": "https://blog.google/innovation-and-ai/models-and-research/google-labs/rss/",
    "google_deepmind": "https://blog.google/technology/google-deepmind/rss/",
    "deepmind_google": "https://deepmind.google/blog/rss.xml",
    "workspace": "https://blog.google/products/workspace/rss/",
    "ads_commerce": "https://blog.google/products/ads-commerce/rss/",
}
BLOG_GOOGLE_FEED_LIMITS: dict[str, int] = {
    "deepmind_google": 20,
}
GWSCLI_WIN_URL = "https://dl.google.com/workspace-cli/windows/gwscli.exe"
GWSCLI_README_URL = "https://dl.google.com/workspace-cli/README.md"
USER_AGENT = "JIN-System-Evolution-Radar/2.3"

# All keys MUST map strictly to canonical skill directories under .agents/skills/<name>/SKILL.md
BLOG_GOOGLE_SKILL_SIGNALS: dict[str, tuple[re.Pattern[str], ...]] = {
    "coo-orchestrator": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\borchestrator\b",
            r"(?:/|\b)swarm\b",
            r"\bcoding agents?\b",
            r"\bmid-conversation\b",
            r"\binteractions api\b",
            r"\bsystem_input\b",
            r"\bprompt cache\b",
            r"\badded_tools\b",
            r"\bremoved_tools\b",
            r"\bfunction calling\b",
            r"\bsubagents?\b",
        )
    ),
    "system-evolution": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bantigravity\b",
            r"\bagent harness\b",
            r"\blifecycle hooks?\b",
            r"\bpretooluse\b",
            r"\bposttooluse\b",
            r"\bai evaluation\b",
            r"\bplugin marketplace\b",
            r"\bgemini (?:4 )?(?:carbon|neon|hydrogen|helium|argon)\b",
        )
    ),
    "remote-agents": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bremote agents?\b",
            r"\bgoogle ai ultra\b.*\bcoding agents?\b",
        )
    ),
    "design-system": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bnano banana \d(?:\.\d)?\b",
            r"\blayer decomposition\b",
            r"\blayer extraction\b",
            r"\b(?:clean )?vector svg\b",
            r"\bstyle packs?\b",
            r"\bsynthid\b",
        )
    ),
    "photoshop": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bphotoshop\b",
            r"\badobe\b.*\b(?:creative|google|workspace)\b",
            r"\btransparent background\b.*\bupscal",
        )
    ),
    "illustrator": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\billustrator\b",
            r"\bvector svg extraction\b",
        )
    ),
    "gemini-video": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bgoogle flow\b",
            r"\bflow tools\b",
            r"\bveo \d(?:\.\d)?\b",
            r"\bgemini[- ]omni\b",
            r"\bomni 1\.\d\b",
            r"\bingredients[- ]to[- ]video\b",
            r"\bframes[- ]to[- ]video\b",
        )
    ),
    "flow-music": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bflow music\b",
            r"\blyria\b",
            r"\bmusic generation\b",
            r"\bstem separation\b",
        )
    ),
    "audio-meeting-minutes": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bgemini transcribe\b",
            r"\btranscribe (?:live )?\d\b",
            r"\bspeech-to-text\b",
            r"\bbatch transcription\b",
            r"\bmulti-speaker\b",
            r"\bspeaker separation\b",
            r"\bword-level timestamps\b",
            r"\bgemini (?:4 )?live(?: duplex)?(?: \d)?\b",
            r"\btranscription for (?:real-world )?audio\b",
            r"\baudio transcription\b",
        )
    ),
    "gemini-notebook": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bnotebooklm\b",
            r"\baudio overviews?\b",
        )
    ),
    "gwscli": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bworkspace cli\b",
            r"\bgwscli\b",
            r"\bmcp\.googleapis\.com\b",
            r"\bmodel context protocol\b",
            r"\bworkspace mcp\b",
            r"\bapps script\b",
            r"\bgoogle (?:docs|sheets|slides|drive|calendar|tasks) api\b",
        )
    ),
    "ga4": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bgoogle analytics\b.*\b(?:api|ask advisor|mcp|ga4|attribution)\b",
            r"\bask advisor\b.*\bgoogle analytics\b",
        )
    ),
    "google-ads": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bgoogle ads api\b",
            r"\bdemand gen\b",
            r"\byoutube insights\b",
            r"\bperformance max\b.*\b(?:api|features?|updates?|reporting|controls?)\b",
        )
    ),
    "adsense": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\badsense\b",
        )
    ),
    "colab-api-gpu": tuple(
        re.compile(p, re.IGNORECASE)
        for p in (
            r"\bgoogle colab\b",
            r"\bcolab (?:api|enterprise|tpu|gpu)\b",
        )
    ),
}

BLOG_GOOGLE_NOISE_RE = re.compile(
    r"(?:"
    r"\byear in search\b|"
    r"\bdating trends\b|"
    r"\bsearched for love\b|"
    r"\bwedding planning\b|"
    r"\bholiday shopping\b|"
    r"\bgift guide\b|"
    r"\bfarm bureau\b|"
    r"\bfellowship\b|"
    r"\bdemo day\b|"
    r"\bplanet accelerator\b|"
    r"\bcancer research\b|"
    r"\bfilmathon\b|"
    r"\bwomen in film\b|"
    r"\bresidency programs?\b|"
    r"\bmusic sessions? artists\b|"
    r"\bsmall business(?:es)?[,\s]+big results\b|"
    r"\bcustomer stories\b|"
    r"\bhow to spot (?:modern )?(?:advertising )?scams?\b|"
    r"\b\d+\s+of the top\b.*\btrends of 20\d{2}\b|"
    r"\blook back at \d+ of the top\b|"
    r"\bsee what \d+ builders are making\b|"
    r"\bintensive course\b|"
    r"\blisten now\b|"
    r"\bpodcast\b|"
    r"\bexpand(?:s|ing)? to (?:new|more) (?:markets|countries|languages|regions)\b|"
    r"\bpersonal avatars?\b.*\bat no cost\b|"
    r"\bgoogle pics\b|"
    r"\bgenie \d\b|"
    r"\bworld model\b|"
    r"\bconnected apps in gemini\b"
    r")",
    re.IGNORECASE,
)

HARD_RELEASE_OVERRIDE_RE = re.compile(
    r"^(?:introducing|launching|announcing|bringing|new updates to)\b.*"
    r"\b(?:gemini api|interactions api|antigravity|gwscli|mcp|sdk|gemini transcribe|nano banana \d|veo \d|google flow)\b",
    re.IGNORECASE,
)

OFFICIAL_WORKSPACE_PLUGINS = [
    "gdocs",
    "gsheets",
    "gdrive",
    "gslides",
    "gemini-api",
]
SUPERSEDED_BY_GWSCLI_PLUGINS = [
    "gcalendar",
    "gmail",
]

PRODUCT_HEADINGS = [
    "Antigravity App",
    "Antigravity CLI",
    "IDE Extensions",
    "Antigravity SDK",
    "Antigravity IDE",
]

LINK_LINE_RE = re.compile(r"^\s*-\s*\[([^\]]+)\]\((https://antigravity\.google[^)\s]*)\)")
RELEASE_VER_RE = re.compile(r"^###\s+\[([^\]]+)\](?:\([^\)]*\))?", re.MULTILINE)


def _build_ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    cafile = os.environ.get("SSL_CERT_FILE")
    if not cafile:
        try:
            import certifi  # type: ignore[import-not-found]
            cafile = certifi.where()
        except Exception:
            cafile = None
    if cafile and Path(cafile).is_file():
        ctx.load_verify_locations(cafile=cafile)
    return ctx


def _decode_http_bytes(raw: bytes, content_encoding: str = "") -> str:
    """Decode HTTP response bytes, transparently decompressing gzip/deflate payloads."""
    enc = (content_encoding or "").lower()
    data = raw
    if "gzip" in enc or data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    elif "deflate" in enc:
        try:
            data = zlib.decompress(data)
        except zlib.error:
            data = zlib.decompress(data, -zlib.MAX_WBITS)
    return data.decode("utf-8", errors="replace")


def fetch_text(url: str, timeout: int = 15, strict: bool = False) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept-Encoding": "gzip, identity",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_build_ssl_context()) as resp:
            raw = resp.read()
            return _decode_http_bytes(raw, resp.headers.get("Content-Encoding") or "")
    except Exception as urllib_exc:
        if strict:
            raise
        curl_bin = shutil.which("curl")
        if curl_bin:
            proc = subprocess.run(
                [curl_bin, "-fsSL", "--compressed", "--max-time", str(timeout), "-A", USER_AGENT, url],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout + 5,
            )
            if proc.returncode == 0 and proc.stdout:
                return proc.stdout
        raise urllib_exc


def parse_llms_txt(text: str) -> dict[str, str]:
    urls: dict[str, str] = {}
    for line in text.splitlines():
        m = LINK_LINE_RE.match(line)
        if m:
            title, url = m.group(1).strip(), m.group(2).strip()
            urls[url] = title
    return urls


def parse_changelog_latest(text: str) -> dict[str, dict[str, str]]:
    latest: dict[str, dict[str, str]] = {}
    for prod in PRODUCT_HEADINGS:
        marker = f"## {prod}"
        idx = text.find(marker)
        if idx == -1:
            continue
        next_h2 = text.find("\n## ", idx + len(marker))
        section = text[idx:next_h2] if next_h2 != -1 else text[idx : idx + 6000]
        m = RELEASE_VER_RE.search(section)
        if not m:
            continue
        version = m.group(1).strip()
        after = section[m.end() : m.end() + 800]
        lines = [ln.strip() for ln in after.splitlines() if ln.strip() and ln.strip() != "Latest"]
        date_str = lines[0] if lines else ""
        headline = ""
        for ln in lines[1:5]:
            if ln.startswith("### "):
                headline = ln[4:].strip()
                break
        latest[prod] = {
            "version": version,
            "date": date_str,
            "headline": headline,
        }
    return latest


def normalize_blog_url(raw_url: str) -> str:
    """Normalize blog URLs by stripping query/fragment and unifying trailing slash."""
    cleaned = (raw_url or "").strip()
    if not cleaned:
        return ""
    parts = urlsplit(cleaned)
    path = parts.path or "/"
    if not path.endswith("/"):
        path = path + "/"
    return urlunsplit((parts.scheme.lower() or "https", parts.netloc.lower(), path, "", ""))


def normalize_post_title(raw_title: str) -> str:
    """Normalize post title for cross-domain deduplication (e.g. blog.google vs deepmind.google)."""
    cleaned = html.unescape(raw_title or "").strip().lower()
    cleaned = re.sub(r"\s*&\s*", " and ", cleaned)
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _strip_html_summary(raw_html: str, max_chars: int = 280) -> str:
    no_tags = re.sub(r"<[^>]+>", " ", raw_html or "")
    unescaped = html.unescape(no_tags)
    compact = re.sub(r"\s+", " ", unescaped).strip()
    return compact[:max_chars]


def parse_google_dev_blog_rss(text: str, limit: int = 15) -> list[dict[str, str]]:
    """Parse latest posts from the official Google Developers Blog RSS feed."""
    posts: list[dict[str, str]] = []
    root = ET.fromstring(text)
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        if title and link:
            posts.append({"title": title, "link": link, "pubDate": pub_date})
    return posts


def parse_blog_google_rss_feed(text: str, feed_id: str, limit: int = 12) -> list[dict[str, object]]:
    """Parse RSS items from a specialized blog.google feed with summary and categories."""
    items: list[dict[str, object]] = []
    root = ET.fromstring(text)
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        raw_link = (item.findtext("link") or "").strip()
        link = normalize_blog_url(raw_link)
        pub_date = (item.findtext("pubDate") or "").strip()
        summary = _strip_html_summary(item.findtext("description") or "")
        categories = [c.text.strip() for c in item.findall("category") if c.text and c.text.strip()]
        if title and link:
            items.append(
                {
                    "title": title,
                    "link": link,
                    "pubDate": pub_date,
                    "summary": summary,
                    "categories": categories,
                    "feeds": [feed_id],
                }
            )
    return items


def filter_and_map_blog_google_posts(raw_items: list[dict[str, object]]) -> dict[str, object]:
    """
    Deduplicate blog.google & deepmind.google posts across feeds (by URL and normalized title),
    suppress PR/lifestyle noise, and map actionable engineering/product posts to JIN's target skills.
    """
    merged_by_url: dict[str, dict[str, object]] = {}
    url_by_norm_title: dict[str, str] = {}
    for item in raw_items:
        link = normalize_blog_url(str(item.get("link") or ""))
        if not link:
            continue
        title = str(item.get("title") or "").strip()
        norm_title = normalize_post_title(title)
        target_link = link
        if link not in merged_by_url and norm_title and norm_title in url_by_norm_title:
            target_link = url_by_norm_title[norm_title]

        existing = merged_by_url.get(target_link)
        if existing is None:
            merged_by_url[link] = {
                "title": title,
                "link": link,
                "pubDate": str(item.get("pubDate") or "").strip(),
                "summary": str(item.get("summary") or "").strip(),
                "categories": sorted(set(str(c) for c in (item.get("categories") or []) if c)),
                "feeds": sorted(set(str(f) for f in (item.get("feeds") or []) if f)),
            }
            if norm_title:
                url_by_norm_title[norm_title] = link
        else:
            existing["feeds"] = sorted(
                set(str(f) for f in (existing.get("feeds") or []))
                | set(str(f) for f in (item.get("feeds") or []) if f)
            )
            existing["categories"] = sorted(
                set(str(c) for c in (existing.get("categories") or []))
                | set(str(c) for c in (item.get("categories") or []) if c)
            )
            if not existing.get("summary") and item.get("summary"):
                existing["summary"] = str(item.get("summary") or "").strip()
            if link != target_link:
                alt = set(str(u) for u in (existing.get("alternate_links") or []) if u)
                alt.add(link)
                existing["alternate_links"] = sorted(alt)

    accepted: list[dict[str, object]] = []
    filtered_noise_count = 0
    skill_hits: dict[str, int] = {}
    feed_accepted_counts: dict[str, int] = {}

    for post in merged_by_url.values():
        title = str(post.get("title") or "")
        link = str(post.get("link") or "")
        summary = str(post.get("summary") or "")
        # Match strictly against title + summary (EXCLUDING generic RSS <category> tags like 'Google Ads' to prevent feed self-matching)
        content_text = f"{title} — {summary}"

        is_noise = bool(BLOG_GOOGLE_NOISE_RE.search(content_text))
        if is_noise and not HARD_RELEASE_OVERRIDE_RE.search(title):
            filtered_noise_count += 1
            continue

        matched_skills: list[str] = []
        signal_score = 0
        for skill_name, patterns in BLOG_GOOGLE_SKILL_SIGNALS.items():
            hits = [pat for pat in patterns if pat.search(content_text)]
            if hits:
                matched_skills.append(skill_name)
                title_bonus = sum(2 for pat in hits if pat.search(title))
                signal_score += len(hits) + title_bonus

        if not matched_skills:
            filtered_noise_count += 1
            continue

        for sk in matched_skills:
            skill_hits[sk] = skill_hits.get(sk, 0) + 1
        for fd in (post.get("feeds") or []):
            fd_s = str(fd)
            feed_accepted_counts[fd_s] = feed_accepted_counts.get(fd_s, 0) + 1

        enriched = dict(post)
        enriched["matched_skills"] = sorted(matched_skills)
        enriched["signal_score"] = signal_score
        accepted.append(enriched)

    accepted.sort(key=lambda x: (-int(x.get("signal_score") or 0), str(x.get("link") or "")))
    return {
        "fetched_unique_count": len(merged_by_url),
        "accepted_count": len(accepted),
        "filtered_noise_count": filtered_noise_count,
        "skill_hits": dict(sorted(skill_hits.items(), key=lambda kv: (-kv[1], kv[0]))),
        "feed_accepted_counts": dict(sorted(feed_accepted_counts.items())),
        "posts": accepted,
    }


def detect_local_agy_version() -> str | None:
    candidates: list[str] = []
    home = Path.home()
    if os.name == "nt":
        local_app = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
        candidates.append(str(home / ".gemini" / "bin" / "agy.exe"))
        candidates.append(str(local_app / "agy" / "bin" / "agy.exe"))
    else:
        candidates.append(str(home / ".gemini" / "bin" / "agy"))
    which_agy = shutil.which("agy")
    if which_agy and which_agy not in candidates:
        candidates.append(which_agy)
    if os.name != "nt":
        candidates.append(str(home / ".local" / "bin" / "agy"))
        candidates.append("/usr/local/bin/agy")

    for cmd in candidates:
        if not Path(cmd).exists():
            continue
        try:
            proc = subprocess.run([cmd, "--version"], capture_output=True, text=True, timeout=15)
            out = (proc.stdout or proc.stderr or "").strip()
            if out:
                return out.splitlines()[0].strip()
        except Exception:
            continue
    return None


def detect_local_gwscli() -> dict[str, object]:
    candidates: list[str] = []
    which_gws = shutil.which("gwscli")
    if which_gws:
        candidates.append(which_gws)
    home = Path.home()
    bin_name = "gwscli.exe" if os.name == "nt" else "gwscli"
    candidates.append(str(home / ".local" / "bin" / bin_name))
    candidates.append(str(home / "bin" / bin_name))

    for cmd in candidates:
        if not Path(cmd).exists():
            continue
        try:
            v_proc = subprocess.run([cmd, "version"], capture_output=True, text=True, timeout=15)
            ver_raw = (v_proc.stdout or v_proc.stderr or "").strip()
            ver = ver_raw.replace("gwscli version", "").strip() if ver_raw else None
            h_proc = subprocess.run([cmd, "--help"], capture_output=True, text=True, timeout=15)
            help_txt = h_proc.stdout or ""
            services: list[str] = []
            in_services = False
            for line in help_txt.splitlines():
                if line.strip().startswith("Available Services:"):
                    in_services = True
                    continue
                if in_services:
                    if not line.strip() or (not line.startswith("  ")):
                        break
                    parts = line.strip().split()
                    if parts:
                        services.append(parts[0])
            return {"installed": True, "version": ver, "services": sorted(services)}
        except Exception:
            continue
    return {"installed": False, "version": None, "services": []}


def fetch_gwscli_upstream_meta(timeout: int = 12, strict: bool = False) -> dict[str, object]:
    etag = ""
    last_mod = ""
    length = ""
    req = urllib.request.Request(GWSCLI_WIN_URL, method="HEAD", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_build_ssl_context()) as resp:
            etag = (resp.headers.get("ETag") or resp.headers.get("Etag") or "").strip('"')
            last_mod = resp.headers.get("Last-Modified") or ""
            length = resp.headers.get("Content-Length") or ""
    except Exception as urllib_exc:
        if strict:
            raise
        curl_bin = shutil.which("curl")
        if not curl_bin:
            raise urllib_exc
        proc = subprocess.run(
            [curl_bin, "-fsSI", "--max-time", str(timeout), "-A", USER_AGENT, GWSCLI_WIN_URL],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout + 5,
        )
        if proc.returncode != 0:
            raise urllib_exc
        for line in proc.stdout.splitlines():
            low = line.lower()
            if low.startswith("etag:"):
                etag = line.split(":", 1)[1].strip().strip('"')
            elif low.startswith("last-modified:"):
                last_mod = line.split(":", 1)[1].strip()
            elif low.startswith("content-length:"):
                length = line.split(":", 1)[1].strip()
    readme_txt = fetch_text(GWSCLI_README_URL, timeout=timeout, strict=strict)
    mcp_endpoints = sorted(set(re.findall(r"\b[a-z0-9-]+mcp\.googleapis\.com\b", readme_txt)))
    return {
        "etag": etag,
        "last_modified": last_mod,
        "content_length": length,
        "mcp_endpoints": mcp_endpoints,
    }


def detect_installed_plugins() -> list[str]:
    plugins_dir = Path.home() / ".gemini" / "config" / "plugins"
    if not plugins_dir.exists():
        return []
    return sorted(d.name for d in plugins_dir.iterdir() if d.is_dir())


def detect_residual_superseded_plugins(installed_plugins: list[str]) -> list[str]:
    return sorted(set(SUPERSEDED_BY_GWSCLI_PLUGINS) & set(installed_plugins))


def detect_builtin_skills() -> list[str]:
    home = Path.home()
    roots = [
        home / ".gemini" / "antigravity" / "builtin" / "skills",
        home / ".gemini" / "antigravity-ide" / "builtin" / "skills",
        home / ".gemini" / "antigravity-cli" / "builtin" / "skills",
    ]
    found: set[str] = set()
    for r in roots:
        if not r.exists():
            continue
        for sk in r.glob("*/SKILL.md"):
            txt = sk.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"^name:\s*(\S+)", txt, re.MULTILINE)
            found.add(m.group(1).strip() if m else sk.parent.name)
    return sorted(found)


def detect_custom_skills(repo_root: Path) -> list[str]:
    skills_dir = repo_root / ".agents" / "skills"
    if not skills_dir.exists():
        return []
    return sorted(d.name for d in skills_dir.iterdir() if d.is_dir() and (d / "SKILL.md").exists())


def find_supersession_candidates(builtin_skills: list[str], custom_skills: list[str]) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    builtin_set = set(builtin_skills)
    for cs in custom_skills:
        if cs in builtin_set:
            candidates.append({
                "custom_skill": cs,
                "builtin_skill": cs,
                "reason": "Exact skill name collision; verify if builtin supersedes custom or if custom specialization is still needed.",
            })
            continue
        cs_tokens = {t for t in re.split(r"[-_]", cs) if len(t) >= 4 and t not in {"sync", "dept", "auto"}}
        for bs in builtin_skills:
            bs_tokens = {t for t in re.split(r"[-_]", bs) if len(t) >= 4}
            shared = cs_tokens & bs_tokens
            if shared:
                candidates.append({
                    "custom_skill": cs,
                    "builtin_skill": bs,
                    "reason": f"Shared domain keyword(s): {', '.join(sorted(shared))}",
                })
    return candidates


def load_models_arg(raw: str) -> list[str] | None:
    if not raw:
        return None
    stripped = raw.strip()
    if stripped.startswith(("[", "{")):
        content = stripped
    else:
        try:
            p = Path(stripped)
            content = p.read_text(encoding="utf-8") if p.exists() else stripped
        except OSError:
            content = stripped
    data = json.loads(content)
    if isinstance(data, dict) and "models" in data:
        return sorted(str(x) for x in data["models"])
    if isinstance(data, list):
        return sorted(str(x) for x in data)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Antigravity Upstream Differential Radar")
    parser.add_argument("--root", default="", help="Repository root")
    parser.add_argument("--offline", action="store_true", help="Skip live HTTP fetches")
    parser.add_argument("--strict", action="store_true", help="Disable curl fallback and exit non-zero on any upstream fetch error")
    parser.add_argument("--models-json", default="", help="JSON array/object of current model IDs from swarm(action='models')")
    parser.add_argument("--update-state", action="store_true", help="Save current snapshot to upstream_state.json")
    parser.add_argument("--out", default="", help="Write UTF-8 JSON report directly to file path")
    args = parser.parse_args()

    repo_root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[2]
    state_file = repo_root / "05_System_Evolution_Dept" / "state" / "upstream_state.json"

    prev_state: dict = {}
    if state_file.exists():
        try:
            prev_state = json.loads(state_file.read_text(encoding="utf-8"))
        except Exception:
            prev_state = {}

    local_agy = detect_local_agy_version()
    local_gws = detect_local_gwscli()
    installed_plugins = detect_installed_plugins()
    builtin_skills = detect_builtin_skills()
    custom_skills = detect_custom_skills(repo_root)
    models_now = load_models_arg(args.models_json)

    network_errors: list[str] = []
    llms_urls: dict[str, str] = prev_state.get("llms_txt_urls", {})
    changelog_latest: dict[str, dict[str, str]] = prev_state.get("changelog_latest", {})
    gws_upstream: dict[str, object] = prev_state.get("gwscli_upstream", {})
    gdev_posts: list[dict[str, str]] = prev_state.get("google_dev_blog_posts", [])
    blog_google_posts: list[dict[str, object]] = prev_state.get("blog_google_posts", [])
    blog_google_stats: dict[str, object] = {
        "fetched_unique_count": len(blog_google_posts),
        "accepted_count": len(blog_google_posts),
        "filtered_noise_count": 0,
        "skill_hits": {},
    }

    if not args.offline:
        try:
            llms_urls = parse_llms_txt(fetch_text(LLMS_TXT_URL, strict=args.strict))
        except Exception as exc:
            network_errors.append(f"llms.txt fetch failed: {exc}")
        try:
            changelog_latest = parse_changelog_latest(fetch_text(CHANGELOG_MD_URL, strict=args.strict))
        except Exception as exc:
            network_errors.append(f"changelog.md fetch failed: {exc}")
        try:
            gws_upstream = fetch_gwscli_upstream_meta(strict=args.strict)
        except Exception as exc:
            network_errors.append(f"gwscli upstream fetch failed: {exc}")
        try:
            gdev_posts = parse_google_dev_blog_rss(fetch_text(GOOGLE_DEV_BLOG_RSS_URL, strict=args.strict))
        except Exception as exc:
            network_errors.append(f"google_dev_blog_rss fetch failed: {exc}")

        raw_blog_google_items: list[dict[str, object]] = []
        feed_fetched_counts: dict[str, int] = {}
        for feed_id, feed_url in BLOG_GOOGLE_FEEDS.items():
            try:
                feed_xml = fetch_text(feed_url, strict=args.strict)
                limit = BLOG_GOOGLE_FEED_LIMITS.get(feed_id, 12)
                parsed_items = parse_blog_google_rss_feed(feed_xml, feed_id=feed_id, limit=limit)
                feed_fetched_counts[feed_id] = len(parsed_items)
                if not parsed_items and args.strict:
                    network_errors.append(f"blog_google_rss[{feed_id}] yielded 0 items")
                raw_blog_google_items.extend(parsed_items)
            except Exception as exc:
                network_errors.append(f"blog_google_rss[{feed_id}] fetch failed: {exc}")
        if raw_blog_google_items:
            filtered_res = filter_and_map_blog_google_posts(raw_blog_google_items)
            blog_google_posts = list(filtered_res["posts"])  # type: ignore[arg-type]
            blog_google_stats = {
                "fetched_unique_count": filtered_res["fetched_unique_count"],
                "accepted_count": filtered_res["accepted_count"],
                "filtered_noise_count": filtered_res["filtered_noise_count"],
                "skill_hits": filtered_res["skill_hits"],
                "feed_fetched_counts": dict(sorted(feed_fetched_counts.items())),
                "feed_accepted_counts": filtered_res["feed_accepted_counts"],
            }
        elif args.strict:
            network_errors.append("blog_google_rss yielded 0 items across all configured feeds")

    prev_urls: dict[str, str] = prev_state.get("llms_txt_urls", {})
    added_urls = [{"url": u, "title": llms_urls[u]} for u in sorted(set(llms_urls) - set(prev_urls))]
    removed_urls = [{"url": u, "title": prev_urls[u]} for u in sorted(set(prev_urls) - set(llms_urls))]

    prev_cl: dict[str, dict[str, str]] = prev_state.get("changelog_latest", {})
    version_changes: list[dict[str, str]] = []
    for prod, info in changelog_latest.items():
        old_ver = (prev_cl.get(prod) or {}).get("version")
        if old_ver != info.get("version"):
            version_changes.append({
                "product": prod,
                "previous_version": old_ver or "(initial)",
                "current_version": info.get("version", ""),
                "date": info.get("date", ""),
                "headline": info.get("headline", ""),
            })

    prev_builtins = set(prev_state.get("builtin_skills", []))
    added_builtins = sorted(set(builtin_skills) - prev_builtins)
    removed_builtins = sorted(prev_builtins - set(builtin_skills))

    prev_models = prev_state.get("models", [])
    model_diff = None
    if models_now is not None:
        model_diff = {
            "total": len(models_now),
            "added": sorted(set(models_now) - set(prev_models)),
            "removed": sorted(set(prev_models) - set(models_now)),
        }

    prev_gws_up = prev_state.get("gwscli_upstream") or {}
    prev_gws_local = prev_state.get("local_gwscli") or {}
    prev_gws_services = set(prev_gws_local.get("services") or [])
    curr_gws_services = set(local_gws.get("services") or [])
    prev_mcp_eps = set(prev_gws_up.get("mcp_endpoints") or [])
    curr_mcp_eps = set(gws_upstream.get("mcp_endpoints") or [])
    gws_etag_changed = bool(
        prev_gws_up.get("etag")
        and gws_upstream.get("etag")
        and prev_gws_up.get("etag") != gws_upstream.get("etag")
    )
    workspace_ecosystem = {
        "local_gwscli": local_gws,
        "gwscli_upstream": gws_upstream,
        "gwscli_binary_updated_upstream": gws_etag_changed,
        "gwscli_services_added": sorted(curr_gws_services - prev_gws_services),
        "gwscli_mcp_endpoints_added": sorted(curr_mcp_eps - prev_mcp_eps),
        "installed_plugins": installed_plugins,
        "uninstalled_official_workspace_plugins": sorted(set(OFFICIAL_WORKSPACE_PLUGINS) - set(installed_plugins)),
        "superseded_by_gwscli_plugins": detect_residual_superseded_plugins(installed_plugins),
    }

    prev_gdev_links = {p.get("link") for p in prev_state.get("google_dev_blog_posts", []) if isinstance(p, dict)}
    gdev_added = [p for p in gdev_posts if p.get("link") not in prev_gdev_links]

    prev_bg_links: set[str] = set()
    prev_bg_titles: set[str] = set()
    for p in prev_state.get("blog_google_posts", []):
        if not isinstance(p, dict):
            continue
        if p.get("link"):
            prev_bg_links.add(normalize_blog_url(str(p.get("link") or "")))
        for alt in (p.get("alternate_links") or []):
            if alt:
                prev_bg_links.add(normalize_blog_url(str(alt)))
        nt = normalize_post_title(str(p.get("title") or ""))
        if nt:
            prev_bg_titles.add(nt)

    def _is_prev_bg_post(post: dict[str, object]) -> bool:
        urls = [normalize_blog_url(str(post.get("link") or ""))] + [
            normalize_blog_url(str(u)) for u in (post.get("alternate_links") or []) if u
        ]
        if any(u in prev_bg_links for u in urls if u):
            return True
        nt = normalize_post_title(str(post.get("title") or ""))
        return bool(nt and nt in prev_bg_titles)

    blog_google_added = [p for p in blog_google_posts if not _is_prev_bg_post(p)]

    next_state = {
        "schema_version": 3,
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "local_agy_version": local_agy,
        "local_gwscli": local_gws,
        "gwscli_upstream": gws_upstream,
        "installed_plugins": installed_plugins,
        "changelog_latest": changelog_latest,
        "builtin_skills": builtin_skills,
        "models": models_now if models_now is not None else prev_models,
        "llms_txt_count": len(llms_urls),
        "llms_txt_urls": llms_urls,
        "google_dev_blog_posts": gdev_posts,
        "blog_google_posts": blog_google_posts,
    }

    if args.update_state and (not args.strict or len(network_errors) == 0):
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps(next_state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "ok": len(network_errors) == 0 or args.offline,
        "strict": bool(args.strict),
        "baseline_existed": bool(prev_state),
        "state_updated": bool(args.update_state and (not args.strict or len(network_errors) == 0)),
        "state_file": state_file.relative_to(repo_root).as_posix(),
        "local_agy_version": local_agy,
        "previous_local_agy_version": prev_state.get("local_agy_version"),
        "workspace_ecosystem": workspace_ecosystem,
        "changelog_latest": changelog_latest,
        "changelog_updates": version_changes,
        "llms_txt_total_urls": len(llms_urls),
        "llms_txt_added_urls": added_urls,
        "llms_txt_removed_urls": removed_urls,
        "google_dev_blog_latest": gdev_posts[:5],
        "google_dev_blog_added": gdev_added,
        "blog_google_stats": blog_google_stats,
        "blog_google_latest": blog_google_posts[:12],
        "blog_google_added": blog_google_added,
        "builtin_skills_count": len(builtin_skills),
        "builtin_skills_added": added_builtins,
        "builtin_skills_removed": removed_builtins,
        "supersession_candidates": find_supersession_candidates(builtin_skills, custom_skills),
        "model_diff": model_diff,
        "network_errors": network_errors,
    }
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        with out_p.open("w", encoding="utf-8", newline="\n") as of:
            of.write(payload + "\n")
        print(f"WROTE: {out_p} ({out_p.stat().st_size}B, ok={report['ok']})")
    else:
        print(payload)
    if args.strict and not report["ok"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
