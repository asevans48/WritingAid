"""After an outline is agreed: a moment the genre usually owes that no
beat seems to hold (piece A.51).

By rule, no model: ``genre_cards.owed_missing`` lists the owed moments
for the chapter's part of the story. The chat asks about at most two, each
once per project (kept in the drafting file, ``Sessions.genre_asked``, not
the project's): "No beat seems to hold the unmasking. On purpose?" with

* **Yes, on purpose**: adds a line to **On purpose** (the project saves it
  from then on, and only then);
* **Add a beat**: proposes the beat and asks before the plan changes
  (``update_chapter_plan``, the plan change the outline itself uses);
* **Leave it**: nothing changes.

Nothing is refused or marked wrong for leaving the usual shape. A kind
without genre figures is asked nothing.
"""

from __future__ import annotations

from typing import Any, List, Tuple

from src.data import genre_cards as gc
from src.data import prose_extras as px

MOST = 2


def key(card: Any, conv: Any) -> str:
    return f"{card.key}.{conv.id}"


def to_ask(project: Any, chapter: Any, asked: List[str]) -> List[Tuple[Any, Any]]:
    """The moments to ask about now: missing, never asked, at most two."""
    cards = gc.cards_for(project)
    if not cards:
        return []
    out = [(c, v) for c, v in gc.owed_missing(cards, project, chapter)
           if key(c, v) not in asked]
    return out[:MOST]


def purpose_line(cards: List[Any], conv: Any) -> str:
    """A line for **On purpose** that the cards read as this convention."""
    name = conv.name[0].lower() + conv.name[1:]
    line = f"Without {name}"
    hits = gc.standing(cards, [line]).matched
    if not hits or all(cid != conv.id for _k, cid in hits[0][1]):
        longest = max(conv.words, key=len) if conv.words else conv.id
        line = f"{line} ({longest})"
    return line


def after_outline(flow: Any) -> int:
    """Ask about the missing moments for ``flow``'s chapter; how many were
    asked. Called once an outline is agreed."""
    store = getattr(flow, "store", None)
    asked = getattr(store, "genre_asked", None)
    if asked is None:
        return 0
    project, chapter, host = flow.project, flow.chapter, flow.host
    todo = to_ask(project, chapter, asked)
    for card, conv in todo:
        asked.append(key(card, conv))
        host.links(gc.owed_question(conv), [
            ("Yes, on purpose", _yes(flow, card, conv)),
            ("Add a beat", _add(flow, conv)),
            ("Leave it", lambda: "Left as it is.")])
    if todo:
        flow.save()
    return len(todo)


def _yes(flow: Any, card: Any, conv: Any):
    def run() -> str:
        pp = getattr(flow.project, "prose_profile", None)
        if pp is None:
            return ""
        line = purpose_line(gc.cards_for(flow.project) or [card], conv)
        px.set_purposes(pp, px.purposes(pp) + [line])
        changed = getattr(flow.host, "profile_changed", None)
        if callable(changed):
            changed()
        return f"Added to On purpose on Prose Profile: “{line}”."
    return run


def _add(flow: Any, conv: Any):
    def run() -> str:
        beat = {"text": conv.name, "description": conv.usually}
        label = getattr(flow, "label", "the chapter")

        def yes() -> str:
            return flow.host.apply("update_chapter_plan",
                                   {"chapter_id": getattr(flow.chapter, "id", ""),
                                    "add_events": [beat]})
        flow.host.links(f"Add the beat “{conv.name}” to the end of {label}'s plan?",
                        [("Yes, add it", yes), ("No", lambda: "Not added.")])
        return ""
    return run


def owed_words(project: Any) -> str:
    """For "what does the genre usually owe?": the cards' owed moments and
    which the story's plan seems not to hold (no model)."""
    cards = gc.cards_for(project)
    if not cards:
        return "No genre card is read for this project (Prose Profile ▸ Genre)."
    stand = gc.standing(cards, px.purposes(getattr(project, "prose_profile", None)))
    missing = {key(c, v) for c, v in gc.owed_missing(cards, project)}
    lines = [f"What readers of {gc.blend(cards).name} usually expect to find (from the genre "
             "cards; questions, not rules):"]
    for card in cards:
        for c in card.conventions:
            if not c.owed:
                continue
            if stand.is_broken(card.key, c.id):
                how = "you break this on purpose"
            elif key(card, c) in missing:
                how = "no beat or outline field seems to hold it yet"
            else:
                how = "the plan seems to hold it"
            lines.append(f"- **{c.name}** ({card.name}): {c.usually} ({how})")
    if len(lines) == 1:
        lines.append("- No one moment: this genre owes none in particular.")
    return "\n".join(lines)
