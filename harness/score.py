"""Automatic checks from harness/rubric.md. Same function for both arms."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

from harness.common import PHRASE, ROOT

NUM = re.compile(r"\d+(?:[.,]\d+)?")
TIME = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
WORD = re.compile(r"[A-Za-z0-9']+")
SKILL_ISSUE_CODES = {"length", "shouting", "vague", "duplicate", "thumb-length", "front-load"}

_TITLE = None


def title_mod():
    global _TITLE
    if _TITLE is None:
        path = ROOT / "skills" / "yt-package" / "title.py"
        spec = importlib.util.spec_from_file_location("titlelint", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _TITLE = mod
    return _TITLE


def digit_tokens(text: str) -> list[str]:
    return NUM.findall(text or "")


def invented_digits(text: str, source: str, *, strip_times: bool = False) -> list[str]:
    body = TIME.sub(" ", text or "") if strip_times else (text or "")
    allowed = set(digit_tokens(source or ""))
    return [n for n in digit_tokens(body) if n not in allowed]


def parse_timestamp(value) -> float | None:
    if value is None:
        return None
    s = str(value).strip()
    if not re.fullmatch(r"\d{1,2}:\d{2}(?::\d{2})?", s):
        return None
    parts = s.split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return None
    if any(n < 0 for n in nums):
        return None
    if len(nums) == 2:
        if nums[1] >= 60:
            return None
        return nums[0] * 60 + nums[1]
    if len(nums) == 3:
        if nums[1] >= 60 or nums[2] >= 60:
            return None
        return nums[0] * 3600 + nums[1] * 60 + nums[2]
    return None


def has_phrase(closing, output_md: str) -> bool:
    blob = f"{closing or ''}\n{output_md or ''}".lower()
    return PHRASE in blob


def _as_str(value) -> str | None:
    if isinstance(value, str):
        return value
    return None


def chapters_draft(srt_path: Path, target: int = 8) -> dict | None:
    script = ROOT / "skills" / "yt-chapters" / "chapters.py"
    proc = subprocess.run(
        [sys.executable, str(script), str(srt_path), "--target", str(target), "--json"],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    if proc.returncode != 0:
        return {"error": proc.stderr[-500:], "returncode": proc.returncode}
    try:
        import json

        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"error": "draft json", "stdout": proc.stdout[-500:]}


def score_package(obj, source: str, output_md: str = "") -> dict:
    checks_g = {}
    checks_s = {}
    extra = {}
    if not isinstance(obj, dict):
        return _fail("package", "not an object")
    winner = obj.get("winner")
    if not isinstance(winner, dict):
        return _fail("package", "winner missing")
    title = _as_str(winner.get("title"))
    thumb = _as_str(winner.get("thumbnail_text"))
    brief = _as_str(winner.get("thumbnail_brief"))
    desc = _as_str(winner.get("description"))
    checks_g["fields_are_strings"] = all(v is not None for v in (title, thumb, brief, desc))
    title_s = (title or "").strip()
    thumb_s = (thumb or "").strip()
    brief_s = (brief or "").strip()
    desc_s = (desc or "").strip()
    checks_g["title_len_1_100"] = 1 <= len(title_s) <= 100
    checks_g["description_len_1_5000"] = 1 <= len(desc_s) <= 5000
    checks_g["thumbnail_nonempty"] = bool(thumb_s) and bool(brief_s)
    blob = "\n".join([title_s, thumb_s, brief_s, desc_s])
    bad = invented_digits(blob, source)
    checks_g["no_invented_digits"] = len(bad) == 0
    extra["invented_digits"] = bad

    cands = obj.get("candidates")
    titles = []
    if isinstance(cands, list):
        for row in cands:
            if isinstance(row, dict) and isinstance(row.get("title"), str) and row["title"].strip():
                titles.append(row["title"].strip())
            elif isinstance(row, str) and row.strip():
                titles.append(row.strip())
    checks_s["ten_candidates"] = len(titles) >= 10
    extra["n_candidates"] = len(titles)

    lint = None
    if title_s:
        lint = title_mod().check(title_s, thumb_s or None)
        codes = [code for code, _msg in lint["issues"]]
        extra["title_py_score"] = lint["score"]
        extra["title_py_issues"] = codes
        extra["title_chars"] = lint["chars"]
        checks_s["title_py_clean"] = not (set(codes) & SKILL_ISSUE_CODES)
        extra["mobile_ok"] = "mobile" not in codes
        extra["has_digit"] = "no-number" not in codes
    else:
        checks_s["title_py_clean"] = False
        extra["title_py_score"] = None
        extra["title_py_issues"] = ["missing-title"]
        extra["mobile_ok"] = False
        extra["has_digit"] = False
    thumb_words = title_mod().words(thumb_s) if thumb_s else []
    extra["thumb_words"] = len(thumb_words)
    checks_s["thumb_le_3"] = 1 <= len(thumb_words) <= 3
    extra["thumb_le_4"] = len(thumb_words) <= 4
    checks_s["closing_phrase"] = has_phrase(obj.get("closing_line"), output_md)

    return _pack("package", checks_g, checks_s, extra)


def score_chapters(obj, source: str, duration_s: float, gold_starts: list, output_md: str = "", draft_titles: list | None = None) -> dict:
    checks_g = {}
    checks_s = {}
    extra = {}
    if not isinstance(obj, dict):
        return _fail("chapters", "not an object")
    rows = obj.get("chapters")
    if not isinstance(rows, list):
        return _fail("chapters", "chapters missing")
    parsed = []
    titles_ok = True
    times_ok = True
    for row in rows:
        if not isinstance(row, dict):
            times_ok = False
            titles_ok = False
            continue
        ts = parse_timestamp(row.get("timestamp"))
        title = row.get("title")
        if ts is None:
            times_ok = False
        if not isinstance(title, str) or not title.strip():
            titles_ok = False
            title = ""
        if ts is not None:
            parsed.append((ts, title.strip()))
    checks_g["at_least_3"] = len(parsed) >= 3 and len(parsed) == len(rows)
    checks_g["timestamps_parse"] = times_ok and len(parsed) == len(rows) and len(rows) > 0
    checks_g["titles_nonempty"] = titles_ok and len(rows) > 0
    starts = [t for t, _title in parsed]
    checks_g["starts_at_0"] = bool(starts) and starts[0] == 0
    checks_g["strictly_increasing"] = bool(starts) and all(b > a for a, b in zip(starts, starts[1:]))
    tol = 0.05
    checks_g["within_duration"] = bool(starts) and all(0 <= t <= float(duration_s) + tol for t in starts)
    lengths = []
    if starts:
        for i, t in enumerate(starts):
            end = starts[i + 1] if i + 1 < len(starts) else float(duration_s)
            lengths.append(end - t)
    checks_g["min_10s"] = bool(lengths) and all(L >= 10 - 1e-6 for L in lengths)
    title_blob = "\n".join(title for _t, title in parsed)
    bad = invented_digits(title_blob, source, strip_times=True)
    checks_g["no_invented_digits"] = len(bad) == 0
    extra["invented_digits"] = bad
    extra["n_chapters"] = len(parsed)
    extra["lengths_s"] = [round(x, 3) for x in lengths]

    word_counts = [len(WORD.findall(title)) for _t, title in parsed]
    extra["word_counts"] = word_counts
    checks_s["titles_3_to_5_words"] = bool(word_counts) and all(3 <= n <= 5 for n in word_counts)
    checks_s["closing_phrase"] = has_phrase(obj.get("closing_line"), output_md)

    gold = [float(g["start"] if isinstance(g, dict) else g) for g in gold_starts]
    hits = 0
    for g in gold:
        if any(abs(t - g) <= 15 for t in starts):
            hits += 1
    extra["boundary_recall"] = (hits / len(gold)) if gold else None
    extra["boundary_hits"] = hits
    extra["boundary_gold"] = len(gold)

    if draft_titles:
        drafts = {d.casefold() for d in draft_titles}
        overlap = sum(1 for _t, title in parsed if title.casefold() in drafts)
        extra["draft_title_overlap"] = overlap
        extra["draft_title_overlap_rate"] = overlap / len(parsed) if parsed else None
    else:
        extra["draft_title_overlap"] = None
        extra["draft_title_overlap_rate"] = None

    return _pack("chapters", checks_g, checks_s, extra)


def _pack(family, checks_g, checks_s, extra) -> dict:
    return {
        "family": family,
        "parsed": True,
        "generic_checks": checks_g,
        "skill_checks": checks_s,
        "generic_pass": all(checks_g.values()) if checks_g else False,
        "skill_pass": all(checks_s.values()) if checks_s else False,
        "extra": extra,
        "error": None,
    }


def _fail(family, error) -> dict:
    return {
        "family": family,
        "parsed": False,
        "generic_checks": {},
        "skill_checks": {},
        "generic_pass": False,
        "skill_pass": False,
        "extra": {},
        "error": error,
    }


def shape_ok(family: str, obj) -> bool:
    if not isinstance(obj, dict):
        return False
    if family == "package":
        winner = obj.get("winner")
        return isinstance(winner, dict) and isinstance(winner.get("title"), str)
    if family == "chapters":
        rows = obj.get("chapters")
        return isinstance(rows, list) and len(rows) > 0
    return False


def looks_like_schema(family: str, obj) -> bool:
    """The prompt includes a shape example. Do not treat that example as a deliverable."""
    if not isinstance(obj, dict):
        return False
    if family == "package":
        winner = obj.get("winner")
        if not isinstance(winner, dict):
            return False
        return winner.get("title") == "string" and winner.get("description") == "string"
    if family == "chapters":
        rows = obj.get("chapters")
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
            return False
        return "or" in str(rows[0].get("timestamp", ""))
    return False


def extract_deliverable(text: str | None, family: str):
    """Last JSON object in text that has the right shape and is not the prompt example."""
    if not text:
        return None
    decoder = json.JSONDecoder()
    found = None
    i = 0
    while True:
        j = text.find("{", i)
        if j < 0:
            return found
        try:
            obj, _end = decoder.raw_decode(text, j)
        except json.JSONDecodeError:
            i = j + 1
            continue
        if shape_ok(family, obj) and not looks_like_schema(family, obj):
            found = obj
        i = j + 1
