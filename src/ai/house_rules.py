"""The house rules every model is given, by task and tier (piece A.6, 3 Dec).

Before A.6 the only shared rules were ``editorial_standards`` (critique,
the editorial letter, passage critique); "do not invent" was written 22
times in different words, and no prompt carried the writer's spelling or
their do-not-write list. Here each rule is written once, with:

* the tasks it applies to (``"*"`` for every task);
* a short wording (small and mid models) and a full one (large and
  frontier);
* where the app checks it in code, if it does (said in :data:`CHECKED`).

:func:`block` gives the rules for one request; rules that need the
project (the kind's words, the spelling, the do-not-write list) read it.
A small model gets the short wording of the rules for its task only.

No Qt here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, List, Optional, Tuple

from src.ai import model_tier

WRITING = ("chat", "writer", "rephrase", "long_form", "passage", "mend")
#: X.12 (P3): tasks whose reply is prose only: told "do not invent story
#: facts" alone, never "if the project does not say, say so".
PROSE_ONLY = ("long_form", "revise", "rephrase", "mend", "lines")
#: S.10: "lines" is a task whose whole reply the app reads line by line: it
#: is told not to invent, never to "say so" outside the lines asked for.
#: X.12 (P3): "do not invent story facts" for a prose-only task.
PROSE_NO_INVENTING = ("Do not invent story facts.",
                      "Do not invent story facts: names, events, relationships or details the "
                      "project does not hold.")
JUDGING = ("critique", "tests", "passage", "revise_talk")


@dataclass
class Rule:
    name: str
    tasks: Tuple[str, ...]                     # "*" for every task
    short: str
    full: str
    needs: Optional[Callable[[Any], str]] = None   # the project's own words, or "" to leave it out


def _kind_words(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        if project is None or pk.unchanged(project):
            return ""
        from src.ai import prompt_mends as pm
        if pm.on("kind"):              # X.12: the line itself in the project's words
            return (f"This project calls each part “{pk.word(project, 'chapter')}” and the "
                    f"whole “{pk.word(project, 'manuscript')}”: use those words.")
        return (f"Call a chapter “{pk.word(project, 'chapter')}” and the manuscript "
                f"“{pk.word(project, 'manuscript')}”, as this project does.")
    except Exception:
        return ""


def _spelling(project: Any) -> str:
    try:
        from src.utils import spelling_varieties as sv
        cur = sv.current()
    except Exception:
        return ""
    if cur.get("british") and cur.get("period"):
        return "Use British spelling; older spellings the writer uses are deliberate."
    if cur.get("british"):
        return "Use British spelling (colour, realise, travelled)."
    if cur.get("period"):
        return "Older spellings the writer uses are deliberate: keep them."
    return "Use American spelling (color, realize, traveled), as the writer does."


def _do_not_write(project: Any) -> str:
    try:
        from src.data import prose_extras
        rules = prose_extras.rules(getattr(project, "prose_profile", None))
    except Exception:
        return ""
    if not rules:
        return ""
    return "Never write these (the writer's do-not-write list): " + "; ".join(rules[:30]) + "."


RULES: List[Rule] = [
    Rule("no_inventing", ("*",),
         "Do not invent story facts. If the project does not say, say so.",
         "Do not invent story facts: names, events, relationships or details the project "
         "does not hold. When the project does not say, say so plainly, or offer a "
         "suggestion marked as yours."),
    Rule("private", ("*",),
         "Never repeat anything marked private or off the record.",
         "Never repeat anything marked private or off the record, a source's contact "
         "details, or a reader's name, in a reply, a search or anything written for "
         "export."),
    Rule("kind_words", ("*",), "", "", _kind_words),
    Rule("spelling", WRITING + ("revise",), "", "", _spelling),
    Rule("do_not_write", WRITING + ("revise",), "", "", _do_not_write),
    Rule("quote_exactly", JUDGING + ("chat",),
         "Quote the manuscript word for word, or not at all.",
         "When you quote the manuscript, quote it word for word and say which chapter; "
         "never paraphrase inside quotation marks."),
    Rule("a_note_not_a_flag", JUDGING,
         "Your judgement is a suggestion for the writer, not a ruling.",
         "Your judgement is offered as a note for the writer to weigh, not a ruling: say "
         "how sure you are when it matters."),
    Rule("format", ("*",),
         "Write any tag or format exactly as shown.",
         "When the instructions give a tag or a format for your reply, write it exactly "
         "as shown: the app reads it, and a tag written differently is not run."),
    Rule("only_what_is_asked", ("chat", "interview"),   # A.9: small models added a plot event to every scene
         "Add nothing to the project unless the writer asks you to add or keep it.",
         "Add nothing to the project (no tag) unless the writer asks you to add, keep or "
         "change something; a scene, a description or an answer adds nothing."),
    Rule("builds_on_the_conversation", ("chat", "writer", "interview"),   # 3 Dec: "update her page" used only the new fact
         "A follow-up builds on this conversation: when asked to update something you just "
         "reviewed or discussed, use what your earlier replies found as well as the new detail.",
         "Treat this conversation as one piece of work: each message builds on the ones "
         "before. When the writer asks you to update, add to or rewrite something you have "
         "just reviewed or discussed, use what your earlier replies found or proposed as well "
         "as the new detail, unless the writer says to use only the new one; say in one line "
         "what you took from earlier."),
    # A.21 (4 Dec): the drafting interview asks; it does not write.
    Rule("own_words", ("interview", "ideas", "outline"),
         "Use the project's own names and the writer's own words for their story.",
         "Use the project's own names and the writer's own words for their story; when you "
         "offer a choice, say what in the project it rests on (a page, a chapter, the plot)."),
    Rule("asks_before_writing", ("interview",),
         "Do not write the chapter or its outline until the app says the questions are done.",
         "Do not write the chapter, a scene or its outline until the app says the questions "
         "are done: ask, and offer choices that rest on the project, nothing more."),
    # A.22 (4 Dec): an idea is the chat's offer, never the writer's plan.
    Rule("ideas_are_offers", ("interview", "ideas", "outline"),
         "An idea is an offer. Label it as yours. Never write an idea into the plan, the "
         "outline or the prose unless the writer chose it.",
         "An idea is an offer. Label it as yours. Never write an idea into the plan, the "
         "outline or the prose unless the writer chose it; say what each rests on in the "
         "project and list anything new it would add."),
    # A.23 (4 Dec): a drafted chapter is written piece by piece.
    Rule("only_this_beat", ("long_form",),
         "Write this beat and stop where the outline ends it. Do not resolve what a later beat "
         "resolves.",
         "Write this beat and stop where the outline ends it. Do not resolve what a later beat "
         "resolves, and do not deliver the payoff before its beat."),
    Rule("holds_the_chapter", ("long_form",),
         "Keep every fact, place, time and object as the chapter so far has them.",
         "Keep every fact, place, time and object as the chapter so far has them: who is "
         "present, who has gone, what each person knows and holds."),
    Rule("the_writers_voice", WRITING + ("revise",),
         "Keep the writer's voice, tense and point of view.",
         "Keep the writer's voice, tense and point of view; match the Prose Profile's "
         "targets; never lecture the writer about their own style unless asked."),
]

# A.31 (4 Dec): a chapter revised from its critique, passage by passage.
RULES += [
    Rule("change_what_the_note_asks", ("revise",),
         "Mend what the notes name and nothing else. A sentence no note touches comes back "
         "word for word.",
         "Mend what the notes name and nothing else. Every sentence no note touches comes "
         "back word for word, punctuation included; do not polish, tighten or modernise it."),
    Rule("keep_what_happens", ("revise",),
         "Keep every event, fact, name, object and outcome, in the same order.",
         "No event, fact, name, object, order of events or outcome changes unless a note "
         "says so in the writer's words."),
    Rule("nothing_invented", ("revise",),
         "Add no new person, place, thing or fact. If a note cannot be met without one, "
         "answer {\"cannot\": \"why\"}.",
         "Add no new person, place, thing or fact. If a note cannot be met without one, "
         "answer only {\"cannot\": \"why\"} and change nothing."),
    Rule("the_writers_lines", ("revise",),
         "A line marked as the writer's own stays word for word.",
         "A line marked as the writer's own stays word for word, even when a note is about "
         "its paragraph."),
    Rule("no_larger_than_needed", ("revise",),
         "Stay within a third of the passage's length unless a note asks for a cut.",
         "Keep the passage within a third of its length, longer or shorter, unless a note "
         "asks for a cut or for more."),
    Rule("it_flows", ("revise",),
         "The passage must read on from the text before it and into the text after it. You "
         "may change the sentence next to a mend to make the join read naturally; never the "
         "text outside the passage.",
         "The passage must read as one piece with what comes before and after it: its first "
         "sentence follows from the one before it, its last leads into the one after, and "
         "nothing refers to something a change removed. To make a join read naturally you may "
         "change the sentence next to a mend, inside the passage; never ask for the text "
         "outside the passage to change."),
]

#: Rules the app also checks in code, after the reply.
CHECKED = {"private": "privacy.redact on tool results; web searches refused",
           "do_not_write": "prose_extras.broken on writing (A.7)",
           "quote_exactly": "find_quote in the tests",
           "format": "tool_registry and its repair round (A.5)"}


def applies(rule: Rule, task: str) -> bool:
    return "*" in rule.tasks or task in rule.tasks


def lines(task: str, tier: str, project: Any = None, skip: Tuple[str, ...] = ()) -> List[str]:
    """The rules for one request, each as one line. ``skip``: rules the
    prompt itself already says (X.12: said once)."""
    if project is None:
        try:
            from src.models import project_kind as pk
            project = pk.current()
        except Exception:
            project = None
    small = tier in (model_tier.SMALL, model_tier.MID, model_tier.NONE, "")
    out: List[str] = []
    from src.ai import prompt_mends as pm
    prose = task in PROSE_ONLY and pm.on("prose_only")
    for r in RULES:
        if not applies(r, task) or r.name in skip:
            continue
        if r.name == "no_inventing" and prose:
            out.append(PROSE_NO_INVENTING[0 if small else 1])
            continue
        if r.needs is not None:
            words = r.needs(project)
            if words:
                out.append(words)
            continue
        text = r.short if small else r.full
        if text:
            from src.ai import prompt_standard as ps          # S.10: in the kind's words
            out.append(ps.words(project, text))
    return out


def block(task: str, tier: str, project: Any = None, skip: Tuple[str, ...] = ()) -> str:
    """The HOUSE RULES block for one request ("" when no rule applies)."""
    got = lines(task, tier, project, skip)
    if not got:
        return ""
    out = "=== HOUSE RULES ===\n" + "\n".join(f"- {line}" for line in got)
    if task == "chat":                     # A.51: the chat's story outline; no card, no change
        out = _with_genre(out, tier, project)
    elif task == "writer":                 # A.52: Write mode drafts: the short draft part
        out = _with_genre(out, tier, project, use="draft")
    return out


def _with_genre(text: str, tier: str, project: Any, use: str = "outline") -> str:
    try:
        from src.data import genre_cards as gc
        if project is None:
            from src.models import project_kind as pk
            project = pk.current()
        part = gc.for_task(project, use, tier)
    except Exception as e:                                  # noqa: BLE001
        print(f"[genre] {e}")
        return text
    if part and use == "draft":
        part = "=== WHAT A READER OF THE GENRE EXPECTS ===\n" + part
    return f"{text}\n\n{part}" if part else text


def with_rules(prompt: str, task: str, tier: str, project: Any = None,
               skip: Tuple[str, ...] = ()) -> str:
    """``prompt`` with the house rules after it (once). ``skip``: rules the
    prompt itself already says."""
    if "=== HOUSE RULES ===" in (prompt or ""):
        return prompt
    rules = block(task, tier, project, skip)
    return f"{prompt.rstrip()}\n\n{rules}" if rules else prompt


def tier_for(llm: Any, on_device: bool = False) -> str:
    """The tier for a feature that may run a model on this computer
    without a client (the Rephrase window's own local model): small."""
    if llm is not None:
        return model_tier.tier_of(llm)
    return model_tier.SMALL if on_device else model_tier.MID
