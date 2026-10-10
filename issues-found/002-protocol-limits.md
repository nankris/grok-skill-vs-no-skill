# 002 — Protocol choices that limit what this measures

**1. The voice file was blocked on purpose.** `SKILL.md` says to read `~/.claude/youtube/voice.md` if it exists. That file is a private channel profile. It is not part of the copied skill, and this run denies `Read(/home/**)` and `Read(~/**)`. The with-skill prompt says to skip the voice step instead of asking for three videos, because the run is headless. The skill's voice step was not tested.

**2. chapters.py does not run alone.** It imports `deadair.load` from `../yt-edit/deadair.py`. That file is copied into `skills/yt-edit/` and into each with-skill chapter directory. It was searched for tokens and keys before copying. Nothing matched. The no-skill arm does not get the script.

**3. Both arms share Grok's base prompt.** The CLI loads its own system prompt, and on this machine a Colab MCP server connects at session start (`open_colab_browser_connection`). Calls pass `--deny MCPTool` and disallow web search. Whether a run actually called Colab is recorded per session as `colab_invoked`. The experiment did not use Colab, a GPU, or a browser.

**4. The output schema is shared.** Both arms are told the JSON fields, so "did it write JSON" is not a skill-only trick. The skill-only tricks (ten titles, three-word thumbnail, closing question, 3–5 word chapter titles) are scored separately.

**5. The judge does not see the skill, the candidate list, or the closing line.** It scores the publishable package or the chapter list. Automatic pass rates still include every task, including a missing file.

**6. n = 10, one generation per cell, one model.** Intervals are wide. A confidence interval that contains 0 is not a proof of no effect.

**7. Digit rule is in both prompts.** "Any digit you write must appear in the source" is shared, so the invented-digit check is not a skill-only rule. The skill also says not to invent numbers. A derived figure such as adding 1 and 3 to get 4 fails the check on purpose.
