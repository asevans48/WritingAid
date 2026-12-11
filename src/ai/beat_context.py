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


def for_talk(project: Any, chapter: Any, beats: Sequence[Dict[str, Any]], k: int, *,
             brief: Any = None, written: str = "", done: Optional[int] = None,
             tier: str = "mid", private: Sequence[str] = ()) -> str:
    """The story context for the talk about beat ``k``. ``written``: the
    chapter's text so far; ``done``: how many beats are written (``k``
    when not given)."""
    tier = tier if tier in ROOM else "mid"
    private = list(private) or list(getattr(brief, "private", None) or [])
    room = ROOM[tier]
    out: List[str] = [beats_part(beats, k, k if done is None else done)]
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
        tail = ("THE CHAPTER SO FAR (as written) ENDS:\n" + ("…" if len(words) > n else "")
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
    out += [x for x in (world, tail) if x]
    if genre and sum(len(x) for x in out) + len(genre) <= room + 2000:
        out.append(genre)                                    # A.52: the genre goes first
    text = "\n\n".join(out)
    if private:
        from src.ai import privacy
        text = privacy.redact(text, private)
    return text
