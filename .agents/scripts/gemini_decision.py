#!/usr/bin/env python3
"""Gemini Decision 2 (v1beta/decisions) CLI & library utility.

Zero external dependencies (Python standard library only).
Evaluates structured questions against shared multimodal inputs in a single pass
with zero output tokens ($0.10 / 1M input tokens on gemini-decision-2).

Question types:
  - noul   : Yes/No calibrated probability in [0, 1]
  - choice : Single-select among 2..255 options
  - score  : Ordered rubric rating with spread-aware confidence
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import struct
import sys
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path
from typing import Any

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/decisions"
DEFAULT_MODEL = "gemini-decision-2"
VALID_RESOLUTIONS = ("low", "medium", "high", "ultra_high")


def ensure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass


def get_api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "GEMINI_API_KEY environment variable is not set or empty. "
            "Remediation: set GEMINI_API_KEY in your environment before invoking gemini_decision.py."
        )
    return key


def infer_media_type(mime: str) -> str:
    if mime.startswith("image/"):
        return "image"
    if mime.startswith("audio/"):
        return "audio"
    if mime.startswith("video/"):
        return "video"
    return "document"


def make_solid_png_base64(
    width: int = 32,
    height: int = 32,
    rgb: tuple[int, int, int] = (220, 20, 20),
) -> str:
    """Generate a valid minimal RGB PNG in memory without third-party packages."""
    r, g, b = rgb
    raw_row = b"\x00" + bytes([r, g, b]) * width
    raw_data = raw_row * height
    compressed = zlib.compress(raw_data, level=9)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )
    return base64.b64encode(png_bytes).decode("ascii")


def build_multimodal_input(
    text: str | None,
    files: list[str],
    resolution: str | None = None,
) -> Any:
    if resolution is not None and resolution not in VALID_RESOLUTIONS:
        raise ValueError(
            f"Invalid resolution '{resolution}'. Allowed: {', '.join(VALID_RESOLUTIONS)}"
        )

    if not files:
        if not text:
            raise ValueError("Either --text or --file must be provided.")
        return text

    items: list[dict[str, Any]] = []
    if text:
        items.append({"type": "text", "text": text})
    for fpath in files:
        p = Path(fpath)
        if not p.is_file():
            raise FileNotFoundError(f"Input file not found: {p}")
        mime, _ = mimetypes.guess_type(str(p))
        mime = mime or "application/octet-stream"
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        media_type = infer_media_type(mime)
        block: dict[str, Any] = {
            "type": media_type,
            "mime_type": mime,
            "data": b64,
        }
        if media_type == "image" and resolution:
            block["resolution"] = resolution
        items.append(block)
    return items


def call_decisions_api(
    *,
    api_key: str,
    model: str = DEFAULT_MODEL,
    input_data: Any,
    questions: dict[str, Any],
    timeout_sec: float = 30.0,
    endpoint: str = ENDPOINT,
) -> tuple[dict[str, Any], float]:
    if not questions or not isinstance(questions, dict):
        raise ValueError("'questions' must be a non-empty JSON object map.")

    payload = {
        "model": model,
        "input": input_data,
        "questions": questions,
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "x-goog-api-key": api_key,
        },
    )

    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read().decode("utf-8")
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return json.loads(raw), elapsed_ms
    except urllib.error.HTTPError as e:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"HTTP {e.code} {e.reason} ({elapsed_ms:.1f} ms)\nResponse body:\n{err_body}"
        ) from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Network error calling {endpoint}: {e}") from e


def verify_text_response(res: dict[str, Any], expected_keys: set[str]) -> None:
    answers = res.get("answers", {})
    if set(answers.keys()) != expected_keys:
        raise AssertionError(f"Missing answers keys: got {list(answers.keys())}")
    damaged_prob = answers["is_damaged"].get("noul", answers["is_damaged"].get("probability"))
    if damaged_prob is None or float(damaged_prob) < 0.8:
        raise AssertionError(
            f"Expected high damaged probability (>=0.8), got {answers['is_damaged']}"
        )
    chosen_queue = answers["routing_queue"].get("choice")
    if chosen_queue != "replacements":
        raise AssertionError(
            f"Expected routing_queue='replacements', got {answers['routing_queue']}"
        )
    urg_score = answers["urgency_score"].get("score")
    if urg_score is None or float(urg_score) < 1.3:
        raise AssertionError(
            f"Expected high urgency score (>=1.3 on 0..2 scale), got {answers['urgency_score']}"
        )
    usage = res.get("usage", {})
    out_tokens = usage.get("total_output_tokens", usage.get("totalOutputTokens", 0))
    if int(out_tokens) != 0:
        raise AssertionError(f"Expected 0 output tokens, got {usage}")


def verify_image_response(res_img: dict[str, Any]) -> None:
    ans_img = res_img.get("answers", {})
    if ans_img.get("dominant_color", {}).get("choice") != "red":
        raise AssertionError(
            f"Expected dominant_color='red', got {ans_img.get('dominant_color')}"
        )
    red_p = ans_img.get("is_solid_red", {}).get(
        "noul", ans_img.get("is_solid_red", {}).get("probability")
    )
    if red_p is None or float(red_p) < 0.8:
        raise AssertionError(
            f"Expected is_solid_red >= 0.8, got {ans_img.get('is_solid_red')}"
        )
    usage = res_img.get("usage", {})
    out_tokens = usage.get("total_output_tokens", usage.get("totalOutputTokens", 0))
    if int(out_tokens) != 0:
        raise AssertionError(f"Expected 0 output tokens, got {usage}")


def run_self_test(api_key: str, model: str, strict: bool, with_image: bool) -> int:
    print(f"[1/2] Text (JP/EN) 3-type decision test -> model={model}")
    text_input = (
        "本日届いたノートPCの液晶画面が大きく割れており、電源も入りません。"
        "明日の業務で必須のため、至急交換または返金対応をお願いします。"
    )
    text_questions = {
        "is_damaged": {
            "type": "noul",
            "instructions": "Did the product arrive physically damaged?",
            "criteria": {
                "true_description": "The product arrived broken, cracked, or physically damaged.",
                "false_description": "The product arrived intact without physical damage.",
            },
        },
        "routing_queue": {
            "type": "choice",
            "instructions": "Which support queue should handle this inquiry?",
            "criteria": {
                "billing": "Invoice, payment method, or receipt questions only.",
                "replacements": "Defective, broken, damaged, or missing items needing replacement or refund.",
                "general": "General store hours, catalog questions, or feedback.",
            },
        },
        "urgency_score": {
            "type": "score",
            "instructions": "Rate the urgency of this customer support case.",
            "criteria": [
                "Low urgency: General inquiry with no time pressure.",
                "Medium urgency: Inconvenience but user can wait several days.",
                "High urgency: Blocking critical work and requires immediate action.",
            ],
        },
    }

    res, ms = call_decisions_api(
        api_key=api_key,
        model=model,
        input_data=text_input,
        questions=text_questions,
    )
    print(f"  Latency: {ms:.1f} ms")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if strict:
        verify_text_response(res, set(text_questions.keys()))
        print("  [PASS] Strict assertions for text test succeeded.")

    if with_image:
        print(f"\n[2/2] Multimodal (inline PNG) decision test -> model={model}")
        red_png_b64 = make_solid_png_base64(64, 64, (230, 15, 15))
        img_input = [
            {"type": "text", "text": "Evaluate the dominant color of the attached image."},
            {
                "type": "image",
                "mime_type": "image/png",
                "data": red_png_b64,
                "resolution": "low",
            },
        ]
        img_questions = {
            "dominant_color": {
                "type": "choice",
                "instructions": "What is the dominant color of the image?",
                "criteria": {
                    "red": "The image is predominantly red.",
                    "blue": "The image is predominantly blue.",
                    "green": "The image is predominantly green.",
                },
            },
            "is_solid_red": {
                "type": "noul",
                "instructions": "Is the image predominantly red?",
            },
        }
        res_img, ms_img = call_decisions_api(
            api_key=api_key,
            model=model,
            input_data=img_input,
            questions=img_questions,
        )
        print(f"  Latency: {ms_img:.1f} ms")
        print(json.dumps(res_img, ensure_ascii=False, indent=2))
        if strict:
            verify_image_response(res_img)
            print("  [PASS] Strict assertions for multimodal image test succeeded.")

    return 0


def main(argv: list[str] | None = None) -> int:
    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Gemini Decision 2 (v1beta/decisions) CLI & verification tool"
    )
    parser.add_argument(
        "--model", default=DEFAULT_MODEL, help=f"Model ID (default: {DEFAULT_MODEL})"
    )
    parser.add_argument(
        "--self-test", action="store_true", help="Run built-in 3-type verification suite"
    )
    parser.add_argument(
        "--with-image",
        action="store_true",
        help="Include inline PNG multimodal test in --self-test",
    )
    parser.add_argument(
        "--strict", action="store_true", help="Fail non-zero if assertions do not pass"
    )
    parser.add_argument("--text", help="Input text for custom evaluation")
    parser.add_argument(
        "--file",
        action="append",
        default=[],
        help="Attach file(s) (image/audio/video/pdf) as multimodal input",
    )
    parser.add_argument(
        "--resolution",
        choices=list(VALID_RESOLUTIONS),
        default="medium",
        help="Image resolution tier for multimodal inputs (default: medium)",
    )
    parser.add_argument(
        "--questions-json",
        help="Path to JSON file containing the 'questions' object map",
    )
    parser.add_argument(
        "--json-out",
        help="Optional path to write full UTF-8 JSON result",
    )
    args = parser.parse_args(argv)

    api_key = get_api_key()

    if args.self_test:
        return run_self_test(api_key, args.model, args.strict, args.with_image)

    if not args.questions_json:
        parser.error("Provide --self-test or --questions-json.")

    q_path = Path(args.questions_json)
    questions = json.loads(q_path.read_text(encoding="utf-8"))
    input_data = build_multimodal_input(args.text, args.file, args.resolution)
    res, ms = call_decisions_api(
        api_key=api_key,
        model=args.model,
        input_data=input_data,
        questions=questions,
    )
    output_obj = {"model": args.model, "latency_ms": round(ms, 1), "response": res}
    rendered = json.dumps(output_obj, ensure_ascii=False, indent=2)
    if args.json_out:
        Path(args.json_out).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
