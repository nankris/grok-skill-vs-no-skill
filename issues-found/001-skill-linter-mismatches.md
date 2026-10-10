# 001 — title.py does not match SKILL.md

Found while reading the skill before any scored run. The files in `skills/yt-package/` are unchanged copies. Hashes are in `skills/SHA256SUMS`.

**1. Thumbnail word limit.** `SKILL.md` says "Three words maximum" on the thumbnail. `title.py` only flags `thumb-length` when `len(words(thumb)) > 4`, so four words pass the tool. The issue text still says "three is the ceiling." The skill-derived pass in this experiment uses the prose rule (at most 3). The tool's looser flag is stored and is not part of that pass.

**2. "No number, date or name."** The issue string says a missing number, date, or name is the problem. The code only searches for a digit pattern (`\d[\d,.]*%?`). A name, or a date written as words, does not clear the issue. Because of that, `no-number` is reported and is not part of the skill-derived pass.

**3. Mobile cut.** Any title longer than 40 characters gets a `mobile` issue, including titles inside the 60-character desktop cut. A title cannot be free of tool issues unless it is 40 characters or shorter. `mobile` is reported and is not part of the skill-derived pass. The desktop `length` issue (over 60, or over the hard 100) is part of that pass.

**4. Score.** `100 - 14 * issues + 4 * goods`, clipped to 0–100, is a ranking heuristic. It is not a probability and it is not the pass/fail used in the tables.
