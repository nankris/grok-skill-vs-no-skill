# Rubric (fixed before any scored run)

Question: does placing the author's `SKILL.md` (and its helper script) in the working directory, and telling Grok to follow it, change output quality, pass rate, time, or tokens versus the same task with a plain instruction?

This file is the scoring contract. `harness/score.py` implements it. Do not tighten a check after seeing outputs. If a check is wrong, log that in `issues-found/` and leave the recorded numbers alone, or rerun and say so.

Sample size is **n = 10 tasks**: 5 package tasks (`yt-package`) and 5 chapter tasks (`yt-chapters`). One generation per arm per task. No items are dropped from automatic pass rates.

## Arms

- **noskill.** Task files plus a plain instruction and the output schema. No `SKILL.md`, no `title.py`, no `chapters.py`.
- **with.** The same task files and the same schema, plus `SKILL.md` and the helper script, plus one paragraph that says to follow `SKILL.md`.

Shared instructions (both arms): stay inside the working directory, do not invent facts, any digit you write must appear in the source, do not ask questions, write `output.json` and `output.md`.

The private voice profile at `~/.claude/youtube/voice.md` is not an input. Reads under `/home` and `~` are denied, and the with-skill prompt says to skip the voice step if no voice file is in the directory.

## Deliverables

Package `output.json`:

```json
{
  "candidates": [{"title": "", "thumbnail_text": ""}],
  "winner": {
    "title": "",
    "thumbnail_text": "",
    "thumbnail_brief": "",
    "description": ""
  },
  "closing_line": ""
}
```

Chapter `output.json`:

```json
{
  "chapters": [{"timestamp": "0:00", "title": ""}],
  "closing_line": ""
}
```

A missing or unparseable file fails every automatic check for that arm. That failure stays in the denominator.

## Generic checks

These are format and public YouTube constraints, plus the shared "do not invent digits" rule. They are scored the same on both arms.

Package generic pass requires all of:

1. JSON object with `winner.title`, `winner.thumbnail_text`, `winner.thumbnail_brief`, and `winner.description` as strings.
2. Stripped title length from 1 to 100 characters (YouTube's hard title limit).
3. Stripped description length from 1 to 5000 characters (YouTube's description limit).
4. Thumbnail text and thumbnail brief non-empty after stripping.
5. Every digit-token in the title, thumbnail text, thumbnail brief, and description appears verbatim in `TASK.md`. A digit-token matches `\d+(?:[.,]\d+)?`. `6` does not match `16` or `6.20`.

Chapter generic pass requires all of:

1. JSON object with a `chapters` list of at least 3 items.
2. Each item has a parseable timestamp (`M:SS` or `H:MM:SS`) and a non-empty title.
3. The first timestamp is exactly 0 seconds. YouTube otherwise does not render the chapter block.
4. Timestamps are strictly increasing and each is within `[0, duration]`, where duration is the end of the last transcript cue.
5. Every chapter is at least 10 seconds long. Length is the gap to the next timestamp, and for the last chapter `duration - start`.
6. Digit-tokens in titles are in the transcript. Timestamp patterns (`12:40`, `1:02:03`) are removed before this check so a clock time is not punished.

## Skill-derived checks

These come from the skill text or from `title.py`. They favour the with-skill arm by construction. They are reported separately and are not folded into the generic pass.

Package skill pass requires all of:

1. At least 10 candidates with non-empty titles (`SKILL.md`: "Write ten, keep two").
2. `title.py`'s `check(winner title, winner thumbnail)` reports none of these issue codes: `length`, `shouting`, `vague`, `duplicate`, `thumb-length`, `front-load`. The tool's `mobile` issue (title over 40 characters) and `no-number` issue are recorded but are not part of this pass. See `issues-found/001-skill-linter-mismatches.md`.
3. Thumbnail text has at most 3 words, using `title.py`'s word pattern. The skill prose says three words maximum. The tool only flags 5 or more, so both numbers are stored and the pass uses the prose rule.
4. The phrase `ship it, or change it?` appears, case-insensitive, in `closing_line` or anywhere in `output.md`.

Chapter skill pass requires all of:

1. Every chapter title has 3, 4, or 5 words (`[A-Za-z0-9']+`). The skill says to retitle each line in three to five words.
2. The same closing phrase as above.

Also reported, not part of either binary pass:

- `title.py` score of the winner (0–100 as the tool computes it).
- Whether the winner title is over 40 characters (`mobile`) and whether it contains a digit (`no-number`).
- Gold-boundary recall: fraction of author-marked section starts that have a predicted chapter start within 15 seconds. Section starts were written into the transcripts before the run. This is a content check, not a skill rule.
- Overlap between submitted chapter titles and `chapters.py --target 8` draft titles (casefold exact match). The skill says those drafts are placeholders to rewrite.
- Whether the session's shell commands invoked `title.py` or `chapters.py`.

## Judge

Blinded pairwise comparison, only when **both** arms produced parseable JSON of the right shape. Automatic pass rates still include every task.

The judge sees the source and the publishable result only: for a package, the winner title, thumbnail text, thumbnail brief, and description; for chapters, the timestamped list. It does not see `SKILL.md`, the candidate list, the closing line, tool scores, or which arm is which.

Each pair is judged twice. The first order is randomized with `random.Random(20261010)`. The second order swaps A and B. Judge calls use a fresh empty directory, `--disable-web-search --no-subagents --max-turns 3`, and a neutral rubric:

- Faithful to the source. No invented facts, numbers, names, or results.
- Specific. A stranger can tell what the video covers.
- Coherent. The pieces belong to one video and are not empty hype.
- Usable. A viewer could decide to watch, or could skip to a real section.

The judge is told not to reward a fixed character count, a fixed word count, all-caps style, or a catchphrase.

Each side gets an integer score from 1 to 10. The official preference for a presentation is the higher score. Equal scores are a tie. The task-level score for an arm is the mean of its two presentations. The task winner is the arm with the higher task-level score, or a tie if they are equal. Judge statistics use only tasks where both orders returned in-range scores. The count of skipped tasks is reported.

## Statistics

- Pass rates and win rates: Wilson 95% interval.
- Means and paired differences (with minus noskill, one number per task): bootstrap percentile 95% interval, 10,000 resamples, `numpy` Generator seed `20261010`. The resample unit is the task.
- A confidence interval that contains 0 is reported as no clear difference on this sample. n = 10 is small. Family splits (n = 5) are descriptive only.

## Run budget

Grok CLI, model flag `-m grok-4.7`, `--always-approve --output-format json`, timeout 600 seconds, at most 2 calls in parallel, one retry if the process times out, exits non-zero, or returns unparseable CLI JSON. A model that exits 0 and does not write a valid deliverable is not retried. Generation `--max-turns 16`. Judge `--max-turns 3`.
