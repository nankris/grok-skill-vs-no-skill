"""Shared paths, stats, and the headless Grok runner."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import time
import urllib.parse
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "results"
RAW = RESULTS / "raw"
IMAGES = ROOT / "images"
WORK_ROOT = Path("/tmp/skill-vs-no-skill-work")
GROK = Path.home() / ".grok" / "bin" / "grok"
SEED = 20261010
N_BOOT = 10_000

PHRASE = "ship it, or change it?"


def wilson(k: int, n: int, z: float = 1.96) -> dict:
    if n <= 0:
        return {"k": k, "n": n, "rate": None, "lo": None, "hi": None}
    p = k / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    margin = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return {
        "k": int(k),
        "n": int(n),
        "rate": p,
        "lo": max(0.0, center - margin),
        "hi": min(1.0, center + margin),
    }


def bootstrap_mean(values, seed: int = SEED, n_boot: int = N_BOOT) -> dict:
    xs = np.asarray(list(values), dtype=float)
    xs = xs[~np.isnan(xs)]
    if xs.size == 0:
        return {"n": 0, "mean": None, "lo": None, "hi": None}
    rng = np.random.default_rng(seed)
    if xs.size == 1:
        m = float(xs[0])
        return {"n": 1, "mean": m, "lo": m, "hi": m}
    idx = rng.integers(0, xs.size, size=(n_boot, xs.size))
    means = xs[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return {"n": int(xs.size), "mean": float(xs.mean()), "lo": float(lo), "hi": float(hi)}


def bootstrap_paired(diffs, seed: int = SEED, n_boot: int = N_BOOT) -> dict:
    """diffs are with-skill minus no-skill, one per task."""
    return bootstrap_mean(diffs, seed=seed, n_boot=n_boot)


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: Path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def parse_json_text(raw: str):
    """Return (obj, how) or (None, reason)."""
    if raw is None:
        return None, "missing"
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1] if "\n" in text else text
        if text.endswith("```"):
            text = text[: text.rfind("```")]
        text = text.strip()
    try:
        return json.loads(text), "whole"
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    i = 0
    while True:
        j = text.find("{", i)
        if j < 0:
            return None, "no-object"
        try:
            obj, _end = decoder.raw_decode(text, j)
        except json.JSONDecodeError:
            i = j + 1
            continue
        if isinstance(obj, dict):
            return obj, "slice"
        i = j + 1


def parse_grok_stdout(raw: str):
    if not raw or not raw.strip():
        return None
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    i = 0
    text = raw
    while True:
        j = text.find("{", i)
        if j < 0:
            return None
        try:
            obj, _end = decoder.raw_decode(text, j)
        except json.JSONDecodeError:
            i = j + 1
            continue
        if isinstance(obj, dict) and ("usage" in obj or "text" in obj):
            return obj
        i = j + 1


def execute(cmd: list[str], cwd: Path, timeout: int):
    t0 = time.monotonic()
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    timed_out = False
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            out, err = proc.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            out, err = proc.communicate()
    wall = time.monotonic() - t0
    return {
        "returncode": proc.returncode,
        "stdout": out or "",
        "stderr": err or "",
        "wall_s": wall,
        "timed_out": timed_out,
    }


def grok_cmd(prompt: str, cwd: Path, *, judge: bool) -> list[str]:
    cmd = [
        str(GROK),
        "-p",
        prompt,
        "--always-approve",
        "--output-format",
        "json",
        "--cwd",
        str(cwd),
        "-m",
        "grok-4.7",
        "--no-plan",
        "--disable-web-search",
        "--no-subagents",
        "--deny",
        "MCPTool",
        "--deny",
        "WebFetch",
        "--deny",
        "Read(/home/**)",
        "--deny",
        "Read(~/**)",
    ]
    if judge:
        cmd += [
            "--max-turns",
            "3",
            "--disallowed-tools",
            "web_search,web_fetch,task,Agent,run_terminal_cmd,search_replace,read_file,grep,list_dir",
            "--json-schema",
            json.dumps(
                {
                    "type": "object",
                    "properties": {
                        "score_a": {"type": "integer"},
                        "score_b": {"type": "integer"},
                        "reason": {"type": "string"},
                    },
                    "required": ["score_a", "score_b", "reason"],
                    "additionalProperties": False,
                }
            ),
        ]
    else:
        cmd += [
            "--max-turns",
            "16",
            "--disallowed-tools",
            "web_search,web_fetch,task,Agent",
        ]
    return cmd


def session_chat_path(cwd: Path, session_id: str) -> Path:
    enc = urllib.parse.quote(str(Path(cwd).resolve()), safe="")
    return Path.home() / ".grok" / "sessions" / enc / session_id / "chat_history.jsonl"


def extract_tool_use(cwd: Path, session_id: str | None) -> dict:
    summary = {
        "session_id": session_id,
        "tool_counts": {},
        "bash_commands": [],
        "helper_invoked": False,
        "read_skill": False,
        "colab_invoked": False,
        "log_found": False,
    }
    if not session_id:
        return summary
    path = session_chat_path(cwd, session_id)
    if not path.exists():
        return summary
    summary["log_found"] = True
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("type") != "assistant":
            continue
        for tc in obj.get("tool_calls") or []:
            name = tc.get("name") or "unknown"
            summary["tool_counts"][name] = summary["tool_counts"].get(name, 0) + 1
            args = tc.get("arguments") or ""
            if not isinstance(args, str):
                args = json.dumps(args)
            low = args.lower()
            if "colab" in name.lower() or "colab" in low or "open_colab" in low:
                summary["colab_invoked"] = True
            if name in {"run_terminal_command", "run_terminal_cmd", "bash"}:
                summary["bash_commands"].append(args[:800])
                if "title.py" in args or "chapters.py" in args:
                    summary["helper_invoked"] = True
            if "SKILL.md" in args or "skill.md" in low:
                summary["read_skill"] = True
    return summary


def append_jsonl(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def fmt_pct(rate) -> str:
    if rate is None:
        return "n/a"
    return f"{100 * rate:.1f}%"


def fmt_ci(lo, hi, *, pct=False) -> str:
    if lo is None or hi is None:
        return "n/a"
    if pct:
        return f"[{100 * lo:.1f}%, {100 * hi:.1f}%]"
    return f"[{lo:.3g}, {hi:.3g}]"


def excludes_zero(stat: dict) -> bool:
    if not stat or stat.get("lo") is None:
        return False
    return stat["lo"] > 0 or stat["hi"] < 0
