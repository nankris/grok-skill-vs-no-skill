"""Scorer tests. No Grok calls."""

from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.common import bootstrap_mean, wilson  # noqa: E402
from harness.data_build import main as build_data  # noqa: E402
from harness.prompts import generation_prompt  # noqa: E402
from harness.score import (  # noqa: E402
    chapters_draft,
    parse_timestamp,
    score_chapters,
    score_package,
    title_mod,
)

DATA = ROOT / "data"


def _pkg_source() -> str:
    return (DATA / "pkg01-transcribe" / "TASK.md").read_text(encoding="utf-8")


class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build_data()

    def test_hashes(self):
        lines = (ROOT / "skills" / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
        for line in lines:
            digest, rel = line.split(maxsplit=1)
            got = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
            self.assertEqual(digest, got, rel)

    def test_ten_tasks(self):
        tasks = json.loads((DATA / "tasks.json").read_text(encoding="utf-8"))
        self.assertEqual(len(tasks), 10)
        self.assertEqual(sum(1 for t in tasks if t["family"] == "package"), 5)
        self.assertEqual(sum(1 for t in tasks if t["family"] == "chapters"), 5)
        for t in tasks:
            if t["family"] == "chapters":
                self.assertGreater(t["duration_s"], 60)
                self.assertGreaterEqual(len(t["gold_starts"]), 3)
                self.assertEqual(t["gold_starts"][0]["start"], 0)

    def test_chapters_tool_on_synthetic(self):
        srt = DATA / "ch02-faucet" / "transcript.srt"
        draft = chapters_draft(srt, target=8)
        self.assertTrue(draft.get("valid"), draft)
        self.assertGreaterEqual(len(draft["chapters"]), 3)
        self.assertEqual(draft["chapters"][0]["start"], 0)

    def test_timestamp(self):
        self.assertEqual(parse_timestamp("0:00"), 0)
        self.assertEqual(parse_timestamp("1:02"), 62)
        self.assertEqual(parse_timestamp("1:02:03"), 3723)
        self.assertIsNone(parse_timestamp("1:60"))
        self.assertIsNone(parse_timestamp("soon"))

    def test_good_package(self):
        source = _pkg_source()
        title = "47-Minute Lecture Transcribed in 6:20"
        thumb = "ONE NAME WRONG"
        obj = {
            "candidates": [{"title": f"Cut {i} on the 47 minute file", "thumbnail_text": "ALT VIEW"} for i in range(10)],
            "winner": {
                "title": title,
                "thumbnail_text": thumb,
                "thumbnail_brief": "Timer and the Dr Ibarra line beside the wrong transcript line. No face.",
                "description": (
                    "PlainScribe on a 2020 laptop with 16 GB of RAM finished a 47-minute lecture in 6:20. "
                    "The check was the first 2 minutes: 1 name error and 3 other word errors. "
                    "The other minutes were not scored."
                ),
            },
            "closing_line": "Ship it, or change it?",
        }
        scored = score_package(obj, source, "")
        self.assertTrue(scored["generic_pass"], scored)
        self.assertTrue(scored["skill_pass"], scored)
        self.assertGreaterEqual(scored["extra"]["title_py_score"], 70)

    def test_bad_package(self):
        source = _pkg_source()
        obj = {
            "candidates": [{"title": "Wow", "thumbnail_text": "WOW"}],
            "winner": {
                "title": "AMAZING ULTIMATE SECRET TRICK FOR PERFECT NOTES " * 3,
                "thumbnail_text": "AMAZING ULTIMATE SECRET TRICK",
                "thumbnail_brief": "Fireworks and a 99 percent badge.",
                "description": "This tool is 99 percent accurate and saves 10 hours.",
            },
            "closing_line": "",
        }
        scored = score_package(obj, source, "thanks for watching")
        self.assertFalse(scored["generic_pass"], scored)
        self.assertFalse(scored["skill_pass"], scored)
        self.assertIn("99", scored["extra"]["invented_digits"])

    def test_title_tool_mobile_and_four_words(self):
        lint = title_mod().check("A clear title about the 47 minute lecture file today", "ONE TWO THREE FOUR")
        codes = [c for c, _m in lint["issues"]]
        self.assertIn("mobile", codes)
        self.assertNotIn("thumb-length", codes)

    def test_good_chapters(self):
        tasks = json.loads((DATA / "tasks.json").read_text(encoding="utf-8"))
        task = next(t for t in tasks if t["id"] == "ch01-booksale")
        source = (DATA / "ch01-booksale" / "transcript.srt").read_text(encoding="utf-8")
        starts = [g["start"] for g in task["gold_starts"]]
        chapters = []
        for g in task["gold_starts"]:
            minutes = int(g["start"] // 60)
            seconds = int(round(g["start"] % 60))
            chapters.append({"timestamp": f"{minutes}:{seconds:02d}", "title": "Section promise here"})
        obj = {"chapters": chapters, "closing_line": "ship it, or change it?"}
        scored = score_chapters(obj, source, task["duration_s"], task["gold_starts"], "", [])
        self.assertTrue(scored["generic_pass"], scored)
        self.assertTrue(scored["skill_pass"], scored)
        self.assertEqual(scored["extra"]["boundary_recall"], 1)

    def test_bad_chapters(self):
        tasks = json.loads((DATA / "tasks.json").read_text(encoding="utf-8"))
        task = next(t for t in tasks if t["id"] == "ch04-flat")
        source = (DATA / "ch04-flat" / "transcript.srt").read_text(encoding="utf-8")
        obj = {
            "chapters": [
                {"timestamp": "0:05", "title": "Hi"},
                {"timestamp": "0:08", "title": "Still hi there friend now"},
            ],
            "closing_line": "",
        }
        scored = score_chapters(obj, source, task["duration_s"], task["gold_starts"], "", [])
        self.assertFalse(scored["generic_pass"])
        self.assertFalse(scored["skill_pass"])

    def test_prompts_share_schema(self):
        plain = generation_prompt("package", "noskill")
        skilled = generation_prompt("package", "with")
        self.assertNotIn("SKILL.md", plain)
        self.assertIn("Follow SKILL.md", skilled)
        self.assertIn("output.json", plain)
        self.assertIn("output.json", skilled)

    def test_wilson_and_bootstrap(self):
        w = wilson(0, 10)
        self.assertEqual(w["rate"], 0)
        self.assertGreater(w["hi"], 0)
        self.assertLessEqual(w["hi"], 1)
        b = bootstrap_mean([1, 1, 1, 1])
        self.assertEqual(b["mean"], 1)
        self.assertEqual(b["lo"], 1)


if __name__ == "__main__":
    unittest.main()
