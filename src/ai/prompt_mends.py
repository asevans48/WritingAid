"""X.12 (12 Dec): the drafting and revising prompts mended.

The 11 December reading of every prompt (``docs/publishing/right_context.md``,
findings P1 to P4, P6, P11, P12) found prompts that assume fiction for
every kind of writing, rules that contradict the task they ride with,
rules said two and three times, and prompts outside the prompt bank and
the house rules. Each mend has a name here, so it can be measured alone
and put back alone:

* ``kind``: the beat prompt's form follows the manuscript's kind, and the
  words "chapter", "manuscript", "book" go through ``project_kind.say``
  (a Novel's prompts are unchanged, byte for byte);
* ``prose_only``: a task that must return prose only is told "do not
  invent story facts" alone, never "if the project does not say, say so";
* ``why``: where a WHY line is asked for, the request says so in place of
  "passage only, no commentary";
* ``one_sentence``: Sharpen and Mend ending have a system line of their
  own that asks for the sentence or the paragraph, not the whole passage;
* ``no_outline``: the long-form rules that name "the outline" and "the
  chapter so far" ride only with the prompts that hold them;
* ``said_once``: the do-not-write list, "invent nothing" and the beat's
  description said once in a request;
* ``bank``: beat talk, beat questions, reshape and seams registered in the
  prompt bank, with the house rules that fit them; the older long-form
  writer given the house rules and the lookup instructions for its tier;
* ``talk_short``: beat talk's first turn on a small model asks for the
  critique and the question only (the reading of a reply is not asked on
  the first turn, where there is none);
* ``rephrase_heads``: the Rephrase window's found world context and
  thesaurus entry under headings of their own, not under "Scene:";
* ``format_last``: the reply's format said once, last, in the request.

``OLD_WAY`` sends every prompt as before this piece (rule X2); ``OFF``
holds the mends a measure did not keep (put back; the Outcome of X.12
says which). X.13 added its own mends for the critique, check and chat
prompts to :data:`CHANGES` (each named there), and X.13b its mends of the
prompts that carry a character's or the writer's voice; ``OLD_WAY`` puts
them back too. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Set

#: Every mend, in the brief's order (X.12's, then X.13's).
CHANGES = ("kind", "prose_only", "why", "one_sentence", "no_outline", "said_once", "bank",
           "talk_short", "rephrase_heads", "format_last") + (
    # X.13 (12 Dec): critique, checks and the chat (``chat_short``, ``check_prompts``):
    "chat_short",         # the chat's modes and blocks, a short version for a small model
    "plot_short",         # the Plot tab's assistant, likewise
    "kind_checks",        # this area's instructions in the kind's words (a Novel's unchanged)
    "comment_out",        # no code comment and no emoji in the promise check's prompt (P7)
    "true_figures",       # "CHAPTER TEXT (all N words)" when the whole chapter is sent (P8)
    "anchor_once",        # "anchor every action to a quote" once per report (P4)
    "one_option",         # the passage critique: no "give one option" beside three rewrites,
                          # and its top-up and fix calls carry its first call's rules
    "judge_example",      # the flag judges' answer line cannot be copied as an answer (P10)
    "overdesc_temp",      # the overly-descriptive verdict at 0.3, as its chapter pass (P10)
    "wb_model",           # the Worldbuilding chat on the Worldbuilding model when one is set (P9)
    "story_split") + (    # story check on a small model: findings and facts asked apart
    # X.13b (12 Dec): the prompts that carry a voice (``voice_block``, ``voice_fit``):
    "voice_upto",         # a character's lines and reading only from up to the point asked (V1)
    "voice_block",        # the interview (and OOC:) on the voice block: lines for the question,
                          # how traits show in speech, the reading as instructions, no
                          # placeholder, a plain line when there are no lines (V2 to V5)
    "voice_tests",        # the Tests tab's "three lines in their voice" on the voice block
    "voice_speech",       # drafting's per-speaker lines: the most characteristic, not the first
                          # two (V6)
    "speech_names",       # drafting's per-speaker lines attributed against every name in the
                          # project, not the scene's two (a fault: one was given another's line)
    "voice_critique",     # the passage critique's HOW THESE CHARACTERS TALK on the voice block
    "voice_order")        # the writer's voice brief: measures, then passages, then rules

#: True: every prompt in this area as before X.12 (and X.13's and X.13b's).
OLD_WAY = False

#: Mends put back because a measure fell with them (none when empty).
#: X.13: ``story_split`` (on the box read as small, the two requests gave 1
#: and 2 false findings in three runs, none before; caught the same) and
#: ``judge_example`` (the style judge's verdicts averaged 49.2 of 71 right in
#: six runs against 53.0 before, every reply read both ways: inside the
#: rule's noise, but lower in five runs of six, with nothing gained).
#: X.13b (box, 12 Dec; three rounds each, switch off and on): ``voice_speech``
#: (drafting's lines by speaker: margin -0.62, -0.92, -0.48 → -1.11, -0.86,
#: -0.85, no rise), ``voice_critique`` (nearest 0.89, 0.78, 1.0 → 1.0, 1.0,
#: 1.0, inside the noise) and ``voice_order`` (the writer's distance 3.07,
#: 3.02, 3.13 → 3.26, 3.33, 2.42, no rise), and ``voice_tests`` (the Tests
#: tab's three lines: nearest 1.0, 0.92, 0.79 → 1.0, 0.88, 0.96, no rise,
#: though the copied share fell from 0.16-0.21 to 0.02-0.07): the gate asks
#: for a rise in nearest or margin.
OFF: Set[str] = {"story_split", "judge_example", "voice_speech", "voice_critique",
                 "voice_order", "voice_tests"}


def on(name: str) -> bool:
    """The mend ``name`` is in use."""
    return not OLD_WAY and name not in OFF


# ── The kind of writing (P1, P2) ─────────────────────────────────────────

def novel(project: Any) -> bool:
    """A Novel with no renamed words (or no project): every prompt as today."""
    try:
        from src.models import project_kind as pk
        return pk.unchanged(project)
    except Exception:
        return True


def say(project: Any, text: str) -> str:
    """``text`` in the project's words ("chapter" → "episode" for a
    podcast); unchanged for a Novel or with the mend off. Only for the
    app's own instructions and headings, never for the writer's text."""
    if not text or not on("kind") or novel(project):
        return text
    from src.models import project_kind as pk
    if len(text) <= 12000:
        return pk.say(project, text)
    return "\n\n".join(pk.say(project, p) for p in text.split("\n\n"))


def family(project: Any) -> str:
    """"written", "spoken" or "article", by the open manuscript's kind."""
    try:
        from src.ai import format_voice
        from src.models import project_kind as pk
        return format_voice.family_of(pk.kind_of(project))
    except Exception:
        return "written"


