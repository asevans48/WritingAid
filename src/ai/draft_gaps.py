"""What a chapter cannot be drafted without (piece A.13, 4 Dec).

:func:`gaps` reads a :class:`~src.ai.draft_brief.Brief` and the answers
the writer has given so far, and lists what is missing, each as a
:class:`Gap`: what is missing in the writer's words, the question to ask,
where the answer is saved, the choices the project can offer, and one of
three weights:

* **must**: the chat will not draft without it (what happens; whose
  eyes, when the earlier chapters do not all share one; who is in it and
  where; the chapter's payoff: what turns and the moment the reader gets
  it; for a chapter with text, whether to go on or write afresh);
* **should**: asked; the writer may say "go on without", and the draft's
  report lists it as assumed;
* **nice**: asked once at the end.

The list is fixed here and tested; a model may add questions of its own
(A.21) but never removes one. No model, no Qt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

MUST, SHOULD, NICE = "must", "should", "nice"
WEIGHTS = (MUST, SHOULD, NICE)

#: Answer keys for the payoff (A.21 keeps the payoff in the session).
PAYOFF_KEYS = ("payoff_turns", "payoff_moment", "payoff_pays", "payoff_opens", "payoff_costs")


@dataclass
class Gap:
    key: str
    weight: str
    what: str                                  # what is missing, in the writer's words
    question: str
    saves_to: Tuple[str, ...] = ()            # (action, field…) the answer is kept with
    choices: List[str] = field(default_factory=list)
    group: str = ""                            # gaps asked together share a group


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _given(answers: Dict[str, Any], key: str) -> bool:
    v = answers.get(key)
    if isinstance(v, dict):
        return v.get("status") in ("given", "declined") or bool(_s(v.get("text")))
    return bool(_s(v))


def gaps(brief: Any, answers: Optional[Dict[str, Any]] = None) -> List[Gap]:
    """The open gaps for the brief's chapter, must-haves first."""
    answers = answers or {}
    pl = brief.planning
    word = brief.word()
    out: List[Gap] = []

    def add(g: Gap) -> None:
        if not _given(answers, g.key):
            out.append(g)

    project = brief.project
    char_names = [c.name for c in getattr(project, "characters", []) or [] if _s(c.name)]
    place_names = [p.name for p in (getattr(getattr(project, "worldbuilding", None), "places", [])
                                    or []) if _s(p.name)]
    events = list(getattr(pl, "events", []) or [])

    # ── Must ───────────────────────────────────────────────────────────
    if not _s(getattr(pl, "description", "")) and not events:
        add(Gap("what_happens", MUST, f"what happens in this {word}",
                f"What happens in this {word}? A few lines is enough.",
                ("update_chapter_plan", "description"), group="what"))
    povs = {p for p in brief.earlier_povs if p}
    if not _s(getattr(pl, "pov_character", "")) and len(povs) != 1:
        choices = sorted(povs) or [c.name for c in brief.people] or char_names[:5]
        add(Gap("pov", MUST, "whose eyes we are behind",
                f"Whose eyes are we behind in this {word}?",
                ("update_chapter_plan", "pov_character"), choices[:5], group="who"))
    if not brief.people and not brief.named_people:
        add(Gap("who", MUST, f"who is in this {word}", f"Who is in this {word}?",
                ("update_chapter_plan", "characters_featured"), char_names[:6], group="who"))
    if not brief.places and not brief.named_places:
        add(Gap("where", MUST, "where it happens", f"Where does this {word} happen?",
                ("update_chapter_plan", "locations"), place_names[:6], group="who"))
    add(Gap("payoff_turns", MUST, f"what has changed by the end of the {word}",
            f"What is different at the end of this {word} from its start: for someone, "
            "between people, in what is known, or in what is at stake?",
            ("session", "payoff", "turns"), group="payoff"))
    add(Gap("payoff_moment", MUST, "the moment the reader gets it",
            "Where does the reader get that: which scene, or which line?",
            ("session", "payoff", "moment"), group="payoff"))
    if _s(getattr(brief.chapter, "content", "")) or brief.parts.get("existing"):
        add(Gap("continue_or_afresh", MUST, f"whether to go on from where the {word} stops",
                f"This {word} has text already. Go on from where it stops, or write it "
                "afresh as a new revision (your text kept as the one before)?",
                ("session", "mode"), ["Go on from where it stops", "Write it afresh"]))

    # ── Should ─────────────────────────────────────────────────────────
    for e in events:
        if not _s(getattr(e, "description", "")) and not getattr(e, "completed", False):
            add(Gap(f"beat_outcome:{e.id}", SHOULD, f"what happens in the beat “{_s(e.text)}”",
                    f"In “{_s(e.text)}”, what happens, and what is different after it?",
                    ("update_chapter_plan", "update_event", e.id), group="beats"))
    for c in brief.people:
        if not _s(getattr(c, "want", "")):
            add(Gap(f"want:{c.name}", SHOULD, f"what {c.name} wants",
                    f"What does {c.name} want, here or in the story?",
                    ("update_element", "character", c.name, "want"), group="people"))
        if not _s(getattr(c, "speaking_style", "")):
            add(Gap(f"voice:{c.name}", SHOULD, f"how {c.name} talks",
                    f"How does {c.name} talk?",
                    ("update_element", "character", c.name, "speaking_style"), group="people"))
    for n in brief.named_people:
        add(Gap(f"page:{n}", SHOULD, f"who {n} is (there is no page for {n})",
                f"Who is {n}? I can make a page from your answer.",
                ("create_character", n), group="people"))
    for n in brief.named_places:
        add(Gap(f"place:{n}", SHOULD, f"what {n} is (there is no record of it)",
                f"What is {n} like? I can make a record from your answer.",
                ("create_place", n), group="places"))
    if not _s(getattr(pl, "timeline_position", "")) and brief.earlier:
        add(Gap("time", SHOULD, f"how long after the {word} before",
                f"How much time has passed since the {word} before?",
                ("update_chapter_plan", "timeline_position")))
    sp = getattr(project, "story_planning", None)
    threads = ([s.title for s in getattr(sp, "subplots", []) or [] if getattr(s, "status", "") == "active"]
               + [p.title for p in getattr(sp, "promises", []) or []]
               + [t.title for t in getattr(sp, "tensions", []) or []
                  if getattr(t, "current_state", "") != "resolved"])
    if threads and not (getattr(pl, "subplot_notes", None) or []):
        add(Gap("threads", SHOULD, f"which open threads this {word} moves",
                f"Which open threads does this {word} move, if any?",
                ("update_chapter_plan", "subplot_notes"), threads[:6]))
    from src.ai import prompt_standard                      # S.15: the kind's words
    add(Gap("payoff_pays", SHOULD, "what set the payoff up",
            prompt_standard.words(
                project, "What set that up: something earlier in this or another chapter (a "
                "promise, a tension, a question left open), or does this chapter set it up "
                "itself?", switch="kind_drafting"),
            ("session", "payoff", "pays"), threads[:4], group="payoff"))
    add(Gap("payoff_opens", SHOULD, "what the reader is left wanting",
            f"What is the reader left wanting from the next {word}, or does this one close?",
            ("session", "payoff", "opens"), group="payoff"))
    add(Gap("payoff_costs", SHOULD, "what it costs someone",
            "What does someone lose or risk for it?", ("session", "payoff", "costs"),
            group="payoff"))
    add(Gap("feel", SHOULD, "what the reader should feel or learn",
            "What should the reader feel or learn here?", ("session", "feel")))
    add(Gap("length", SHOULD, "the length wanted", f"About how long should the {word} be?",
            ("session", "length"), ["About as long as the others", "Shorter", "Longer"]))
    ppro = getattr(project, "prose_profile", None)
    if not (_s(getattr(pl, "tone", "")) or _s(getattr(pl, "pacing", ""))
            or _s(getattr(ppro, "tone", ""))):
        add(Gap("tone", SHOULD, "the tone and pace",
                f"What tone and pace do you want for this {word}?",
                ("update_chapter_plan", "tone")))
    add(Gap("own_lines", SHOULD, "lines you already hear",
            f"Are there lines you already hear for this {word}: the line the payoff turns "
            "on, an image, something someone says? I will use them word for word.",
            ("session", "own_lines")))

    # ── Nice ───────────────────────────────────────────────────────────
    add(Gap("anything_else", NICE, "anything else",
            "Anything else I should know: details, things to leave unsaid?",
            ("session", "notes")))
    order = {MUST: 0, SHOULD: 1, NICE: 2}
    return sorted(out, key=lambda g: order[g.weight])


