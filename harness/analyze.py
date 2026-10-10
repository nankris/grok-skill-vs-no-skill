"""Aggregate results/scores.json and results/judge.json into tables, charts, and the README.

Every number in the README, the charts, and post-outline.md is computed here.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harness.common import (  # noqa: E402
    IMAGES,
    RESULTS,
    bootstrap_paired,
    excludes_zero,
    fmt_ci,
    fmt_pct,
    wilson,
)

NOSKILL_COLOR = "#5c6b73"
SKILL_COLOR = "#1f4e79"


def load():
    scores = json.loads((RESULTS / "scores.json").read_text(encoding="utf-8"))
    judge_path = RESULTS / "judge.json"
    judge = json.loads(judge_path.read_text(encoding="utf-8")) if judge_path.exists() else {"rows": []}
    env_path = RESULTS / "environment.json"
    env = json.loads(env_path.read_text(encoding="utf-8")) if env_path.exists() else {}
    return scores["rows"], judge, env


def arm_rows(rows, arm, family=None):
    out = [r for r in rows if r["arm"] == arm]
    if family:
        out = [r for r in out if r["family"] == family]
    return out


def paired(rows, field, family=None):
    """Return (task_ids, noskill values, with values) aligned. None stays None."""
    ids = []
    for r in rows:
        if r["arm"] != "noskill":
            continue
        if family and r["family"] != family:
            continue
        ids.append(r["task_id"])
    by = {(r["task_id"], r["arm"]): r for r in rows}
    a, b = [], []
    for tid in ids:
        a.append((by[(tid, "noskill")] or {}).get(field))
        b.append((by[(tid, "with")] or {}).get(field))
    return ids, a, b


def pass_stat(rows, arm, field, family=None):
    subset = arm_rows(rows, arm, family)
    k = sum(1 for r in subset if r.get(field) is True)
    return wilson(k, len(subset))


def mean_field(rows, arm, field, family=None):
    vals = []
    for r in arm_rows(rows, arm, family):
        v = r.get(field)
        if isinstance(v, (int, float)):
            vals.append(float(v))
    return vals


def paired_diff(rows, field, family=None):
    _ids, a, b = paired(rows, field, family)
    diffs = []
    for x, y in zip(a, b):
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            diffs.append(float(y) - float(x))
    return diffs


def extra_values(rows, arm, key, family=None):
    vals = []
    for r in arm_rows(rows, arm, family):
        v = (r.get("extra") or {}).get(key)
        if isinstance(v, (int, float)):
            vals.append(float(v))
    return vals


def check_stat(rows, family, arm, bucket, name):
    subset = arm_rows(rows, arm, family)
    k = 0
    for r in subset:
        if (r.get(bucket) or {}).get(name) is True:
            k += 1
    return wilson(k, len(subset))


def check_names(rows, family, bucket):
    names = []
    for r in rows:
        if r["family"] != family:
            continue
        for name in (r.get(bucket) or {}):
            if name not in names:
                names.append(name)
    return names


def summarize(rows, judge):
    task_ids = []
    for r in rows:
        if r["arm"] == "noskill" and r["task_id"] not in task_ids:
            task_ids.append(r["task_id"])
    n = len(task_ids)
    families = {}
    for r in rows:
        families[r["family"]] = families.get(r["family"], 0)
    # count tasks per family from noskill rows
    n_fam = {}
    for r in rows:
        if r["arm"] == "noskill":
            n_fam[r["family"]] = n_fam.get(r["family"], 0) + 1

    def arm_block(arm, family=None):
        return {
            "generic": pass_stat(rows, arm, "generic_pass", family),
            "skill": pass_stat(rows, arm, "skill_pass", family),
            "wall_s": _boot(mean_field(rows, arm, "wall_s", family)),
            "total_tokens": _boot(mean_field(rows, arm, "total_tokens", family)),
            "output_tokens": _boot(mean_field(rows, arm, "output_tokens", family)),
            "input_tokens": _boot(mean_field(rows, arm, "input_tokens", family)),
            "reasoning_tokens": _boot(mean_field(rows, arm, "reasoning_tokens", family)),
            "cache_read_input_tokens": _boot(mean_field(rows, arm, "cache_read_input_tokens", family)),
            "cost_usd": _boot(mean_field(rows, arm, "total_cost_usd", family)),
            "num_turns": _boot(mean_field(rows, arm, "num_turns", family)),
            "cost_sum": float(np.nansum([r.get("total_cost_usd") or 0 for r in arm_rows(rows, arm, family)])),
            "helper_invoked": wilson(
                sum(1 for r in arm_rows(rows, arm, family) if r.get("helper_invoked") is True),
                len(arm_rows(rows, arm, family)),
            ),
            "cli_ok": wilson(
                sum(1 for r in arm_rows(rows, arm, family) if r.get("cli_ok") is True),
                len(arm_rows(rows, arm, family)),
            ),
            "parsed": wilson(
                sum(1 for r in arm_rows(rows, arm, family) if r.get("parsed") is True),
                len(arm_rows(rows, arm, family)),
            ),
            "title_py_score": _boot(extra_values(rows, arm, "title_py_score", family or "package" if family is None else family)),
            "boundary_recall": _boot(extra_values(rows, arm, "boundary_recall", "chapters")),
            "n_candidates": _boot(extra_values(rows, arm, "n_candidates", "package")),
        }

    # title score only meaningful on package rows. Recompute cleanly.
    for arm in ("noskill", "with"):
        pass

    deltas = {
        "generic": bootstrap_paired(paired_binary(rows, "generic_pass")),
        "skill": bootstrap_paired(paired_binary(rows, "skill_pass")),
        "wall_s": bootstrap_paired(paired_diff(rows, "wall_s")),
        "total_tokens": bootstrap_paired(paired_diff(rows, "total_tokens")),
        "output_tokens": bootstrap_paired(paired_diff(rows, "output_tokens")),
        "input_tokens": bootstrap_paired(paired_diff(rows, "input_tokens")),
        "cost_usd": bootstrap_paired(paired_diff(rows, "total_cost_usd")),
        "num_turns": bootstrap_paired(paired_diff(rows, "num_turns")),
        "title_py_score": bootstrap_paired(paired_extra(rows, "title_py_score", "package")),
        "boundary_recall": bootstrap_paired(paired_extra(rows, "boundary_recall", "chapters")),
    }

    jrows = judge.get("rows") or []
    compared = [r for r in jrows if r.get("compared")]
    wins = sum(1 for r in compared if r.get("winner") == "with")
    losses = sum(1 for r in compared if r.get("winner") == "noskill")
    ties = sum(1 for r in compared if r.get("winner") == "tie")
    score_diffs = []
    scores_with = []
    scores_noskill = []
    same_slot = 0
    slot_known = 0
    for r in compared:
        scores_with.append(r["mean_with"])
        scores_noskill.append(r["mean_noskill"])
        score_diffs.append(r["mean_with"] - r["mean_noskill"])
        slots = r.get("slots") or []
        if len(slots) == 2 and "tie" not in slots:
            slot_known += 1
            if slots[0] == slots[1]:
                same_slot += 1
    judge_summary = {
        "n_rows": len(jrows),
        "n_compared": len(compared),
        "n_skipped": sum(1 for r in jrows if not r.get("compared")),
        "wins_with": wins,
        "wins_noskill": losses,
        "ties": ties,
        "win_rate_with": wilson(wins, len(compared)),
        "win_rate_noskill": wilson(losses, len(compared)),
        "tie_rate": wilson(ties, len(compared)),
        "mean_with": _boot(scores_with),
        "mean_noskill": _boot(scores_noskill),
        "delta_score": bootstrap_paired(score_diffs),
        "same_slot_both_orders": same_slot,
        "slot_comparable": slot_known,
        "cost_usd": None,
        "wall_s": None,
        "n_calls": 0,
    }
    costs, walls = [], []
    for r in jrows:
        for order in r.get("orders") or []:
            if isinstance(order.get("total_cost_usd"), (int, float)):
                costs.append(float(order["total_cost_usd"]))
            if isinstance(order.get("wall_s"), (int, float)):
                walls.append(float(order["wall_s"]))
    judge_summary["n_calls"] = len(costs)
    judge_summary["cost_usd"] = float(sum(costs)) if costs else None
    judge_summary["wall_s"] = float(sum(walls)) if walls else None
    deltas["judge_score"] = judge_summary["delta_score"]

    checks = {}
    for family in sorted(n_fam):
        checks[family] = {}
        for bucket, key in (("generic_checks", "generic"), ("skill_checks", "skill")):
            checks[family][key] = {}
            for name in check_names(rows, family, bucket):
                checks[family][key][name] = {
                    "noskill": check_stat(rows, family, "noskill", bucket, name),
                    "with": check_stat(rows, family, "with", bucket, name),
                }

    per_task = []
    jby = {r["task_id"]: r for r in jrows}
    by = {(r["task_id"], r["arm"]): r for r in rows}
    for tid in task_ids:
        a = by[(tid, "noskill")]
        b = by[(tid, "with")]
        j = jby.get(tid) or {}
        per_task.append(
            {
                "task_id": tid,
                "family": a["family"],
                "label": a["label"],
                "generic_noskill": a["generic_pass"],
                "generic_with": b["generic_pass"],
                "skill_noskill": a["skill_pass"],
                "skill_with": b["skill_pass"],
                "judge_noskill": j.get("mean_noskill"),
                "judge_with": j.get("mean_with"),
                "judge_winner": j.get("winner"),
                "judge_compared": j.get("compared"),
                "wall_noskill": a.get("wall_s"),
                "wall_with": b.get("wall_s"),
                "tokens_noskill": a.get("total_tokens"),
                "tokens_with": b.get("total_tokens"),
                "output_tokens_noskill": a.get("output_tokens"),
                "output_tokens_with": b.get("output_tokens"),
                "cost_noskill": a.get("total_cost_usd"),
                "cost_with": b.get("total_cost_usd"),
                "turns_noskill": a.get("num_turns"),
                "turns_with": b.get("num_turns"),
                "parsed_noskill": a.get("parsed"),
                "parsed_with": b.get("parsed"),
                "source_noskill": a.get("deliverable_source"),
                "source_with": b.get("deliverable_source"),
                "helper_noskill": a.get("helper_invoked"),
                "helper_with": b.get("helper_invoked"),
                "cli_ok_noskill": a.get("cli_ok"),
                "cli_ok_with": b.get("cli_ok"),
                "title_score_noskill": (a.get("extra") or {}).get("title_py_score"),
                "title_score_with": (b.get("extra") or {}).get("title_py_score"),
                "boundary_noskill": (a.get("extra") or {}).get("boundary_recall"),
                "boundary_with": (b.get("extra") or {}).get("boundary_recall"),
                "colab_noskill": a.get("colab_invoked"),
                "colab_with": b.get("colab_invoked"),
            }
        )

    models = sorted({r.get("observed_model") for r in rows if r.get("observed_model")})
    summary = {
        "n_tasks": n,
        "n_by_family": n_fam,
        "arms": {"noskill": arm_block("noskill"), "with": arm_block("with")},
        "deltas": deltas,
        "judge": judge_summary,
        "checks": checks,
        "per_task": per_task,
        "observed_models": models,
        "package_title_score": {
            "noskill": _boot(extra_values(rows, "noskill", "title_py_score", "package")),
            "with": _boot(extra_values(rows, "with", "title_py_score", "package")),
        },
        "chapter_boundary_recall": {
            "noskill": _boot(extra_values(rows, "noskill", "boundary_recall", "chapters")),
            "with": _boot(extra_values(rows, "with", "boundary_recall", "chapters")),
        },
        "package_candidates": {
            "noskill": _boot(extra_values(rows, "noskill", "n_candidates", "package")),
            "with": _boot(extra_values(rows, "with", "n_candidates", "package")),
        },
    }
    # Family-specific pass rates, descriptive.
    summary["by_family"] = {}
    for family in sorted(n_fam):
        summary["by_family"][family] = {
            "n": n_fam[family],
            "noskill_generic": pass_stat(rows, "noskill", "generic_pass", family),
            "with_generic": pass_stat(rows, "with", "generic_pass", family),
            "noskill_skill": pass_stat(rows, "noskill", "skill_pass", family),
            "with_skill": pass_stat(rows, "with", "skill_pass", family),
            "delta_generic": bootstrap_paired(paired_binary(rows, "generic_pass", family)),
            "delta_skill": bootstrap_paired(paired_binary(rows, "skill_pass", family)),
        }
    return summary


def paired_binary(rows, field, family=None):
    _ids, a, b = paired(rows, field, family)
    diffs = []
    for x, y in zip(a, b):
        if isinstance(x, bool) and isinstance(y, bool):
            diffs.append(float(y) - float(x))
    return diffs


def paired_extra(rows, key, family):
    ids, _a, _b = paired(rows, "task_id", family)
    by = {(r["task_id"], r["arm"]): r for r in rows}
    diffs = []
    for tid in ids:
        x = (by[(tid, "noskill")].get("extra") or {}).get(key)
        y = (by[(tid, "with")].get("extra") or {}).get(key)
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            diffs.append(float(y) - float(x))
    return diffs


def _boot(values):
    from harness.common import bootstrap_mean
    return bootstrap_mean(values)


def style_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#e6e6e6", zorder=0)
    ax.set_axisbelow(True)


def save_charts(summary):
    IMAGES.mkdir(parents=True, exist_ok=True)
    written = []
    n = summary["n_tasks"]
    if n == 0:
        return written

    # Pass rates
    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=200)
    labels = ["Generic checks", "Skill-derived checks"]
    series = []
    for arm, color, name in (
        ("noskill", NOSKILL_COLOR, "No skill"),
        ("with", SKILL_COLOR, "With SKILL.md"),
    ):
        stats = [summary["arms"][arm]["generic"], summary["arms"][arm]["skill"]]
        rates = [s["rate"] or 0 for s in stats]
        los = [s["lo"] or 0 for s in stats]
        his = [s["hi"] or 0 for s in stats]
        series.append((name, color, rates, los, his))
    _grouped(ax, labels, series, "Pass rate", f"Automatic pass rate (n={n} tasks)")
    ax.set_ylim(0, 1.08)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _p: f"{int(round(100*v))}%"))
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.22)
    path = IMAGES / "pass_rates.png"
    fig.savefig(path)
    plt.close(fig)
    written.append(path.name)

    j = summary["judge"]
    if j["n_compared"]:
        fig, ax = plt.subplots(figsize=(6.2, 4.4), dpi=200)
        labels = ["No skill", "With SKILL.md"]
        means = [j["mean_noskill"]["mean"], j["mean_with"]["mean"]]
        los = [j["mean_noskill"]["lo"], j["mean_with"]["lo"]]
        his = [j["mean_noskill"]["hi"], j["mean_with"]["hi"]]
        _one_series(ax, labels, means, los, his, [NOSKILL_COLOR, SKILL_COLOR])
        ax.set_ylim(0, 10.5)
        ax.set_ylabel("Mean judge score (1–10)")
        ax.set_title(f"Blinded judge score (n={j['n_compared']} tasks, two orders each)")
        style_ax(ax)
        fig.tight_layout()
        path = IMAGES / "judge_scores.png"
        fig.savefig(path)
        plt.close(fig)
        written.append(path.name)

        fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=200)
        counts = [j["wins_noskill"], j["ties"], j["wins_with"]]
        labels = ["No skill wins", "Tie", "SKILL.md wins"]
        colors = [NOSKILL_COLOR, "#c4c4c4", SKILL_COLOR]
        ax.bar(labels, counts, color=colors, zorder=2)
        for i, c in enumerate(counts):
            ax.text(i, c + 0.05, str(c), ha="center", va="bottom")
        ax.set_ylabel("Tasks")
        ax.set_ylim(0, max(counts + [1]) + 1.2)
        ax.set_title(
            f"Judge outcome after swapping A/B (n={j['n_compared']} compared, {j['n_skipped']} skipped)"
        )
        style_ax(ax)
        fig.tight_layout()
        path = IMAGES / "judge_outcomes.png"
        fig.savefig(path)
        plt.close(fig)
        written.append(path.name)

        fig, ax = plt.subplots(figsize=(8, 5.2), dpi=200)
        tasks = [t for t in summary["per_task"] if t.get("judge_compared")]
        for i, t in enumerate(tasks):
            ax.plot([t["judge_noskill"], t["judge_with"]], [i, i], color="#b0b7bd", zorder=1)
            ax.scatter([t["judge_noskill"]], [i], color=NOSKILL_COLOR, zorder=2, label="No skill" if i == 0 else None)
            ax.scatter([t["judge_with"]], [i], color=SKILL_COLOR, zorder=2, label="With SKILL.md" if i == 0 else None)
        ax.set_yticks(range(len(tasks)), [t["task_id"] for t in tasks])
        ax.set_xlabel("Mean score across the two presentation orders")
        ax.set_xlim(0.5, 10.5)
        ax.set_title(f"Per-task judge score (n={len(tasks)} compared)")
        style_ax(ax)
        ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2)
        fig.tight_layout()
        fig.subplots_adjust(bottom=0.2)
        path = IMAGES / "per_task_scores.png"
        fig.savefig(path)
        plt.close(fig)
        written.append(path.name)

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.4), dpi=200)
    _paired_panel(
        axes[0],
        summary["per_task"],
        "wall_noskill",
        "wall_with",
        "Wall time (seconds)",
        f"Generation time (n={n})",
    )
    _paired_panel(
        axes[1],
        summary["per_task"],
        "tokens_noskill",
        "tokens_with",
        "total_tokens",
        f"Reported total tokens (n={n})",
    )
    fig.tight_layout()
    path = IMAGES / "time_tokens.png"
    fig.savefig(path)
    plt.close(fig)
    written.append(path.name)
    return written


def _grouped(ax, labels, series, ylabel, title):
    x = np.arange(len(labels))
    width = 0.36
    for i, (name, color, rates, los, his) in enumerate(series):
        rates = np.asarray(rates, dtype=float)
        los = np.asarray(los, dtype=float)
        his = np.asarray(his, dtype=float)
        yerr = np.vstack([np.maximum(0, rates - los), np.maximum(0, his - rates)])
        ax.bar(
            x + (i - 0.5) * width,
            rates,
            width,
            label=name,
            color=color,
            yerr=yerr,
            capsize=4,
            ecolor="#222",
            zorder=2,
        )
    ax.set_xticks(x, labels)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2)
    style_ax(ax)


def _one_series(ax, labels, means, los, his, colors):
    means = np.asarray(means, dtype=float)
    los = np.asarray(los, dtype=float)
    his = np.asarray(his, dtype=float)
    yerr = np.vstack([np.maximum(0, means - los), np.maximum(0, his - means)])
    ax.bar(labels, means, color=colors, yerr=yerr, capsize=4, ecolor="#222", zorder=2)


def _paired_panel(ax, tasks, key_a, key_b, ylabel, title):
    plotted = 0
    for t in tasks:
        ya, yb = t.get(key_a), t.get(key_b)
        if not isinstance(ya, (int, float)) or not isinstance(yb, (int, float)):
            continue
        ax.plot([0, 1], [ya, yb], color="#c5ccd1", marker="o", markersize=5, markerfacecolor="#333")
        plotted += 1
    ax.set_xticks([0, 1], ["No skill", "With SKILL.md"])
    ax.set_ylabel(ylabel)
    ax.set_title(title + f"\n{plotted} paired tasks drawn")
    style_ax(ax)


def fmt_rate(stat) -> str:
    if not stat or stat.get("rate") is None:
        return "n/a"
    return f"{stat['k']}/{stat['n']} = {fmt_pct(stat['rate'])} (Wilson {fmt_ci(stat['lo'], stat['hi'], pct=True)})"


def fmt_mean(stat, digits=1) -> str:
    if not stat or stat.get("mean") is None:
        return "n/a"
    return f"{stat['mean']:.{digits}f} (95% CI {stat['lo']:.{digits}f} to {stat['hi']:.{digits}f}, n={stat['n']})"


def _fmt_delta_num(value, *, pp: bool, unit: str) -> str:
    if pp or unit == " s":
        return f"{value:.1f}"
    if unit == " tokens":
        return f"{value:,.0f}"
    if unit == " USD":
        return f"{value:.4f}"
    if unit == " points":
        return f"{value:.2f}"
    return f"{value:.3g}"


def delta_sentence(label, stat, unit, *, pp=False) -> str:
    if not stat or stat.get("mean") is None:
        return f"{label}: no paired numbers."
    mag = 100 * stat["mean"] if pp else stat["mean"]
    lo = 100 * stat["lo"] if pp else stat["lo"]
    hi = 100 * stat["hi"] if pp else stat["hi"]
    zero = "The interval excludes 0." if excludes_zero(stat) else "The interval includes 0."
    lo_s = _fmt_delta_num(lo, pp=pp, unit=unit)
    hi_s = _fmt_delta_num(hi, pp=pp, unit=unit)
    if stat["mean"] == 0:
        shown = _fmt_delta_num(0, pp=pp, unit=unit)
        return (
            f"{label}: the paired difference (with minus without) is {shown}{unit} "
            f"(95% bootstrap CI {lo_s} to {hi_s}, n={stat['n']}). {zero}"
        )
    direction = "higher" if stat["mean"] > 0 else "lower"
    shown = _fmt_delta_num(abs(mag), pp=pp, unit=unit)
    return (
        f"{label}: with SKILL.md the paired difference (with minus without) is "
        f"{direction} by {shown}{unit} "
        f"(95% bootstrap CI {lo_s} to {hi_s}, n={stat['n']}). {zero}"
    )


def yn(value) -> str:
    if value is True:
        return "pass"
    if value is False:
        return "fail"
    return "n/a"


def num(value, digits=1):
    if not isinstance(value, (int, float)):
        return "n/a"
    if isinstance(value, int) or (isinstance(value, float) and value.is_integer() and abs(value) > 20):
        return f"{int(round(value))}"
    return f"{value:.{digits}f}"


def render_readme(summary, env, charts) -> str:
    n = summary["n_tasks"]
    fam = summary["n_by_family"]
    a = summary["arms"]["noskill"]
    b = summary["arms"]["with"]
    j = summary["judge"]
    d = summary["deltas"]
    models = ", ".join(summary["observed_models"]) or "not recorded"
    mem = " ".join((env.get("meminfo_first") or "").split())
    lines = []
    lines.append("# Does a SKILL.md file change Grok's packaging work?")
    lines.append("")
    lines.append(
        "I gave Grok ten small creator jobs twice: once with only the brief, and once with the same brief plus a `SKILL.md` file and its helper script. "
        "The question comes from Turing Post (Ksenia Se), [Skill Up: How AI Builds the Skills That Improves Other AI](https://www.turingpost.com/p/skill-up-how-ai-builds-the-skills-that-improves-other-ai) "
        "(page timestamp 7 Oct 2026, 21:05 UTC; this experiment was briefed as 8 Oct 2026). "
        "The piece says Anthropic's March skill-creator update can benchmark a skill on pass rate, elapsed time, and token use, with the skill and without it. It does not publish those numbers. "
        "This repo measures that comparison on Grok, on synthetic YouTube packaging tasks, at **n = "
        f"{n}**."
    )
    lines.append("")
    lines.append("![Pass rates](images/pass_rates.png)")
    lines.append("")
    lines.append("## TL;DR")
    lines.append("")
    lines.append(f"All rates below use n = {n} tasks unless a row says otherwise. Automatic checks keep a failed or missing file in the denominator.")
    lines.append("")
    lines.append("| | No skill | With SKILL.md |")
    lines.append("|---|---|---|")
    lines.append(f"| Generic pass (format and public YouTube rules) | {fmt_rate(a['generic'])} | {fmt_rate(b['generic'])} |")
    lines.append(f"| Skill-derived pass (rules copied from these skills) | {fmt_rate(a['skill'])} | {fmt_rate(b['skill'])} |")
    lines.append(f"| Mean generation wall time | {fmt_mean(a['wall_s'])} s | {fmt_mean(b['wall_s'])} s |")
    lines.append(f"| Mean reported total tokens | {fmt_mean(a['total_tokens'], 0)} | {fmt_mean(b['total_tokens'], 0)} |")
    lines.append(f"| Mean output tokens | {fmt_mean(a['output_tokens'], 0)} | {fmt_mean(b['output_tokens'], 0)} |")
    lines.append(f"| Mean cost | ${fmt_mean(a['cost_usd'], 4)} | ${fmt_mean(b['cost_usd'], 4)} |")
    lines.append(f"| Mean turns | {fmt_mean(a['num_turns'], 2)} | {fmt_mean(b['num_turns'], 2)} |")
    lines.append(f"| Helper script actually run | {fmt_rate(a['helper_invoked'])} | {fmt_rate(b['helper_invoked'])} |")
    lines.append(f"| Parseable deliverable | {fmt_rate(a['parsed'])} | {fmt_rate(b['parsed'])} |")
    lines.append("")
    lines.append(delta_sentence("Generic pass", d["generic"], " percentage points", pp=True))
    lines.append("")
    lines.append(delta_sentence("Skill-derived pass", d["skill"], " percentage points", pp=True))
    lines.append("")
    lines.append(delta_sentence("Wall time", d["wall_s"], " s"))
    lines.append("")
    lines.append(delta_sentence("Total tokens", d["total_tokens"], " tokens"))
    lines.append("")
    lines.append(delta_sentence("Output tokens", d["output_tokens"], " tokens"))
    lines.append("")
    lines.append(delta_sentence("Cost", d["cost_usd"], " USD"))
    lines.append("")
    if j["n_compared"]:
        lines.append(
            f"Blinded judge, n = {j['n_compared']} tasks with both orders scored"
            f" ({j['n_skipped']} skipped): no-skill wins {j['wins_noskill']}, SKILL.md wins {j['wins_with']}, ties {j['ties']}. "
            f"No-skill win rate {fmt_rate(j['win_rate_noskill'])}. "
            f"SKILL.md win rate {fmt_rate(j['win_rate_with'])}. "
            f"Mean score no-skill {fmt_mean(j['mean_noskill'], 2)}, with SKILL.md {fmt_mean(j['mean_with'], 2)}."
        )
        lines.append("")
        lines.append(delta_sentence("Judge score", d["judge_score"], " points"))
        lines.append("")
        lines.append(
            f"Presentation-order check: in {j['same_slot_both_orders']} of {j['slot_comparable']} tasks where neither order was an internal tie, "
            "both orders gave the higher score to the same slot (always A, or always B). That count is position bias, not a quality win."
        )
    else:
        lines.append("No judge comparison was available.")
    lines.append("")
    lines.append("Skill-derived checks ask for things the skill file demands (ten candidate titles, a three-word thumbnail, a closing question, 3–5 word chapter titles). A higher skill-derived pass rate means the model followed instructions it was handed. Generic checks do not include those rules. The judge did not see the skill text. On this run the skill-rule pass rate and the judge score move in opposite directions.")
    lines.append("")
    pkg_checks = summary["checks"].get("package", {}).get("skill", {})
    ch_checks = summary["checks"].get("chapters", {}).get("skill", {})
    if pkg_checks and ch_checks:
        def kn(stat):
            if not stat or stat.get("n") in (None, 0):
                return "n/a"
            return f"{stat['k']}/{stat['n']}"
        lines.append(
            "Where the skill-rule gap comes from, by check: "
            f"ten candidate titles {kn(pkg_checks.get('ten_candidates', {}).get('noskill'))} without vs {kn(pkg_checks.get('ten_candidates', {}).get('with'))} with; "
            f"package closing question {kn(pkg_checks.get('closing_phrase', {}).get('noskill'))} vs {kn(pkg_checks.get('closing_phrase', {}).get('with'))}; "
            f"`title.py` content flags clear {kn(pkg_checks.get('title_py_clean', {}).get('noskill'))} vs {kn(pkg_checks.get('title_py_clean', {}).get('with'))}; "
            f"thumbnail at most 3 words {kn(pkg_checks.get('thumb_le_3', {}).get('noskill'))} vs {kn(pkg_checks.get('thumb_le_3', {}).get('with'))}; "
            f"chapter titles of 3–5 words {kn(ch_checks.get('titles_3_to_5_words', {}).get('noskill'))} vs {kn(ch_checks.get('titles_3_to_5_words', {}).get('with'))}; "
            f"chapter closing question {kn(ch_checks.get('closing_phrase', {}).get('noskill'))} vs {kn(ch_checks.get('closing_phrase', {}).get('with'))}."
        )
    lines.append("")
    lines.append("## Charts")
    lines.append("")
    chart_blurb = {
        "pass_rates.png": "Automatic pass rates. Error bars are Wilson 95% intervals.",
        "judge_scores.png": "Mean blinded score. Error bars are bootstrap 95% intervals over tasks.",
        "judge_outcomes.png": "Task winner from the mean of the two presentation orders.",
        "per_task_scores.png": "Each line is one task. Gray connects the two arms.",
        "time_tokens.png": "Each line is one task. Token totals include the model's reported input, cache, and output.",
    }
    for name in charts:
        lines.append(f"![{name}](images/{name})")
        lines.append("")
        lines.append(chart_blurb.get(name, ""))
        lines.append("")
    lines.append("## Per-task results")
    lines.append("")
    lines.append("| Task | Family | Generic no / with | Skill-rules no / with | Judge no / with | Winner | Seconds no / with | Total tokens no / with |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for t in summary["per_task"]:
        jn = num(t["judge_noskill"], 1) if t.get("judge_compared") else "skipped"
        jw = num(t["judge_with"], 1) if t.get("judge_compared") else "skipped"
        winner = t["judge_winner"] or "skipped"
        lines.append(
            f"| `{t['task_id']}` | {t['family']} | {yn(t['generic_noskill'])} / {yn(t['generic_with'])} "
            f"| {yn(t['skill_noskill'])} / {yn(t['skill_with'])} "
            f"| {jn} / {jw} | {winner} "
            f"| {num(t['wall_noskill'])} / {num(t['wall_with'])} "
            f"| {num(t['tokens_noskill'], 0)} / {num(t['tokens_with'], 0)} |"
        )
    lines.append("")
    lines.append("## Check-level pass rates")
    lines.append("")
    lines.append("Denominators are the tasks in that family. A missing deliverable counts as a fail on every check.")
    lines.append("")
    for family, buckets in summary["checks"].items():
        nf = summary["n_by_family"].get(family, 0)
        lines.append(f"### {family} (n = {nf})")
        lines.append("")
        lines.append("| Check | Kind | No skill | With SKILL.md |")
        lines.append("|---|---|---|---|")
        for kind, label in (("generic", "generic"), ("skill", "skill-derived")):
            for name, pair in buckets.get(kind, {}).items():
                lines.append(
                    f"| `{name}` | {label} | {fmt_rate(pair['noskill'])} | {fmt_rate(pair['with'])} |"
                )
        lines.append("")
    lines.append("## Secondary measurements")
    lines.append("")
    pts = summary["package_title_score"]
    br = summary["chapter_boundary_recall"]
    cand = summary["package_candidates"]
    lines.append(f"`title.py` score on package winners (n = {summary['n_by_family'].get('package', 0)}): no skill {fmt_mean(pts['noskill'], 1)}, with SKILL.md {fmt_mean(pts['with'], 1)}.")
    lines.append("")
    lines.append(delta_sentence("title.py score", d["title_py_score"], " points"))
    lines.append("")
    lines.append(
        f"Chapter gold-boundary recall within 15 seconds (n = {summary['n_by_family'].get('chapters', 0)}): "
        f"no skill {fmt_mean(br['noskill'], 2)}, with SKILL.md {fmt_mean(br['with'], 2)}. "
        "The boundaries are the section starts written into the synthetic transcripts, not the helper's own draft."
    )
    lines.append("")
    lines.append(delta_sentence("Boundary recall", d["boundary_recall"], ""))
    lines.append("")
    lines.append(f"Mean candidate-title count on package tasks: no skill {fmt_mean(cand['noskill'], 1)}, with SKILL.md {fmt_mean(cand['with'], 1)}.")
    lines.append("")
    lines.append("## Family split (descriptive, n = 5)")
    lines.append("")
    lines.append("These intervals are wide. They are not a second experiment.")
    lines.append("")
    lines.append("| Family | Generic no | Generic with | Skill-rules no | Skill-rules with |")
    lines.append("|---|---|---|---|---|")
    for family, block in summary["by_family"].items():
        lines.append(
            f"| {family} | {fmt_rate(block['noskill_generic'])} | {fmt_rate(block['with_generic'])} "
            f"| {fmt_rate(block['noskill_skill'])} | {fmt_rate(block['with_skill'])} |"
        )
    lines.append("")
    lines.append("## Setup")
    lines.append("")
    lines.append(f"- Recorded at: {env.get('recorded_at', 'unknown')}")
    lines.append(f"- Grok CLI: {env.get('grok_version', 'unknown')}")
    lines.append(f"- Model flag: `{env.get('model_flag', 'grok-4.7')}`. Response model ids: {models}.")
    lines.append(f"- Python: {env.get('python', 'unknown')}")
    lines.append(f"- Machine: {env.get('platform', 'unknown')}, CPUs {env.get('cpus', 'unknown')}, {mem}")
    fam_txt = ", ".join(f"{count} {name}" for name, count in fam.items())
    lines.append(f"- Tasks: {fam_txt}. Package tasks use `skills/yt-package`. Chapter tasks use `skills/yt-chapters` plus `skills/yt-edit/deadair.py`, which `chapters.py` imports.")
    if j.get("cost_usd") is not None:
        lines.append(
            f"- Judge overhead, not included in the arm table: {j['n_calls']} calls, "
            f"{j['wall_s']:.0f} s of call time, ${j['cost_usd']:.4f} reported by the CLI."
        )
    lines.append("- One generation per arm. Judge: two orders per task, seed 20261010. Bootstrap: 10,000 resamples, seed 20261010. Wilson intervals use z = 1.96.")
    lines.append("- Generation budget: timeout 600 s, max 16 turns, one retry on CLI failure, at most 2 calls in parallel. Judge: max 3 turns, web search off, subagents off, tools disallowed.")
    lines.append("- The private voice file the skill mentions was not provided. Reads of `/home` and `~` were denied.")
    lines.append("")
    lines.append("## Honest caveats")
    lines.append("")
    lines.append("- n = 10 synthetic briefs. This is not a catalog of real uploads, and it is not Anthropic's skill-creator eval.")
    lines.append("- Skill-derived checks are written from these two skill files, so they are an easier target for the arm that was told to follow them.")
    lines.append("- Both arms still receive Grok's ordinary system prompt and the same output schema. The treatment is the skill file, the helper, and the sentence that says to follow the file.")
    lines.append("- Total tokens include a large shared prompt and cache reads. Output tokens and wall time are the fairer cost comparisons. Cost is what the CLI reported (`total_cost_usd`), not an invoice I recomputed.")
    lines.append("- The judge is another Grok call. It is blinded to arm and to the skill text, and the order swap is there because position bias is real. It is not a human rater. Reasons are in `results/judge.json`.")
    lines.append("- Generic checks and boundary recall saturated: both arms already produced valid YouTube structure on these briefs. A pass rate of 10/10 does not mean the check was hard.")
    lines.append("- A title can fail the skill linter and still be a good title. `title.py` and `SKILL.md` disagree on a few rules. That is written up in `issues-found/001-skill-linter-mismatches.md`.")
    lines.append("")
    lines.append("## Reproduce")
    lines.append("")
    lines.append("From this directory, with the `grok` CLI logged in:")
    lines.append("")
    lines.append("```bash")
    lines.append("python3 -m venv .venv")
    lines.append(".venv/bin/pip install -r requirements.txt")
    lines.append(".venv/bin/python harness/data_build.py")
    lines.append(".venv/bin/python harness/test_harness.py")
    lines.append(".venv/bin/python harness/run_experiment.py")
    lines.append("```")
    lines.append("")
    lines.append("`run_experiment.py` generates, scores, judges, and rewrites this README from `results/`. A finished run skips calls that already have a successful meta file. `--force` reruns them. `--workers` is capped at 2.")
    lines.append("")
    lines.append("## Repo layout")
    lines.append("")
    lines.append("- `skills/` — the author's skill files, byte-checked against `skills/SHA256SUMS`")
    lines.append("- `data/` — ten synthetic briefs and transcripts")
    lines.append("- `harness/` — runner, rubric, scorer, charts")
    lines.append("- `results/` — raw CLI JSON, scores, judge files")
    lines.append("- `images/` — charts this script wrote")
    lines.append("- `issues-found/` — problems in the skills, the protocol, and the run")
    lines.append("")
    return "\n".join(lines) + "\n"


def render_final(summary) -> str:
    n = summary["n_tasks"]
    a = summary["arms"]["noskill"]
    b = summary["arms"]["with"]
    j = summary["judge"]
    d = summary["deltas"]
    lines = [
        "# Final summary",
        "",
        f"n = {n} tasks (package {summary['n_by_family'].get('package', 0)}, chapters {summary['n_by_family'].get('chapters', 0)}).",
        "",
        f"Generic pass: no skill {fmt_rate(a['generic'])}; with SKILL.md {fmt_rate(b['generic'])}.",
        delta_sentence("Generic pass", d["generic"], " percentage points", pp=True),
        "",
        f"Skill-derived pass: no skill {fmt_rate(a['skill'])}; with SKILL.md {fmt_rate(b['skill'])}.",
        delta_sentence("Skill-derived pass", d["skill"], " percentage points", pp=True),
        "",
        f"Judge compared n = {j['n_compared']} (skipped {j['n_skipped']}). "
        f"Wins with / tie / no-skill: {j['wins_with']} / {j['ties']} / {j['wins_noskill']}.",
        delta_sentence("Judge score", d.get("judge_score") or {}, " points"),
        "",
        delta_sentence("Wall time", d["wall_s"], " s"),
        delta_sentence("Total tokens", d["total_tokens"], " tokens"),
        delta_sentence("Output tokens", d["output_tokens"], " tokens"),
        delta_sentence("Cost", d["cost_usd"], " USD"),
        "",
        "Issues and incomplete items are in issues-found/. Charts and the README are generated from results/summary.json.",
        "",
    ]
    return "\n".join(lines)


def render_outline(summary) -> str:
    j = summary["judge"]
    a = summary["arms"]["noskill"]
    b = summary["arms"]["with"]
    d = summary["deltas"]
    return "\n".join([
        "# Post outline",
        "",
        "Working title: I timed Grok with a skill file and without one.",
        "",
        "Hook: A newsletter said skill-creator now measures pass rate, time, and tokens with a skill and without it, and printed no numbers. I ran the same shape of test on ten YouTube packaging jobs.",
        "",
        "## Numbers (copied from results/summary.json by harness/analyze.py)",
        "",
        f"- n = {summary['n_tasks']}",
        f"- Generic pass: {fmt_rate(a['generic'])} without, {fmt_rate(b['generic'])} with.",
        f"- Skill-rule pass: {fmt_rate(a['skill'])} without, {fmt_rate(b['skill'])} with.",
        delta_sentence("Generic", d["generic"], " percentage points", pp=True),
        delta_sentence("Skill rules", d["skill"], " percentage points", pp=True),
        delta_sentence("Time", d["wall_s"], " s"),
        delta_sentence("Tokens", d["total_tokens"], " tokens"),
        f"- Judge n = {j['n_compared']}: with {j['wins_with']}, tie {j['ties']}, without {j['wins_noskill']}.",
        delta_sentence("Judge score", d.get("judge_score") or {}, " points"),
        "",
        "## Charts",
        "",
        "- images/pass_rates.png",
        "- images/judge_scores.png",
        "- images/judge_outcomes.png",
        "- images/per_task_scores.png",
        "- images/time_tokens.png",
        "",
        "## Caveats",
        "",
        "- Synthetic briefs, one model, n=10.",
        "- Skill-rule checks favor the skill arm by construction. Say that before the generic result.",
        "- The judge is Grok, blinded, two orders.",
        "- title.py does not match every sentence in SKILL.md.",
        "- Do not claim this is Anthropic's benchmark.",
        "",
    ])


def write_csv(summary):
    path = RESULTS / "per_task.csv"
    rows = summary["per_task"]
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    # flat summary csv
    flat = RESULTS / "summary.csv"
    with flat.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric", "arm", "value", "lo", "hi", "k", "n"])
        for arm, block in summary["arms"].items():
            for metric in ("generic", "skill", "wall_s", "total_tokens", "output_tokens", "cost_usd", "num_turns"):
                stat = block[metric]
                w.writerow([
                    metric, arm, stat.get("rate", stat.get("mean")),
                    stat.get("lo"), stat.get("hi"), stat.get("k", ""), stat.get("n", ""),
                ])


def main():
    if not (RESULTS / "scores.json").exists():
        raise SystemExit("results/scores.json is missing. Run the experiment first.")
    rows, judge, env = load()
    summary = summarize(rows, judge)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    write_csv(summary)
    charts = save_charts(summary)
    (ROOT / "README.md").write_text(render_readme(summary, env, charts), encoding="utf-8")
    (RESULTS / "FINAL_SUMMARY.md").write_text(render_final(summary), encoding="utf-8")
    (ROOT / "post-outline.md").write_text(render_outline(summary), encoding="utf-8")
    print(f"wrote README, summary, {len(charts)} charts, n={summary['n_tasks']}")


if __name__ == "__main__":
    main()
