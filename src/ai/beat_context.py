"""What the talk about a beat knows of the story (A.60, 7 Dec).

The writer: "bring in the context, worldbuilding, characters, manuscript,
and chapter as relevant to help develop the beat which could result in
changes or even deletion … The genre is also relevant as are other
critical factors."

Before A.60 the talk (A.57) was given the chapter's beat titles and its
last 80 words. :func:`for_talk` gives it, sized to the model's room
(:data:`ROOM`):

* the chapter's beats, each marked written or to come, this one pointed at;
* the chapter's plan and what the project holds for it, from the drafting
  brief (``draft_brief``, gathered once a run: the people's pages and what
  the earlier chapters established about them, the places, the story so
  far, the facts, the plot and its open threads, the writer's decisions,
  the voice);
* the world and the encyclopedia as the beat names them
  (``beat_draft.world_part``);
* how the chapter written so far ends;
* the genre, as the Critique reads it (the promise, the conventions as
  questions, what the writer breaks on purpose), when the project has a
  card (``genre_cards.for_task``, "critique", unmarked).

Every part is redacted (the brief's parts already are; the world, the
genre and the chapter's own text here). No Qt, no model.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

#: Characters of story context, by the talking model's tier.
ROOM = {"small": 6000, "mid": 12000, "large": 24000, "frontier": 32000, "none": 6000}
#: Words of the chapter written so far, by tier.
TAIL = {"small": 120, "mid": 300, "large": 800, "frontier": 1200, "none": 120}
#: The brief's parts the talk is given (``draft_brief.ORDER``).
PARTS = ("plan", "people", "places", "before", "so_far", "facts", "story", "decisions", "voice")


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


def beats_part(beats: Sequence[Dict[str, Any]], k: int, written: int) -> str:
    lines = []
    for i, b in enumerate(beats):
        mark = " (written)" if i < written else (" <- THIS ONE" if i == k else "")
        lines.append(f"{i + 1}. {_s(b.get('text'))}{mark}")
    return "THE CHAPTER'S BEATS:\n" + "\n".join(lines)


def genre_part(project: Any, tier: str) -> str:
    try:
        from src.data import genre_cards
        return genre_cards.for_task(project, "critique", tier, mark=False) or ""
    except Exception as e:                                  # noqa: BLE001
        print(f"[beat context] genre: {e}")
        return ""


def room_for(tier: str, llm: Any = None, reply_tokens: int = 700) -> int:
    """X.9: the tier's characters (:data:`ROOM`), never more than half of
    what ``llm``'s window leaves (``context_plan.ceiling``); the tier's
    figure when no model is given."""
    room = ROOM.get(tier, ROOM["mid"])
    if llm is None:
        return room
    try:
        from src.ai import context_plan
        return max(ROOM["small"] // 2, min(room, 4 * context_plan.ceiling(
            llm, room // 4 + 1, 0.5, reply_tokens)))
    except Exception:
        return room


def for_talk(project: Any, chapter: Any, beats: Sequence[Dict[str, Any]], k: int, *,
             brief: Any = None, written: str = "", done: Optional[int] = None,
             tier: str = "mid", private: Sequence[str] = (), llm: Any = None) -> str:
    """The story context for the talk about beat ``k``. ``written``: the
    chapter's text so far; ``done``: how many beats are written (``k``
    when not given). ``llm``: the talk's model; its window holds the
    tier's amount as a ceiling (X.9)."""
    tier = tier if tier in ROOM else "mid"
    private = list(private) or list(getattr(brief, "private", None) or [])
    room = room_for(tier, llm)
    from src.ai import prompt_mends as pm                   # X.12: headings in its words
    out: List[str] = [pm.say(project, "THE CHAPTER'S BEATS:\n")
                      + beats_part(beats, k, k if done is None else done)
                      [len("THE CHAPTER'S BEATS:\n"):]]
    beat = beats[k] if 0 <= k < len(beats) else {}
    world = ""
    try:
        from src.ai import beat_draft as bd
        world = bd.world_part(project, f"{_s(beat.get('text'))}. {_s(beat.get('description'))}",
                              private)
    except Exception as e:                                  # noqa: BLE001
        print(f"[beat context] world: {e}")
    genre = genre_part(project, tier)
    words = (written or "").split()
    tail = ""
    if words:
        n = TAIL[tier]
        tail = (pm.say(project, "THE CHAPTER SO FAR (as written) ENDS:\n")
                + ("…" if len(words) > n else "")
                + " ".join(words[-n:]))
    fixed = sum(len(x) for x in (world, genre, tail))
    if brief is not None:
        only = tuple(p for p in PARTS if not (p == "before" and words))
        try:
            text = brief.as_prompt(max(1500, room - fixed), only=only)
        except Exception as e:                              # noqa: BLE001
            print(f"[beat context] brief: {e}")
            text = ""
        if text.strip():
            out.append(text)
    from src.ai import subproject_uses as su; sub = su.text_for("beat", project, chapter, llm=llm, tier=tier)   # J.11: the other subprojects, when on
    out += [x for x in (world, sub, tail) if x]
    if genre and sum(len(x) for x in out) + len(genre) <= room + 2000:
        out.append(genre)                                    # A.52: the genre goes first
    text = "\n\n".join(out)
    if private:
        from src.ai import privacy
        text = privacy.redact(text, private)
    return text


def for_revision(project: Any, chapter: Any, passage: str = "", *, brief: Any = None,
                 tier: str = "mid", private: Sequence[str] = (), llm: Any = None) -> str:
    """A.58: the story context for the talk about a critique note. The same
    parts as :func:`for_talk` but for a whole chapter already written: the
    drafting brief (gathered here when not given), the world the note's
    passage names, and the genre as the Critique reads it; no beats and no
    chapter tail (the note's passage is given with the note). Redacted."""
    tier = tier if tier in ROOM else "mid"
    if brief is None and project is not None and chapter is not None:
        try:
            from src.ai import draft_brief
            brief = draft_brief.brief_for(project, chapter, large=tier in ("large", "frontier"))
        except Exception as e:                              # noqa: BLE001
            print(f"[beat context] revision brief: {e}")
    private = list(private) or list(getattr(brief, "private", None) or [])
    room = room_for(tier, llm)
    world = ""
    if passage.strip():
        try:
            from src.ai import beat_draft as bd
            world = bd.world_part(project, passage, private)
        except Exception as e:                              # noqa: BLE001
            print(f"[beat context] world: {e}")
    genre = genre_part(project, tier)
    out: List[str] = []
    if brief is not None:
        try:
            text = brief.as_prompt(max(1500, room - len(world) - len(genre)), only=PARTS)
        except Exception as e:                              # noqa: BLE001
            print(f"[beat context] brief: {e}")
            text = ""
        if text.strip():
            out.append(text)
    if world:
        out.append(world)
    from src.ai import subproject_uses as su; out += [x for x in [su.text_for("beat", project, chapter, llm=llm, tier=tier)] if x]   # J.11: the other subprojects, when on
    if genre and sum(len(x) for x in out) + len(genre) <= room + 2000:
        out.append(genre)
    text = "\n\n".join(out)
    if private:
        from src.ai import privacy
        text = privacy.redact(text, private)
    return text
