# 005 — What the run actually did

**1. The helper ran only when the skill was in the directory.** Session logs show `title.py` or `chapters.py` in a shell command for 10/10 with-skill runs and 0/10 no-skill runs. `read_skill` is true on the with-skill runs. `colab_invoked` is false on all 20. The machine's Grok config still starts the Colab MCP server at session open; `--deny MCPTool` was set, and the logs show it was not called.

**2. The private voice step never ran.** `SKILL.md` points at `~/.claude/youtube/voice.md`. That file exists on this machine and was not copied. Reads under `/home` and `~` were denied, and the prompt said to skip the step. This comparison is not a test of the voice profile.

**3. Generic checks did not separate the arms.** Both arms passed every generic check on all 10 tasks, including chapter start at 0:00, three chapters, and 10-second gaps. Gold-boundary recall within 15 seconds was 1.00 on all 10 chapter rows. These transcripts change topic on a long pause, and the model already emits a valid chapter block without the skill file.

**4. Most of the skill-rule gap is instructions the plain prompt never gave.** Ten candidate titles: 0/5 vs 5/5. Closing question: 0/10 vs 10/10 across both families. `title.py` content flags were already clear on 4/5 plain package winners (5/5 with the skill). A three-word thumbnail was 5/5 in both package arms. Chapter titles of three to five words were 0/5 vs 4/5. The judge never saw the candidate list or the closing line.

**5. The judge often wanted the detail the skill told the model to cut.** Reasons are in `results/judge.json`, not re-scored here. Examples, paraphrased from those reasons:

- `pkg01`: the skill thumbnail "1 NAME WRONG" can be read as a result for the whole 47-minute file. The plain thumbnail keeps the two-minute limit.
- `pkg03`: the plain thumbnail carries 11.4 kg. The skill thumbnail does not, and the judge marked that as less specific.
- `ch02`: both orders say the skill chapter at 0:14 calls that moment the 64-dollar swap while the transcript there is still describing the drip. The tool picks a pause; the title then names a fact from later in the section.
- `ch01` is the other way: the skill list is the one the judge preferred, because it still has a chapter for the Monday pickup and the cash count. The plain list folds that ending into one stop-selling chapter.

**6. One task showed position bias.** On `ch05-hike`, both orders gave the higher score to slot A. The arms were swapped, the task-level means tied at 8.0, and that task is the 1 of 8 in the README. The other comparable tasks did not keep preferring the same slot.

**7. The skill arm cost more time and tokens on average, not on every task.** `ch02`, `ch03`, and `ch05` reported fewer total tokens with the skill than without. `ch05` was also faster with the skill (108.6 s vs 145.1 s). The paired mean is still higher with the skill: +118.9 s and +65,508 total tokens. Package runs drove that, especially `pkg04` (577 s, 9 turns) and `pkg02` (461 s).

**8. Measurement overhead.** The 20 judge calls are not in the arm table. The report sums them from `results/judge.json`: 1889 s of call time and $0.3934 of CLI-reported cost.
