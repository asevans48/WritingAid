"""X.12 (12 Dec): the prompts of the talk around a beat, in the prompt bank.

Before X.12 beat talk, beat questions, reshape and seams each wrote its
system line in place and had no house rules (finding P6). Here each is
registered in ``prompt_bank`` (its default the line it sent before, so a
run that measures prompts finds it) and given the house rules that fit
it:

| Job | The house rules of |
|---|---|
| ``beat.talk`` | ``beat_talk``: the rules for every task (invent nothing, private, the format) |
| ``beat.questions`` | ``beat_questions``: the same |
| ``beat.reshape`` | ``reshape``: the same |
| ``beat.seams`` | ``mend``: prose only (invent nothing, the writer's spelling, the do-not-write list, their voice) |

``beat.talk.first`` holds the first turn's instructions; a small model
is given the short version (``talk_short``, finding P12): the critique
and the question, without the reading of a reply, which the first turn
has not got.

With the mend ``bank`` off (``prompt_mends``), each sends its old line
alone, as before. No Qt.
"""

from __future__ import annotations

from typing import Any

from src.ai import model_tier, prompt_bank

TALK = ("You are the writer's editor, talking about one beat of their chapter before it is "
        "written.")
QUESTIONS = "You help a writer plan one beat of their chapter by asking what you need to know."
RESHAPE = "You read a writer's reply about one beat of their chapter's plan."
SEAMS = ("You join two passages of a writer's chapter so they read as one, changing as little "
         "as you can.")

#: Each job's house-rules task.
TASKS = {"beat.talk": "beat_talk", "beat.questions": "beat_questions",
         "beat.reshape": "reshape", "beat.seams": "mend"}

#: The first turn's reply on a small model (P12): the critique and the
#: question, nothing to read (there is no reply from the writer yet).
FIRST_SHORT = ('Return JSON only: {"critique": "", "ready": false, '
               '"question": "your next question, or empty when ready"}')


#: Put back (X.12, measured on the box): reshape with the house rules read
#: 11 of 12 replies right in two runs of three, and once changed a beat
#: the writer had not asked to change (12 of 12 and none before, three
#: runs). It keeps its own line; it is still in the bank.
NO_RULES = {"beat.reshape"}


def register() -> None:
    prompt_bank.register("beat.talk", TALK)
    prompt_bank.register("beat.questions", QUESTIONS)
    prompt_bank.register("beat.reshape", RESHAPE)
    prompt_bank.register("beat.seams", SEAMS)
    prompt_bank.register("beat.talk.first", "", {model_tier.SMALL: FIRST_SHORT,  # "": the full
                                                 model_tier.MID: ""})


register()


def _tier(llm: Any) -> str:
    try:
        return model_tier.tier_of(llm) if llm is not None else model_tier.MID
    except Exception:
        return model_tier.MID


def system(job: str, llm: Any = None, project: Any = None) -> str:
    """The job's system prompt: with ``bank`` on, the bank's version with
    the house rules of its task, in the project's words; else the line it
    sent before."""
    from src.ai import prompt_mends as pm
    old = {"beat.talk": TALK, "beat.questions": QUESTIONS, "beat.reshape": RESHAPE,
           "beat.seams": SEAMS}[job]
    if not pm.on("bank"):
        return old
    from src.ai import house_rules
    tier = _tier(llm)
    text = prompt_bank.get(job, tier, old)
    if job in NO_RULES:
        return pm.say(project, text)
    return pm.say(project, house_rules.with_rules(text, TASKS[job], tier, project))


def first_turn(llm: Any) -> str:
    """The first turn's format line for a small model (critique and
    question only); "" for the full first turn, as before."""
    from src.ai import prompt_mends as pm
    if not pm.on("talk_short"):
        return ""
    return prompt_bank.get("beat.talk.first", _tier(llm), "")
