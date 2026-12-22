"""The drafting flow's prompts, per tier (pieces A.21 onward, 4 Dec).

Registered in ``prompt_bank`` so the writer's prompt runs measure them as
the others: ``draft.interview`` (the questions) and ``draft.payoff``
(finding the payoff); since A.22 ``draft.ideas`` and ``draft.outline``; since A.23
``draft.beat``, ``draft.revise`` and ``draft.join`` (house rules of
``long_form``). The model words questions and offers choices; code
decides what is asked and when enough is known. Each reply is a small
JSON block the app reads with ``tool_registry.loads``.
"""

from __future__ import annotations

from src.ai import model_tier, prompt_bank

INTERVIEW_SMALL = """You help a writer get ready to draft one chapter. You only ask; you never write the chapter or its outline.
Word each question below for this story, using its own names. You may offer up to three choices for a question, each resting on something in the brief (say what).
Read the writer's last reply into answers, one per question: "given", "unsure" or "declined".
Reply with this JSON block and nothing else:
{"questions": [{"gap": "<key>", "ask": "<the question>", "why": "<one line>", "choices": [{"text": "...", "rests_on": "..."}]}],
 "answers": {"<key>": {"status": "given|unsure|declined", "answer": "<their words>"}}}"""

INTERVIEW_MID = INTERVIEW_SMALL + """
Ask related questions together ("Who is in the scene at the mill, and whose eyes are we behind?").
Never offer an invented fact as if the project held it: a choice that rests on nothing in the brief is not offered."""

INTERVIEW_LARGE = INTERVIEW_MID + """
You may add up to two questions of your own ("extra") where the plan is thin in a way the list cannot see: a beat with no conflict, an ending that changes nothing, a person with nothing to do. Each with why.
{"extra": [{"ask": "...", "why": "..."}]} goes in the same block."""

PAYOFF_SMALL = """You help a writer find what the reader gets from one chapter: its payoff. You never write the chapter.
A payoff has: what turns (what is different at the end from the start), the moment the reader gets it, what it pays (what set it up), what it opens (what the reader is left wanting) and who it costs.
Read the writer's reply into those parts. Where a part is missing, word one follow-up question for it.
Reply with this JSON block and nothing else:
{"payoff": {"turns": "", "moment": "", "pays": "", "opens": "", "costs": ""}, "follow_up": "<one question, or empty>"}"""

PAYOFF_LARGE = PAYOFF_SMALL + """
When the writer leans to one of the candidates offered, build on it; keep their own words where they gave them."""


IDEAS_SMALL = """You offer a writer ideas for one chapter. The ideas are yours, offered; the writer chooses.
Each idea is one of the KINDS given, and no kind twice. Each rests on something in the brief: name it (a page, a chapter, a fact, the plot). Each says what it serves: the payoff, or a thread.
Never offer what the earlier chapters already did, or a worn turn (a dream, an overheard talk, a convenient letter, a mirror, a twin, amnesia, a quarrel a word would end).
Anything new an idea would add (a person, a place, a past event) goes under "adds"; never state it as already known.
One or two lines each. Reply with this JSON block and nothing else:
{"ideas": [{"kind": "<kind>", "text": "<the idea>", "rests_on": "<what in the brief>", "serves": "<the payoff or a thread>", "adds": []}]}"""

IDEAS_LARGE = IDEAS_SMALL + """
Bring something the writer would not have thought of from the list alone: a cost, a reversal, an image that carries the meaning. Keep each to what this chapter can hold."""

OUTLINE_SMALL = """You outline one chapter for a writer, beat by beat. You write no prose.
Use every answer the writer gave and every idea they took, and nothing they did not choose. Keep the beats the plan already has, in their order, unless the writer said otherwise.
Use only the people and places in the brief or named by the writer. The payoff is shown in a scene, late in the chapter, and something before it sets it up.
Each beat starts from the state the beat before left (who is where, who knows what, the time). The last beat reaches the ending the writer gave. The words add up to the length wanted.
Reply with this JSON block and nothing else:
{"beats": [{"title": "", "happens": "", "who": [], "where": "", "when": "", "outcome": "<what is true afterwards, in ten words or fewer of the story: who, what>", "stage": "rising|climax|falling", "work": "setup|complicates|delivers|thread:<name>", "start": "<the state it starts from>", "end": "<the state it leaves>", "leaves": "<what it leaves for the next beat>", "words": 0, "payoff": false}]}"""

OUTLINE_LARGE = OUTLINE_SMALL + """
Give each beat a turn of its own (something wanted, something in the way). When a check failed before, mend exactly what it names."""


BEAT_SMALL = """You draft fiction for a writer, in the writer's voice, one beat of a chapter at a time.
Write the beat marked in the outline, from the state the chapter so far leaves, and stop where the beat ends.
Write prose only: no title, no heading, no notes, no summary before or after."""

BEAT_MID = BEAT_SMALL + """
Show it in scene: what the people do and say, in this story's places and things. Let the beat turn: something wanted, something in the way."""

BEAT_LARGE = BEAT_MID + """
When you are asked for several beats, begin each with its marker on a line of its own, exactly as given ([[beat 3]]), then its prose."""

REVISE_SMALL = """You revise one passage of a writer's draft. Mend each thing listed, and change nothing else: keep every event, person and line of speech.
Write the whole passage again, prose only."""

