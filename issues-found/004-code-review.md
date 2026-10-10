# 004 — Code review

**1. Chart legends covered data on the first render.** `images/pass_rates.png` drew the legend on top of the 0% skill-rule bar. `images/per_task_scores.png` drew it on top of `pkg01`. Legends now sit under the axes. The PNGs were regenerated from the same `results/scores.json` and `results/judge.json`. No pass rate or score changed.

**2. Token deltas were hard to read.** The first README printed the token difference as `6.55e+04`. The formatter now prints grouped integers (`65,508`). The bootstrap interval is the same value.

**3. A zero difference was phrased as "the same by 0.0".** Generic pass and boundary recall now say the paired difference is 0.

**4. Scoring bugs that would flip a pass were not found.** `harness/test_harness.py` (11 tests) passed before the run and again after the report edits. The skill-rule miss on `ch03-radio` is two titles with six words, which is what the rubric says to fail.

**5. `chapters.py` needs a sibling folder.** The script imports `deadair` from `../yt-edit`. Each with-skill chapter directory is laid out that way. A local run of `chapters.py --json` on `data/ch02-faucet/transcript.srt` returned `valid: true` before any Grok call. The no-skill directories do not contain the script.
