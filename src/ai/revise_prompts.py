"""The prompts of a chapter revised from its critique (A.28 to A.33, 4 Dec).

Registered in ``prompt_bank`` as ``draft_prompts`` registers its own;
each piece adds its jobs here. Small and large; mid uses large's until
A.32 measures otherwise.
"""

from __future__ import annotations

from src.ai import model_tier, prompt_bank

NOTES_SMALL = """You read a critique of one chapter and list the notes in it that a writer could act on. For each: the passage it is about, quoted exactly from the chapter (25 words or fewer), the problem in one sentence, the fix it proposes, and "major" or "minor".
Quote only words that are in the chapter. A note about the whole chapter has an empty quote. Add no note of your own. JSON only: {"notes": [{"weight": "major", "quote": "...", "problem": "...", "fix": "..."}]}"""

NOTES_LARGE = """You read a critique of one chapter and turn it into notes a writer can act on, one note for each fault the critique names.
For each note give: "quote", the passage the note is about, copied exactly from the chapter text given (25 words or fewer, never paraphrased; empty when the note is about the chapter as a whole); "problem", what is wrong, in one sentence; "fix", what the critique proposes, in its own terms; "weight", "major" for a load-bearing problem and "minor" otherwise.
List only what the critique says. Add no note of your own, merge two notes that are about the same thing in the same passage, and leave out praise. JSON only, no commentary: {"notes": [{"weight": "...", "quote": "...", "problem": "...", "fix": "..."}]}"""


PASSAGE_SMALL = """You revise one passage of a writer's chapter to answer the notes given, in the writer's own voice. Change only what the notes ask; every other sentence comes back word for word. Mend by cutting the writer's words before adding new ones, and keep any words you add as plain as theirs.
The text before and after the passage is shown so the passage reads on from it and into it: never change or repeat that text.
Reply with the revised passage only, as plain paragraphs. If a note cannot be met without inventing something, reply only {"cannot": "why"}."""

PASSAGE_LARGE = """You revise one passage of a writer's chapter to answer the critique notes given, in the writer's own voice for this manuscript and this chapter.
Mend exactly what the notes name. Every sentence no note touches comes back word for word. The writer's words in a note outrank the critique's proposal. Keep what happens, who is there, the names, the order and the outcome.
Sound like the writer, not like a model: keep their sentence length, their words and the diction of their period. Mend by cutting or moving the writer's own words before adding any. When a note asks for a gesture, a beat or a detail, take it from what the passage already has and keep it as short and plain as the writer's own; never a stock gesture (a sigh, a cough, a look away, a shiver) the passage does not give.
The text before and after the passage is shown, marked not to be changed: write so the passage reads on from the text before it and into the text after it, as one piece. You may change the sentence next to a mend so the join reads naturally; never anything outside the passage.
Reply with the revised passage only, as plain paragraphs, no commentary. If a note cannot be met without inventing a person, place, thing or fact, reply only {"cannot": "why"}."""

MEND_SMALL = """You correct a revised passage. The checks below found problems with it; fix exactly those and change nothing else. Reply with the corrected passage only."""

JOIN_SMALL = """You make one join in a writer's chapter read naturally. Rewrite only the two sentences given, so the text before reads on into the text after. Keep their meaning, names and facts; add nothing. Reply with the two sentences only."""

TALK_SMALL = """You go over a critique of a chapter with its writer, one note at a time. Say what the note means for the passage shown, plainly and briefly. It is the writer's choice: never decide for them, never say a note is taken, and never write the revision."""

TALK_LARGE = """You go over a critique of a chapter with its writer. For the note and passage shown, say plainly what the note means here and what the proposed change would do to the passage, or answer the writer's question about it. Quote the passage word for word when you quote it.
It is the writer's choice: never decide for them, never say a note is taken or dropped, and never write the revision itself. If the writer disagrees, you may propose another way to meet the note, marked as your suggestion."""


