# Does a SKILL.md file change Grok's packaging work?

I gave Grok ten small creator jobs twice: once with only the brief, and once with the same brief plus a `SKILL.md` file and its helper script. The question comes from Turing Post (Ksenia Se), [Skill Up: How AI Builds the Skills That Improves Other AI](https://www.turingpost.com/p/skill-up-how-ai-builds-the-skills-that-improves-other-ai) (page timestamp 7 Oct 2026, 21:05 UTC; this experiment was briefed as 8 Oct 2026). The piece says Anthropic's March skill-creator update can benchmark a skill on pass rate, elapsed time, and token use, with the skill and without it. It does not publish those numbers. This repo measures that comparison on Grok, on synthetic YouTube packaging tasks, at **n = 10**.

![Pass rates](images/pass_rates.png)

## TL;DR

All rates below use n = 10 tasks unless a row says otherwise. Automatic checks keep a failed or missing file in the denominator.

| | No skill | With SKILL.md |
|---|---|---|
| Generic pass (format and public YouTube rules) | 10/10 = 100.0% (Wilson [72.2%, 100.0%]) | 10/10 = 100.0% (Wilson [72.2%, 100.0%]) |
| Skill-derived pass (rules copied from these skills) | 0/10 = 0.0% (Wilson [0.0%, 27.8%]) | 9/10 = 90.0% (Wilson [59.6%, 98.2%]) |
| Mean generation wall time | 129.3 (95% CI 115.6 to 143.2, n=10) s | 248.2 (95% CI 163.8 to 348.6, n=10) s |
| Mean reported total tokens | 106500 (95% CI 95498 to 117661, n=10) | 172008 (95% CI 132021 to 214810, n=10) |
| Mean output tokens | 10286 (95% CI 9589 to 10909, n=10) | 16849 (95% CI 12089 to 22070, n=10) |
| Mean cost | $0.0558 (95% CI 0.0512 to 0.0604, n=10) | $0.0891 (95% CI 0.0665 to 0.1142, n=10) |
| Mean turns | 5.00 (95% CI 4.60 to 5.40, n=10) | 6.30 (95% CI 5.60 to 7.10, n=10) |
| Helper script actually run | 0/10 = 0.0% (Wilson [0.0%, 27.8%]) | 10/10 = 100.0% (Wilson [72.2%, 100.0%]) |
| Parseable deliverable | 10/10 = 100.0% (Wilson [72.2%, 100.0%]) | 10/10 = 100.0% (Wilson [72.2%, 100.0%]) |

Generic pass: the paired difference (with minus without) is 0.0 percentage points (95% bootstrap CI 0.0 to 0.0, n=10). The interval includes 0.

Skill-derived pass: with SKILL.md the paired difference (with minus without) is higher by 90.0 percentage points (95% bootstrap CI 70.0 to 100.0, n=10). The interval excludes 0.

Wall time: with SKILL.md the paired difference (with minus without) is higher by 118.9 s (95% bootstrap CI 41.5 to 210.2, n=10). The interval excludes 0.

Total tokens: with SKILL.md the paired difference (with minus without) is higher by 65,508 tokens (95% bootstrap CI 24,378 to 105,882, n=10). The interval excludes 0.

Output tokens: with SKILL.md the paired difference (with minus without) is higher by 6,563 tokens (95% bootstrap CI 1,909 to 11,783, n=10). The interval excludes 0.

Cost: with SKILL.md the paired difference (with minus without) is higher by 0.0333 USD (95% bootstrap CI 0.0121 to 0.0556, n=10). The interval excludes 0.

Blinded judge, n = 10 tasks with both orders scored (0 skipped): no-skill wins 8, SKILL.md wins 1, ties 1. No-skill win rate 8/10 = 80.0% (Wilson [49.0%, 94.3%]). SKILL.md win rate 1/10 = 10.0% (Wilson [1.8%, 40.4%]). Mean score no-skill 8.85 (95% CI 8.45 to 9.20, n=10), with SKILL.md 8.20 (95% CI 7.85 to 8.55, n=10).

Judge score: with SKILL.md the paired difference (with minus without) is lower by 0.65 points (95% bootstrap CI -1.15 to -0.05, n=10). The interval excludes 0.

Presentation-order check: in 1 of 8 tasks where neither order was an internal tie, both orders gave the higher score to the same slot (always A, or always B). That count is position bias, not a quality win.

Skill-derived checks ask for things the skill file demands (ten candidate titles, a three-word thumbnail, a closing question, 3–5 word chapter titles). A higher skill-derived pass rate means the model followed instructions it was handed. Generic checks do not include those rules. The judge did not see the skill text. On this run the skill-rule pass rate and the judge score move in opposite directions.

Where the skill-rule gap comes from, by check: ten candidate titles 0/5 without vs 5/5 with; package closing question 0/5 vs 5/5; `title.py` content flags clear 4/5 vs 5/5; thumbnail at most 3 words 5/5 vs 5/5; chapter titles of 3–5 words 0/5 vs 4/5; chapter closing question 0/5 vs 5/5.

## Charts

![pass_rates.png](images/pass_rates.png)

Automatic pass rates. Error bars are Wilson 95% intervals.

![judge_scores.png](images/judge_scores.png)

Mean blinded score. Error bars are bootstrap 95% intervals over tasks.

![judge_outcomes.png](images/judge_outcomes.png)

Task winner from the mean of the two presentation orders.

![per_task_scores.png](images/per_task_scores.png)

Each line is one task. Gray connects the two arms.

![time_tokens.png](images/time_tokens.png)

Each line is one task. Token totals include the model's reported input, cache, and output.

## Per-task results

| Task | Family | Generic no / with | Skill-rules no / with | Judge no / with | Winner | Seconds no / with | Total tokens no / with |
|---|---|---|---|---|---|---|---|
| `pkg01-transcribe` | package | pass / pass | fail / pass | 9.0 / 8.5 | noskill | 151.5 / 317.0 | 109396 / 231478 |
| `pkg02-sourdough` | package | pass / pass | fail / pass | 9.5 / 8.5 | noskill | 132.8 / 460.8 | 103359 / 259014 |
| `pkg03-tomatoes` | package | pass / pass | fail / pass | 9.0 / 8.0 | noskill | 113.7 / 238.2 | 105394 / 209002 |
| `pkg04-barbell` | package | pass / pass | fail / pass | 9.5 / 9.0 | noskill | 169.9 / 576.7 | 132217 / 290370 |
| `pkg05-train` | package | pass / pass | fail / pass | 9.0 / 8.0 | noskill | 138.7 / 213.7 | 104367 / 163572 |
| `ch01-booksale` | chapters | pass / pass | fail / pass | 7.5 / 9.0 | with | 88.8 / 116.8 | 77027 / 127774 |
| `ch02-faucet` | chapters | pass / pass | fail / pass | 9.0 / 7.0 | noskill | 125.0 / 174.3 | 108310 / 99763 |
| `ch03-radio` | chapters | pass / pass | fail / fail | 9.0 / 8.0 | noskill | 109.5 / 122.2 | 105588 / 101800 |
| `ch04-flat` | chapters | pass / pass | fail / pass | 9.0 / 8.0 | noskill | 117.8 / 153.4 | 81446 / 136040 |
| `ch05-hike` | chapters | pass / pass | fail / pass | 8.0 / 8.0 | tie | 145.1 / 108.6 | 137892 / 101266 |

## Check-level pass rates

Denominators are the tasks in that family. A missing deliverable counts as a fail on every check.

### chapters (n = 5)

| Check | Kind | No skill | With SKILL.md |
|---|---|---|---|
| `at_least_3` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `timestamps_parse` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `titles_nonempty` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `starts_at_0` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `strictly_increasing` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `within_duration` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `min_10s` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `no_invented_digits` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `titles_3_to_5_words` | skill-derived | 0/5 = 0.0% (Wilson [0.0%, 43.4%]) | 4/5 = 80.0% (Wilson [37.6%, 96.4%]) |
| `closing_phrase` | skill-derived | 0/5 = 0.0% (Wilson [0.0%, 43.4%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |

### package (n = 5)

| Check | Kind | No skill | With SKILL.md |
|---|---|---|---|
| `fields_are_strings` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `title_len_1_100` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `description_len_1_5000` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `thumbnail_nonempty` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `no_invented_digits` | generic | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `ten_candidates` | skill-derived | 0/5 = 0.0% (Wilson [0.0%, 43.4%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `title_py_clean` | skill-derived | 4/5 = 80.0% (Wilson [37.6%, 96.4%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `thumb_le_3` | skill-derived | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |
| `closing_phrase` | skill-derived | 0/5 = 0.0% (Wilson [0.0%, 43.4%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |

## Secondary measurements

`title.py` score on package winners (n = 5): no skill 90.8 (95% CI 83.6 to 98.0, n=5), with SKILL.md 100.0 (95% CI 100.0 to 100.0, n=5).

title.py score: with SKILL.md the paired difference (with minus without) is higher by 9.20 points (95% bootstrap CI 2.00 to 16.40, n=5). The interval excludes 0.

Chapter gold-boundary recall within 15 seconds (n = 5): no skill 1.00 (95% CI 1.00 to 1.00, n=5), with SKILL.md 1.00 (95% CI 1.00 to 1.00, n=5). The boundaries are the section starts written into the synthetic transcripts, not the helper's own draft.

Boundary recall: the paired difference (with minus without) is 0 (95% bootstrap CI 0 to 0, n=5). The interval includes 0.

Mean candidate-title count on package tasks: no skill 6.0 (95% CI 5.2 to 6.8, n=5), with SKILL.md 12.4 (95% CI 11.0 to 13.8, n=5).

## Family split (descriptive, n = 5)

These intervals are wide. They are not a second experiment.

| Family | Generic no | Generic with | Skill-rules no | Skill-rules with |
|---|---|---|---|---|
| chapters | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 0/5 = 0.0% (Wilson [0.0%, 43.4%]) | 4/5 = 80.0% (Wilson [37.6%, 96.4%]) |
| package | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) | 0/5 = 0.0% (Wilson [0.0%, 43.4%]) | 5/5 = 100.0% (Wilson [56.6%, 100.0%]) |

## Setup

- Recorded at: 2026-10-10T17:14:00.735868+00:00
- Grok CLI: grok 1.0.50 (c58f321264ba)
- Model flag: `grok-4.7`. Response model ids: grok-4.7-build.
- Python: 3.13.5 (main, Aug 10 2026, 12:06:59) [GCC 14.2.0]
- Machine: Linux-6.12.94+-x86_64-with-glibc2.41, CPUs 8, MemTotal: 16397616 kB
- Tasks: 5 package, 5 chapters. Package tasks use `skills/yt-package`. Chapter tasks use `skills/yt-chapters` plus `skills/yt-edit/deadair.py`, which `chapters.py` imports.
- Judge overhead, not included in the arm table: 20 calls, 1889 s of call time, $0.3934 reported by the CLI.
- One generation per arm. Judge: two orders per task, seed 20261010. Bootstrap: 10,000 resamples, seed 20261010. Wilson intervals use z = 1.96.
- Generation budget: timeout 600 s, max 16 turns, one retry on CLI failure, at most 2 calls in parallel. Judge: max 3 turns, web search off, subagents off, tools disallowed.
- The private voice file the skill mentions was not provided. Reads of `/home` and `~` were denied.

## Honest caveats

- n = 10 synthetic briefs. This is not a catalog of real uploads, and it is not Anthropic's skill-creator eval.
- Skill-derived checks are written from these two skill files, so they are an easier target for the arm that was told to follow them.
- Both arms still receive Grok's ordinary system prompt and the same output schema. The treatment is the skill file, the helper, and the sentence that says to follow the file.
- Total tokens include a large shared prompt and cache reads. Output tokens and wall time are the fairer cost comparisons. Cost is what the CLI reported (`total_cost_usd`), not an invoice I recomputed.
- The judge is another Grok call. It is blinded to arm and to the skill text, and the order swap is there because position bias is real. It is not a human rater. Reasons are in `results/judge.json`.
- Generic checks and boundary recall saturated: both arms already produced valid YouTube structure on these briefs. A pass rate of 10/10 does not mean the check was hard.
- A title can fail the skill linter and still be a good title. `title.py` and `SKILL.md` disagree on a few rules. That is written up in `issues-found/001-skill-linter-mismatches.md`.

## Reproduce

From this directory, with the `grok` CLI logged in:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python harness/data_build.py
.venv/bin/python harness/test_harness.py
.venv/bin/python harness/run_experiment.py
```

`run_experiment.py` generates, scores, judges, and rewrites this README from `results/`. A finished run skips calls that already have a successful meta file. `--force` reruns them. `--workers` is capped at 2.

## Repo layout

- `skills/` — the author's skill files, byte-checked against `skills/SHA256SUMS`
- `data/` — ten synthetic briefs and transcripts
- `harness/` — runner, rubric, scorer, charts
- `results/` — raw CLI JSON, scores, judge files
- `images/` — charts this script wrote
- `issues-found/` — problems in the skills, the protocol, and the run