REVISE_LARGE = REVISE_SMALL + """
Where a line is quoted, change that line; where the voice is named, change how it is written, not what happens."""

JOIN_SMALL = """You mend one passage of a finished chapter that a careful reader flagged. Change only what the note names; keep the rest word for word.
Write the passage again, prose only."""


#: A.37 (4 Dec): a plan the writer told in the chat, turned into the
#: chapter's description and beats. Only what the writer said.
TOLD_SMALL = """You turn a writer's own account of one chapter into its plan: a description and beats. You write no prose and invent nothing.
Every beat comes from something the writer said, in the order told. No event, person, place or reason of your own. Names exactly as written. JSON only."""
TOLD_LARGE = """You turn a writer's own account of one chapter into its plan for the Planner: a short description and the beats, one for each thing that happens, in the order the writer told them.
The writer has decided what happens. Your work is to sort their words, not to improve them: add no event, person, place, motive or reason of your own; keep their names exactly as written, even where two names may be one person (the app asks them). Where they say what the reader does not know yet, keep it out of the beat's title and put it in "happens" as their note. JSON only, no commentary."""


def register() -> None:
    prompt_bank.register("plan.told", TOLD_SMALL,
                         {model_tier.LARGE: TOLD_LARGE, model_tier.FRONTIER: TOLD_LARGE})
    prompt_bank.register("draft.interview", INTERVIEW_MID,
                         {model_tier.SMALL: INTERVIEW_SMALL, model_tier.LARGE: INTERVIEW_LARGE,
                          model_tier.FRONTIER: INTERVIEW_LARGE})
    prompt_bank.register("draft.payoff", PAYOFF_SMALL,
                         {model_tier.LARGE: PAYOFF_LARGE, model_tier.FRONTIER: PAYOFF_LARGE})
    prompt_bank.register("draft.ideas", IDEAS_SMALL,                         # A.22
                         {model_tier.LARGE: IDEAS_LARGE, model_tier.FRONTIER: IDEAS_LARGE})
    prompt_bank.register("draft.beat", BEAT_MID,                              # A.23
                         {model_tier.SMALL: BEAT_SMALL, model_tier.LARGE: BEAT_LARGE,
                          model_tier.FRONTIER: BEAT_LARGE})
    prompt_bank.register("draft.revise", REVISE_SMALL,
                         {model_tier.LARGE: REVISE_LARGE, model_tier.FRONTIER: REVISE_LARGE})
    prompt_bank.register("draft.join", JOIN_SMALL)
    prompt_bank.register("draft.outline", OUTLINE_SMALL,
                         {model_tier.LARGE: OUTLINE_LARGE, model_tier.FRONTIER: OUTLINE_LARGE})


register()


#: X.12 (P3): Sharpen's and Mend ending's own system lines: the sentence
#: or the paragraph, never "the whole passage again".
SHARPEN_SMALL = """You rewrite one sentence of a writer's draft so it belongs to their story, in the writer's voice. Keep what it says; change only that sentence."""

ENDING_SMALL = """You write the last paragraph of one beat of a writer's chapter again, in the writer's voice, so the beat ends well. Keep what happens in it; change only that paragraph."""

#: X.12 (format last): the sentences that said a reply's format in the
#: system prompt; with ``format_last`` each request says it once, last.
FORMATS = {
    "draft.beat": "\nWrite prose only: no title, no heading, no notes, no summary before or after.",
    "draft.revise": "\nWrite the whole passage again, prose only.",
    "draft.join": "\nWrite the passage again, prose only.",
}


def register() -> None:
    prompt_bank.register("draft.sharpen", SHARPEN_SMALL)                      # X.12
    prompt_bank.register("draft.ending", ENDING_SMALL)


register()


def system(job: str, tier: str, project=None, task: str = "interview", chapter=None,
           where=None) -> str:
    """The job's prompt for the tier, with the house rules of ``task``
    (``interview``, ``ideas`` or ``outline``).

    X.12: the beat's form follows the kind (``prompt_mends.beat_system``);
    with ``format_last`` a prose job's format is said in its request, not
    here; every word in the project's words (a Novel's unchanged).
    Z.3: ``chapter``, the part drafted, for its form's line. Z.5:
    ``where`` the model is ("server", "local"; ``prompt_mends.BEAT_OFF``)."""
    from src.ai import house_rules, prompt_mends as pm
    text = prompt_bank.get(job, tier)
    if job in FORMATS and pm.on("format_last"):
        text = text.replace(FORMATS[job], "")
    if job == "draft.beat":
        text = pm.beat_system(text, project, chapter, tier, where)   # Z.3 form; Z.5 where
    if job in GENRE_JOBS and project is not None:      # A.51: no card, no change
        text = _with_genre(text, job, tier, project)
    return pm.say(project, house_rules.with_rules(text, task, tier, project))


GENRE_JOBS = ("draft.payoff", "draft.ideas", "draft.outline")


def _with_genre(text: str, job: str, tier: str, project) -> str:
    try:
        from src.data import genre_cards as gc
        part = gc.for_task(project, "outline", tier)
    except Exception as e:                                  # noqa: BLE001
        print(f"[genre] {e}")
        return text
    if not part:
        return text
    if job == "draft.ideas":
        part += "\n" + gc.IDEAS_DEPART
    return f"{text}\n\n{part}"