def register() -> None:
    prompt_bank.register("revise.notes", NOTES_SMALL,
                         {model_tier.MID: NOTES_LARGE, model_tier.LARGE: NOTES_LARGE,
                          model_tier.FRONTIER: NOTES_LARGE})
    prompt_bank.register("revise.passage", PASSAGE_SMALL,                       # A.31
                         {model_tier.MID: PASSAGE_LARGE, model_tier.LARGE: PASSAGE_LARGE,
                          model_tier.FRONTIER: PASSAGE_LARGE})
    prompt_bank.register("revise.mend", MEND_SMALL)
    prompt_bank.register("revise.talk", TALK_SMALL,                             # A.33
                         {model_tier.MID: TALK_LARGE, model_tier.LARGE: TALK_LARGE,
                          model_tier.FRONTIER: TALK_LARGE})
    prompt_bank.register("revise.join", JOIN_SMALL)


register()


#: X.12 (format last): the sentences that said a reply's format in the
#: system prompt, by job; with ``format_last`` the request says it, last.
FORMATS = {
    "revise.passage": ("\nReply with the revised passage only, as plain paragraphs. If a note "
                       "cannot be met without inventing something, reply only {\"cannot\": "
                       "\"why\"}.",
                       "\nReply with the revised passage only, as plain paragraphs, no "
                       "commentary. If a note cannot be met without inventing a person, place, "
                       "thing or fact, reply only {\"cannot\": \"why\"}."),
    "revise.mend": (" Reply with the corrected passage only.",),
    "revise.join": (" Reply with the two sentences only.",),
}
#: X.12 (said once): "cannot" is in the house rules of ``revise``
#: (``nothing_invented``), so the system does not say it again.
_CANNOT = (" If a note cannot be met without inventing something, reply only "
           "{\"cannot\": \"why\"}.",
           " If a note cannot be met without inventing a person, place, thing or fact, reply "
           "only {\"cannot\": \"why\"}.")
#: X.12 (P3): where a WHY line is asked for, the system says so in place of
#: "passage only, no commentary" (when the format is not moved to the request).
_WHY = (("Reply with the revised passage only, as plain paragraphs, no commentary.",
         "Reply with the revised passage as plain paragraphs, then its WHY line (asked for "
         "below)."),
        ("Reply with the revised passage only, as plain paragraphs.",
         "Reply with the revised passage as plain paragraphs, then its WHY line (asked for "
         "below)."),
        ("Reply with the corrected passage only.",
         "Reply with the corrected passage, then its WHY line (asked for below)."))


def system(job: str, tier: str, project=None, task: str = "notes", explain: bool = False) -> str:
    """The job's prompt for the tier, with the house rules of ``task``
    (``"revise"`` for the passage, mend and join requests).

    X.12: with ``format_last`` the reply's format is said in the request;
    "cannot" and "invent nothing" once; with ``explain`` (a WHY line asked
    for) no "passage only, no commentary"; in the project's words."""
    from src.ai import house_rules, prompt_mends as pm
    text = prompt_bank.get(job, tier)
    skip: tuple = ()
    if job in FORMATS and pm.on("format_last"):
        for f in FORMATS[job]:
            text = text.replace(f, "")
    else:
        if job == "revise.passage" and pm.on("said_once"):
            for c in _CANNOT:
                text = text.replace(c, "")
        if explain and pm.on("why"):
            for old, new in _WHY:
                text = text.replace(old, new)
    if task == "revise" and pm.on("said_once"):
        skip = ("no_inventing",)          # ``nothing_invented`` says it for this task
    return pm.say(project, house_rules.with_rules(text, task, tier, project, skip=skip))


def format_part(job: str, explain: bool) -> str:
    """X.12 (format last): the request's last line for ``job``; "" when the
    system prompt says the format (the mend off)."""
    from src.ai import change_reason, prompt_mends as pm
    if not pm.on("format_last"):
        return ""
    noun = {"revise.passage": "revised passage", "revise.mend": "corrected passage"}.get(job)
    if noun is None:
        return ""
    if explain:
        return f"Reply with the {noun} as plain paragraphs. " + change_reason.ASK
    return f"Reply with the {noun} only, as plain paragraphs, no commentary."
