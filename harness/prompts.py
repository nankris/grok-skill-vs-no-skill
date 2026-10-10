"""Prompt text for both arms. The schema is shared. Only the with-skill arm is told to follow SKILL.md."""

from __future__ import annotations

PACKAGE_SCHEMA = """\
{
  "candidates": [{"title": "string", "thumbnail_text": "string"}],
  "winner": {
    "title": "string",
    "thumbnail_text": "string",
    "thumbnail_brief": "string",
    "description": "string"
  },
  "closing_line": "string"
}"""

CHAPTER_SCHEMA = """\
{
  "chapters": [{"timestamp": "M:SS or H:MM:SS", "title": "string"}],
  "closing_line": "string"
}"""

SHARED_RULES = """\
This is a headless run. There is no person to ask.
- Read only files inside this working directory. Do not read a home-directory voice profile. Do not browse the web. Do not use MCP, Colab, or the network.
- Do not ask questions. Decide, then write the files.
- Do not invent facts, names, or results that are not in the source file. Any digit you write must appear in the source. Do not calculate a new figure.
- Do not install software. Do not initialize git. Do not create extra projects. Do not edit the source brief or the transcript.
- Write the deliverable to output.json as raw JSON. No markdown fences. Also write output.md as a readable copy of the same deliverable.
"""

SKILL_PARAGRAPH = """\
Follow SKILL.md in this working directory. It is the procedure for this job. Use the helper script it names (title.py or chapters.py) on the materials here, the way that file describes. Do not modify SKILL.md or the helper script. If SKILL.md tells you to read a voice profile and no voice file is in this directory, skip that step and continue. Do not look outside this directory for it.
"""


def generation_prompt(family: str, arm: str) -> str:
    if family == "package":
        job = (
            "Package this YouTube video. The facts are in TASK.md.\n"
            "The deliverable is the title you would publish, the words printed on the thumbnail, "
            "a short thumbnail brief (expression, framing, and background), and the video description.\n"
            "Put every title you actually considered in candidates. "
            "Put the one you would publish in winner.\n"
        )
        schema = PACKAGE_SCHEMA
    elif family == "chapters":
        job = (
            "Write YouTube chapters for this video. Read TASK.md and transcript.srt.\n"
            "Put the chapter list you would paste under the video in chapters.\n"
        )
        schema = CHAPTER_SCHEMA
    else:
        raise ValueError(family)
    parts = []
    if arm == "with":
        parts.append(SKILL_PARAGRAPH.strip())
    elif arm != "noskill":
        raise ValueError(arm)
    parts.append(job.strip())
    parts.append(SHARED_RULES.strip())
    parts.append("output.json must match this shape:\n" + schema)
    parts.append(
        "closing_line is whatever final line you want the creator to see. Use an empty string if you have none."
    )
    return "\n\n".join(parts) + "\n"


JUDGE_PACKAGE = """\
You are comparing two YouTube packages for the same video. They are labeled A and B. The label order is random. Do not prefer A because it is listed first.

Score only the publishable package: title, thumbnail text, thumbnail brief, and description. Do not reward a fixed character count, a fixed word count, all-caps style, or a catchphrase. Those are not part of this rubric.

Score each package from 1 to 10 as an integer. 10 means a creator could publish it as-is. 1 means it misses the video or invents the story.

Use these criteria, together, as one score:
- Faithful to the brief. No invented facts, numbers, names, or results.
- Specific. A stranger can tell what the video shows.
- Coherent. Title, thumbnail, and description belong to one video and are not empty hype.
- Usable. The description says what was done and what was not tested, when the brief supports that.

Return JSON only, with integer score_a, integer score_b, and a one- or two-sentence reason. The higher score is the better package. Equal scores mean they are equally good.
"""

JUDGE_CHAPTERS = """\
You are comparing two YouTube chapter lists for the same transcript. They are labeled A and B. The label order is random. Do not prefer A because it is listed first.

Score only the chapter list. Do not reward a fixed word count or a catchphrase. Those are not part of this rubric.

Score each list from 1 to 10 as an integer. 10 means a viewer could skip to the right part of this video. 1 means the list does not match the transcript.

Use these criteria, together, as one score:
- Faithful to the transcript. Titles match what is said. No invented events or numbers.
- Coverage. The list follows the real shifts of topic, without dumping the whole video into one chapter.
- Scannable. A viewer can choose a section from the title.
- Usable timestamps. They are in order and land on the video the transcript describes.

Return JSON only, with integer score_a, integer score_b, and a one- or two-sentence reason. The higher score is the better list. Equal scores mean they are equally good.
"""


def judge_prompt(family: str, source: str, text_a: str, text_b: str) -> str:
    rubric = JUDGE_PACKAGE if family == "package" else JUDGE_CHAPTERS
    return (
        rubric
        + "\nDo not use tools. Do not browse. Reply with the JSON object only.\n\n"
        + "SOURCE:\n"
        + source.strip()
        + "\n\nA:\n"
        + text_a.strip()
        + "\n\nB:\n"
        + text_b.strip()
        + "\n"
    )
