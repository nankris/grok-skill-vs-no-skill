# 003 — Failed runs

Recorded after the scored run on 10 Oct 2026. There is no `results/failures.jsonl`. The runner only appends that file when a CLI call times out, exits non-zero, or returns JSON without a `usage` object.

**No generation retries.** All 20 arm runs (10 tasks × 2 arms) returned `cli_ok` on the first try and wrote `output.json` in the working directory (`deliverable_source: file` on every row in `results/scores.json`).

**No judge drops.** All 20 presentation orders returned integer scores from 1 to 10. `results/judge.json` has `n_compared = 10` and `n_skipped = 0`.

**One skill-rule miss, not a crash.** `ch03-radio` with the skill file failed `titles_3_to_5_words`. The list has eight chapters; two titles are six words. The closing question is present. Generic YouTube checks passed. The other nine with-skill tasks passed every skill-derived check.

**Close to the time cap, but finished.** `pkg04-barbell` with the skill took 576.7 s of the 600 s limit, 9 turns. It still wrote a file. One judge call, `pkg02-sourdough` order 2, took 383 s and returned a score. Neither was retried.
