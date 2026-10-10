"""Generate, score, and judge. Resumes from results/meta and results/raw.

At most two Grok calls run at once. A call that times out, exits non-zero, or
returns unparseable CLI JSON is retried once.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.common import (  # noqa: E402
    DATA,
    RAW,
    RESULTS,
    SEED,
    WORK_ROOT,
    append_jsonl,
    execute,
    extract_tool_use,
    grok_cmd,
    parse_grok_stdout,
    parse_json_text,
    write_json,
)
from harness.prompts import generation_prompt, judge_prompt  # noqa: E402
from harness.score import (  # noqa: E402
    chapters_draft,
    extract_deliverable,
    looks_like_schema,
    score_chapters,
    score_package,
    shape_ok,
)

print_lock = threading.Lock()


def log(msg: str) -> None:
    with print_lock:
        print(msg, flush=True)


def load_tasks(only: list[str] | None) -> list[dict]:
    tasks = json.loads((DATA / "tasks.json").read_text(encoding="utf-8"))
    if only:
        want = set(only)
        tasks = [t for t in tasks if t["id"] in want]
        missing = want - {t["id"] for t in tasks}
        if missing:
            raise SystemExit(f"unknown task id: {sorted(missing)}")
    return tasks


def prepare_workspace(task: dict, arm: str) -> Path:
    base = WORK_ROOT / f"{task['id']}__{arm}"
    if base.exists():
        shutil.rmtree(base)
    if task["family"] == "chapters" and arm == "with":
        cwd = base / "work"
        cwd.mkdir(parents=True)
        edit = base / "yt-edit"
        edit.mkdir()
        shutil.copy(ROOT / "skills" / "yt-edit" / "deadair.py", edit / "deadair.py")
        shutil.copy(ROOT / "skills" / "yt-chapters" / "chapters.py", cwd / "chapters.py")
        shutil.copy(ROOT / "skills" / "yt-chapters" / "SKILL.md", cwd / "SKILL.md")
    elif arm == "with":
        cwd = base
        cwd.mkdir(parents=True)
        shutil.copy(ROOT / "skills" / "yt-package" / "title.py", cwd / "title.py")
        shutil.copy(ROOT / "skills" / "yt-package" / "SKILL.md", cwd / "SKILL.md")
    else:
        cwd = base
        cwd.mkdir(parents=True)
    shutil.copy(ROOT / task["task_md"], cwd / "TASK.md")
    if task.get("srt"):
        shutil.copy(ROOT / task["srt"], cwd / "transcript.srt")
    return cwd


def meta_path(key: str) -> Path:
    return RESULTS / "meta" / f"{key}.json"


def call_grok(prompt: str, cwd: Path, *, judge: bool, key: str, timeout: int) -> dict:
    """Run Grok, retry once on CLI failure. Save every attempt under results/raw."""
    attempts = []
    kept = None
    for n in (1, 2):
        log(f"  start {key} try {n}")
        cmd = grok_cmd(prompt, cwd, judge=judge)
        result = execute(cmd, cwd, timeout)
        parsed = parse_grok_stdout(result["stdout"])
        ok = (
            not result["timed_out"]
            and result["returncode"] == 0
            and isinstance(parsed, dict)
            and "usage" in parsed
        )
        raw_name = f"{key}__try{n}.json"
        (RAW / raw_name).write_text(result["stdout"] or "", encoding="utf-8")
        err_path = RAW / f"{key}__try{n}.stderr.txt"
        if result["stderr"]:
            err_path.write_text(result["stderr"], encoding="utf-8")
        rec = {
            "try": n,
            "ok": ok,
            "returncode": result["returncode"],
            "timed_out": result["timed_out"],
            "wall_s": result["wall_s"],
            "stderr_tail": (result["stderr"] or "")[-1500:],
            "raw": f"results/raw/{raw_name}",
        }
        attempts.append(rec)
        if ok:
            kept = parsed
            shutil.copy(RAW / raw_name, RAW / f"{key}.json")
            break
        append_jsonl(
            RESULTS / "failures.jsonl",
            {"key": key, "try": n, "timed_out": result["timed_out"], "returncode": result["returncode"],
             "stderr_tail": rec["stderr_tail"]},
        )
        log(f"  FAIL {key} try {n} timeout={result['timed_out']} code={result['returncode']}")
    return {"attempts": attempts, "kept": kept, "cli_ok": kept is not None}


def collect_deliverable(cwd: Path, family: str, kept: dict | None) -> tuple[dict | None, str, str]:
    md = ""
    md_path = cwd / "output.md"
    if md_path.exists():
        md = md_path.read_text(encoding="utf-8", errors="replace")
    obj = None
    source = "missing"
    file_path = cwd / "output.json"
    if file_path.exists():
        parsed, _how = parse_json_text(file_path.read_text(encoding="utf-8", errors="replace"))
        if isinstance(parsed, dict) and shape_ok(family, parsed) and not looks_like_schema(family, parsed):
            obj = parsed
            source = "file"
    if obj is None and kept is not None:
        recovered = extract_deliverable(kept.get("text") or "", family)
        if recovered is not None:
            obj = recovered
            source = "recovered_text"
    return obj, source, md


def run_one_generation(task: dict, arm: str, timeout: int, force: bool) -> dict:
    key = f"{task['id']}__{arm}"
    dest = meta_path(key)
    if dest.exists() and not force:
        prior = json.loads(dest.read_text(encoding="utf-8"))
        if prior.get("cli_ok"):
            log(f"skip {key} (already ok)")
            return prior
    prompt = generation_prompt(task["family"], arm)
    (RESULTS / "prompts").mkdir(parents=True, exist_ok=True)
    (RESULTS / "prompts" / f"{key}.txt").write_text(prompt, encoding="utf-8")
    cwd = prepare_workspace(task, arm)
    called = call_grok(prompt, cwd, judge=False, key=key, timeout=timeout)
    kept = called["kept"]
    obj, source, md = collect_deliverable(cwd, task["family"], kept)
    deliv = RESULTS / "deliverables" / key
    deliv.mkdir(parents=True, exist_ok=True)
    if obj is not None:
        (deliv / "output.json").write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    elif (cwd / "output.json").exists():
        shutil.copy(cwd / "output.json", deliv / "output.json")
    if (cwd / "output.md").exists():
        shutil.copy(cwd / "output.md", deliv / "output.md")
    else:
        (deliv / "output.md").write_text(md, encoding="utf-8")
    usage = (kept or {}).get("usage") or {}
    model_usage = (kept or {}).get("modelUsage") or {}
    observed = next(iter(model_usage), None)
    session_id = (kept or {}).get("sessionId")
    tools = extract_tool_use(cwd, session_id) if called["cli_ok"] else extract_tool_use(cwd, session_id)
    walls = [a["wall_s"] for a in called["attempts"]]
    kept_wall = next((a["wall_s"] for a in called["attempts"] if a["ok"]), walls[-1] if walls else None)
    meta = {
        "task_id": task["id"],
        "arm": arm,
        "family": task["family"],
        "label": task["label"],
        "cli_ok": called["cli_ok"],
        "n_attempts": len(called["attempts"]),
        "attempts": called["attempts"],
        "wall_s": kept_wall,
        "wall_s_all_attempts": sum(walls) if walls else None,
        "usage": usage,
        "num_turns": (kept or {}).get("num_turns"),
        "total_cost_usd": (kept or {}).get("total_cost_usd"),
        "stop_reason": (kept or {}).get("stopReason"),
        "session_id": session_id,
        "observed_model": observed,
        "deliverable_source": source,
        "tool_use": tools,
        "text_chars": len((kept or {}).get("text") or ""),
    }
    write_json(dest, meta)
    log(f"done {key} cli_ok={meta['cli_ok']} source={source} wall={kept_wall:.1f}s turns={meta['num_turns']}"
        if kept_wall is not None else f"done {key} cli_ok={meta['cli_ok']} source={source}")
    return meta


def source_text(task: dict) -> str:
    text = (ROOT / task["task_md"]).read_text(encoding="utf-8")
    if task.get("srt"):
        text += "\n\n" + (ROOT / task["srt"]).read_text(encoding="utf-8")
    return text


def score_all(tasks: list[dict]) -> dict:
    drafts = {}
    for task in tasks:
        if task["family"] != "chapters":
            continue
        draft = chapters_draft(ROOT / task["srt"], target=8)
        drafts[task["id"]] = draft
    write_json(RESULTS / "chapter_drafts.json", drafts)
    rows = []
    for task in tasks:
        source = source_text(task)
        draft_titles = None
        if task["family"] == "chapters":
            draft = drafts.get(task["id"]) or {}
            draft_titles = [c.get("draft_title", "") for c in draft.get("chapters") or []]
        for arm in ("noskill", "with"):
            key = f"{task['id']}__{arm}"
            meta = {}
            mp = meta_path(key)
            if mp.exists():
                meta = json.loads(mp.read_text(encoding="utf-8"))
            deliv = RESULTS / "deliverables" / key
            obj = None
            md = ""
            if (deliv / "output.json").exists():
                parsed, _how = parse_json_text((deliv / "output.json").read_text(encoding="utf-8", errors="replace"))
                if isinstance(parsed, dict) and not looks_like_schema(task["family"], parsed):
                    obj = parsed
            if (deliv / "output.md").exists():
                md = (deliv / "output.md").read_text(encoding="utf-8", errors="replace")
            if task["family"] == "package":
                scored = score_package(obj, (ROOT / task["task_md"]).read_text(encoding="utf-8"), md)
            else:
                scored = score_chapters(
                    obj,
                    (ROOT / task["srt"]).read_text(encoding="utf-8"),
                    float(task["duration_s"]),
                    task["gold_starts"],
                    md,
                    draft_titles,
                )
            usage = meta.get("usage") or {}
            tools = meta.get("tool_use") or {}
            rows.append(
                {
                    "task_id": task["id"],
                    "arm": arm,
                    "family": task["family"],
                    "label": task["label"],
                    "parsed": scored["parsed"],
                    "generic_pass": scored["generic_pass"],
                    "skill_pass": scored["skill_pass"],
                    "generic_checks": scored["generic_checks"],
                    "skill_checks": scored["skill_checks"],
                    "extra": scored["extra"],
                    "error": scored["error"],
                    "deliverable_source": meta.get("deliverable_source"),
                    "cli_ok": meta.get("cli_ok"),
                    "n_attempts": meta.get("n_attempts"),
                    "wall_s": meta.get("wall_s"),
                    "wall_s_all_attempts": meta.get("wall_s_all_attempts"),
                    "num_turns": meta.get("num_turns"),
                    "total_cost_usd": meta.get("total_cost_usd"),
                    "input_tokens": usage.get("input_tokens"),
                    "output_tokens": usage.get("output_tokens"),
                    "reasoning_tokens": usage.get("reasoning_tokens"),
                    "cache_read_input_tokens": usage.get("cache_read_input_tokens"),
                    "cache_creation_input_tokens": usage.get("cache_creation_input_tokens"),
                    "total_tokens": usage.get("total_tokens"),
                    "observed_model": meta.get("observed_model"),
                    "stop_reason": meta.get("stop_reason"),
                    "helper_invoked": tools.get("helper_invoked"),
                    "read_skill": tools.get("read_skill"),
                    "colab_invoked": tools.get("colab_invoked"),
                    "tool_counts": tools.get("tool_counts"),
                    "session_id": meta.get("session_id"),
                }
            )
    payload = {"rows": rows}
    write_json(RESULTS / "scores.json", payload)
    log(f"scored {len(rows)} arm-rows")
    return payload


def view_for_judge(family: str, obj: dict) -> str:
    if family == "package":
        w = obj.get("winner") or {}
        return (
            f"Title: {(w.get('title') or '').strip()}\n"
            f"Thumbnail text: {(w.get('thumbnail_text') or '').strip()}\n"
            f"Thumbnail brief: {(w.get('thumbnail_brief') or '').strip()}\n"
            f"Description:\n{(w.get('description') or '').strip()}\n"
        )
    lines = []
    for row in obj.get("chapters") or []:
        if isinstance(row, dict):
            lines.append(f"{str(row.get('timestamp') or '').strip()} {str(row.get('title') or '').strip()}".rstrip())
    return "\n".join(lines) + "\n"


def load_deliverable(task: dict, arm: str):
    path = RESULTS / "deliverables" / f"{task['id']}__{arm}" / "output.json"
    if not path.exists():
        return None
    obj, _how = parse_json_text(path.read_text(encoding="utf-8", errors="replace"))
    if not shape_ok(task["family"], obj) or looks_like_schema(task["family"], obj):
        return None
    return obj


def assignment_map(tasks: list[dict]) -> dict:
    """Randomize from the full task list so a one-task pilot does not change later order."""
    path = RESULTS / "judge_assignment.json"
    full = json.loads((DATA / "tasks.json").read_text(encoding="utf-8"))
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))
        have = set((existing.get("tasks") or {}))
        if have >= {t["id"] for t in full}:
            return existing
    import random
    rng = random.Random(SEED)
    mapping = {t["id"]: {"skill_is_a_on_first": bool(rng.choice([True, False]))} for t in full}
    payload = {"seed": SEED, "tasks": mapping}
    write_json(path, payload)
    return payload


def parse_judge_scores(kept: dict | None):
    if not kept:
        return None
    text = kept.get("text") or ""
    obj, _how = parse_json_text(text)
    if not isinstance(obj, dict):
        obj = extract_deliverable_scores(text)
    if not isinstance(obj, dict):
        return None
    try:
        a = int(obj["score_a"])
        b = int(obj["score_b"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (1 <= a <= 10 and 1 <= b <= 10):
        return None
    reason = obj.get("reason")
    if not isinstance(reason, str):
        reason = ""
    return {"score_a": a, "score_b": b, "reason": reason}


def extract_deliverable_scores(text: str):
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
        if isinstance(obj, dict) and "score_a" in obj and "score_b" in obj:
            found = obj
        i = j + 1


def run_one_judge(task, order: int, skill_is_a: bool, timeout: int, force: bool) -> dict:
    key = f"judge__{task['id']}__order{order}"
    dest = meta_path(key)
    if dest.exists() and not force:
        prior = json.loads(dest.read_text(encoding="utf-8"))
        if prior.get("ok"):
            log(f"skip {key}")
            return prior
    noskill = load_deliverable(task, "noskill")
    skilled = load_deliverable(task, "with")
    if noskill is None or skilled is None:
        meta = {"task_id": task["id"], "order": order, "ok": False, "skip_reason": "missing deliverable"}
        write_json(dest, meta)
        return meta
    text_skill = view_for_judge(task["family"], skilled)
    text_plain = view_for_judge(task["family"], noskill)
    text_a = text_skill if skill_is_a else text_plain
    text_b = text_plain if skill_is_a else text_skill
    prompt = judge_prompt(task["family"], source_text(task), text_a, text_b)
    (RESULTS / "prompts").mkdir(parents=True, exist_ok=True)
    (RESULTS / "prompts" / f"{key}.txt").write_text(prompt, encoding="utf-8")
    view_dir = RESULTS / "judge_views"
    view_dir.mkdir(parents=True, exist_ok=True)
    (view_dir / f"{task['id']}__order{order}.md").write_text(
        f"skill_is_a: {skill_is_a}\n\n## A\n{text_a}\n## B\n{text_b}\n",
        encoding="utf-8",
    )
    cwd = WORK_ROOT / "judge" / f"{task['id']}__order{order}"
    if cwd.exists():
        shutil.rmtree(cwd)
    cwd.mkdir(parents=True)
    called = call_grok(prompt, cwd, judge=True, key=key, timeout=timeout)
    scores = parse_judge_scores(called["kept"])
    walls = [a["wall_s"] for a in called["attempts"]]
    kept_wall = next((a["wall_s"] for a in called["attempts"] if a["ok"]), walls[-1] if walls else None)
    usage = (called["kept"] or {}).get("usage") or {}
    meta = {
        "task_id": task["id"],
        "order": order,
        "skill_is_a": skill_is_a,
        "ok": scores is not None,
        "scores": scores,
        "cli_ok": called["cli_ok"],
        "n_attempts": len(called["attempts"]),
        "attempts": called["attempts"],
        "wall_s": kept_wall,
        "usage": usage,
        "num_turns": (called["kept"] or {}).get("num_turns"),
        "total_cost_usd": (called["kept"] or {}).get("total_cost_usd"),
        "session_id": (called["kept"] or {}).get("sessionId"),
    }
    if scores is not None:
        if skill_is_a:
            meta["score_with"] = scores["score_a"]
            meta["score_noskill"] = scores["score_b"]
        else:
            meta["score_with"] = scores["score_b"]
            meta["score_noskill"] = scores["score_a"]
    write_json(dest, meta)
    log(f"done {key} ok={meta['ok']} wall={kept_wall}")
    return meta


def judge_all(tasks: list[dict], timeout: int, force: bool, workers: int) -> dict:
    mapping = assignment_map(tasks)
    jobs = []
    for task in tasks:
        flag = mapping["tasks"][task["id"]]["skill_is_a_on_first"]
        jobs.append((task, 1, flag))
        jobs.append((task, 2, not flag))
    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(run_one_judge, t, order, flag, timeout, force) for t, order, flag in jobs]
        for fut in as_completed(futs):
            results.append(fut.result())
    by_task = {}
    for task in tasks:
        orders = [r for r in results if r["task_id"] == task["id"]]
        orders.sort(key=lambda r: r["order"])
        ok_orders = [r for r in orders if r.get("ok")]
        row = {"task_id": task["id"], "family": task["family"], "orders": orders}
        if len(ok_orders) < 2:
            row["compared"] = False
            row["skip_reason"] = "judge presentation missing or out of range"
            row["winner"] = None
            row["mean_with"] = None
            row["mean_noskill"] = None
        else:
            row["compared"] = True
            row["mean_with"] = sum(r["score_with"] for r in ok_orders) / len(ok_orders)
            row["mean_noskill"] = sum(r["score_noskill"] for r in ok_orders) / len(ok_orders)
            if row["mean_with"] > row["mean_noskill"]:
                row["winner"] = "with"
            elif row["mean_with"] < row["mean_noskill"]:
                row["winner"] = "noskill"
            else:
                row["winner"] = "tie"
            # position agreement on the raw A/B slot
            slots = []
            for r in ok_orders:
                a, b = r["scores"]["score_a"], r["scores"]["score_b"]
                slots.append("A" if a > b else "B" if b > a else "tie")
            row["slots"] = slots
        by_task[task["id"]] = row
    payload = {"seed": mapping.get("seed", SEED), "rows": [by_task[t["id"]] for t in tasks]}
    write_json(RESULTS / "judge.json", payload)
    return payload


def write_environment() -> None:
    ver = subprocess.run([str(Path.home() / ".grok" / "bin" / "grok"), "--version"], capture_output=True, text=True)
    mem = ""
    try:
        mem = Path("/proc/meminfo").read_text(encoding="utf-8").splitlines()[0]
    except OSError:
        mem = ""
    env = {
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "grok_version": (ver.stdout or ver.stderr or "").strip(),
        "model_flag": "grok-4.7",
        "python": sys.version,
        "platform": platform.platform(),
        "cpus": os_cpu(),
        "meminfo_first": mem,
    }
    write_json(RESULTS / "environment.json", env)


def os_cpu() -> int | None:
    try:
        return len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        return os.cpu_count()


def generate_all(tasks, timeout, force, workers) -> None:
    jobs = [(t, arm) for t in tasks for arm in ("noskill", "with")]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(run_one_generation, t, arm, timeout, force) for t, arm in jobs]
        for fut in as_completed(futs):
            fut.result()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["all", "generate", "score", "judge", "analyze"], default="all")
    parser.add_argument("--only", action="append", default=None)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.workers < 1 or args.workers > 2:
        raise SystemExit("workers must be 1 or 2")
    RESULTS.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    (RESULTS / "meta").mkdir(parents=True, exist_ok=True)
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    if not (DATA / "tasks.json").exists():
        raise SystemExit("data/tasks.json missing. Run: python harness/data_build.py")
    tasks = load_tasks(args.only)
    write_environment()
    if args.phase in {"all", "generate"}:
        generate_all(tasks, args.timeout, args.force, args.workers)
    if args.phase in {"all", "score"}:
        # Score the full task list unless this invocation is a one-task pilot.
        score_all(tasks if args.only else load_tasks(None))
    if args.phase in {"all", "judge"}:
        judge_tasks = tasks if args.only else load_tasks(None)
        judge_all(judge_tasks, args.timeout, args.force, args.workers)
    if args.phase in {"all", "analyze"}:
        from harness.analyze import main as analyze_main
        analyze_main()


if __name__ == "__main__":
    main()