#: How a beat is written in each family but the written one (the adaptation
#: prompt's form lines, without the section's heading, which a beat has not).
BEAT_FORMS = {
    "spoken": ("Write it as a script to be said aloud: each speaker's lines after their label "
               "in capitals and a colon (HOST:, NARRATOR:, or a person's first name: MARA:); "
               "what is not said in a cue on its own line ([MUSIC: …], [SOUND: …]{cues}). "
               "Write for the ear: short sentences."),
    "article": ("Write it as part of an article: plain paragraphs that report what the material "
                "holds, who said what and where it comes from; no speaker labels, no cues, no "
                "scene the material does not give."),
}
VIDEO_CUES = ", and what is seen as [VISUAL: …] or [B-ROLL: …]"

#: What the beat's reply is, by family ("prose" for a Novel, as before).
WHAT = {"written": "prose", "spoken": "the script", "article": "the text"}


def what_is_written(project: Any) -> str:
    """"prose" for a Novel (and with the mend off); "the script" or "the
    text" for the other kinds."""
    if not on("kind") or novel(project):
        return "prose"
    return WHAT.get(family(project), "prose")


def form_line(project: Any) -> str:
    """The form a beat is written in, for any kind but a Novel ("" for a
    Novel, whose prompt says "Show it in scene" as before)."""
    if not on("kind") or novel(project):
        return ""
    fam = family(project)
    text = BEAT_FORMS.get(fam, "")
    if fam == "spoken":
        try:
            from src.models import project_kind as pk
            video = pk.kind_of(project) == "video_series"
        except Exception:
            video = False
        text = text.format(cues=VIDEO_CUES if video else "")
    return text


_FICTION = re.compile(r"You draft fiction for a writer")
_SCENE = re.compile(r"\nShow it in scene: what the people do and say, in this story's places "
                    r"and things\. ")
_PROSE_ONLY = "Write prose only: no title, no heading, no notes, no summary before or after."


def beat_system(text: str, project: Any) -> str:
    """The beat's system prompt for the project's kind: a Novel's as it
    was; any other kind is told its form in place of "fiction" and "show it
    in scene", in its own words."""
    form = form_line(project)
    if not form:
        return text
    what = what_is_written(project)
    text = _FICTION.sub("You draft a writer's work", text)
    text = _SCENE.sub("\n", text)
    text = text.replace(_PROSE_ONLY, f"Write {what} only: no title, no heading, no notes, "
                                     "no summary before or after.")
    first, _, rest = text.partition("\n")
    return say(project, f"{first}\n{form}\n{rest}" if rest else f"{first}\n{form}")


# ── Said once (P4) ───────────────────────────────────────────────────────

_BEATS_HEAD = re.compile(r"^Beats:\s*$")
_BEAT_LINE = re.compile(r"^\s+\d+\.\s")


def plan_without_beats(text: str) -> str:
    """The plan's part without its list of beats (the outline in the same
    request holds them): the beat's description said once."""
    out, skipping = [], False
    for line in (text or "").split("\n"):
        if _BEATS_HEAD.match(line):
            skipping = True
            continue
        if skipping and _BEAT_LINE.match(line):
            continue
        skipping = False
        out.append(line)
    return "\n".join(out)


# ── Which rules ride with which job (P3) ────────────────────────────────

#: The drafting jobs that hold no outline and no "chapter so far": the
#: revision of a beat, Sharpen, Mend ending and the mend of a read finding.
MENDS = ("draft.revise", "draft.join", "draft.sharpen", "draft.ending")


def draft_task(job: str) -> str:
    """The house rules' task for a drafting job: ``long_form`` for the beat
    (its rules name the outline and the chapter so far, which it holds);
    ``mend`` for a job that holds neither."""
    if job in MENDS and on("no_outline"):
        return "mend"
    return "long_form"


def sharpen_job() -> str:
    return "draft.sharpen" if on("one_sentence") else "draft.revise"


def ending_job() -> str:
    return "draft.ending" if on("one_sentence") else "draft.revise"


def format_line(text: str) -> str:
    """``text`` as the request's last line when ``format_last`` is on, else
    "" (the system prompt says it, as before)."""
    return text if on("format_last") else ""