def must_open(open_gaps: List[Gap]) -> List[Gap]:
    return [g for g in open_gaps if g.weight == MUST]


def story_gaps(project: Any, answers: Optional[Dict[str, Any]] = None) -> List[Gap]:
    """For outlining the chapters still to come: the main plot, how the
    story ends, and each lead's want and arc."""
    answers = answers or {}
    sp = getattr(project, "story_planning", None)
    out: List[Gap] = []

    def add(g: Gap) -> None:
        if not _given(answers, g.key):
            out.append(g)
    if not _s(getattr(sp, "main_plot", "")):
        add(Gap("main_plot", MUST, "the main plot", "What is the story, in a few lines?",
                ("update_story_outline", "main_plot")))
    fp = getattr(sp, "freytag_pyramid", None)
    ends = _s(getattr(fp, "resolution", "")) or any(
        getattr(e, "stage", "") == "resolution" for e in getattr(fp, "events", []) or [])
    if not ends:
        add(Gap("ending", MUST, "how the story ends", "How does the story end?",
                ("update_story_outline", "resolution")))
    for c in getattr(project, "characters", []) or []:
        if getattr(c, "character_type", "") not in ("protagonist", "antagonist"):
            continue
        if not _s(c.want):
            add(Gap(f"want:{c.name}", MUST, f"what {c.name} wants", f"What does {c.name} want?",
                    ("update_element", "character", c.name, "want")))
        if not _s(c.character_arc):
            add(Gap(f"arc:{c.name}", SHOULD, f"how {c.name} changes",
                    f"How does {c.name} change over the story?",
                    ("update_element", "character", c.name, "character_arc")))
    return out
