"""The genre part of the critique's prompts, and reading its mark (A.50).

The cards (``src/data/genre_cards.py``) give what a genre promises as
questions; this module puts that part into the prompts that already name
the genre, and reads the answers back:

* ``line(analyzer, genre, text)``: the four reports' ``Genre:`` line,
  byte for byte today's when no card is read, today's line and the genre
  part when one is;
* ``critique_part(project, llm, compact, text)``: the part itself, the
  short card for a small or mid model, nothing when the model's room
  would not hold it beside the chapter (the part goes before the text
  does);
* ``join(text, project, llm, ...)``: ``text`` with the part after it;
* ``convention_of(words)``, ``shown(words)``, ``show_section(section)``,
  ``mark_note(note)``: a note that ends "(genre: Fair play)" is shown as
  "(The model's reading, from the genre's convention: Fair play.)", and
  as a revision note it is a minor note of the model's that a revision
  takes only when the writer names it (``asks_tick``).

No Qt. Nothing here calls a model.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional, Tuple

from src.data import genre_cards as gc

MARK_RE = re.compile(r"\s*\(\s*genre\s*:\s*([^()\n]{2,80}?)\s*\)\s*\.?", re.I)
SHOWN = "(The model's reading, from the genre's convention: {name}.)"
SHOWN_RE = re.compile(r"\s*\(The model's reading, from the genre's convention: "
                      r"([^()\n]{2,80}?)\.\)")
SOURCE = "genre:"
OTHER_PROMPT_TOKENS = 1500          # the rest of a report's prompt, roughly


# ── Which tier, and whether it fits ───────────────────────────────────

def _tier(llm: Any, compact: bool) -> str:
    from src.ai import model_tier as mt
    if llm is not None:
        try:
            return mt.tier_of(llm)
        except Exception:                                   # noqa: BLE001
            pass
    return mt.SMALL if compact else mt.LARGE


def _fits(llm: Any, part: str, text: str) -> bool:
    """Whether the part fits beside the chapter in the model's known room
    (an unknown room: yes; the chapter is cut to its own limit anyway)."""
    if llm is None:
        return True
    from src.ai import model_room as mr
    r = mr.room(llm)
    if not (r.known and r.context):
        return True
    need = mr.tokens(text) + mr.tokens(part) + (r.reply or 1000) + OTHER_PROMPT_TOKENS
    return need <= r.context * 0.9


def critique_part(project: Any, llm: Any = None, compact: bool = False, text: str = "",
                  use: str = "critique", mark: bool = True) -> str:
    """The genre part for ``use``: "" with no card; the short card when the
    full one would not fit; "" when neither fits."""
    from src.ai import model_tier as mt
    tier = _tier(llm, compact)
    part = gc.for_task(project, use, tier, mark=mark)
    if not part or _fits(llm, part, text):
        return part
    if tier not in (mt.NONE, mt.SMALL, mt.MID):
        short = gc.for_task(project, use, mt.SMALL, mark=mark)
        if short and _fits(llm, short, text):
            return short
    return ""


def line(analyzer: Any, genre: Any, text: str = "") -> str:
    """The reports' ``Genre:`` line (A.50: a call line in each prompt)."""
    base = f"Genre: {genre.name} — {genre.notes}"
    try:
        llm = getattr(analyzer, "_llm", None) or getattr(analyzer, "primary_llm", None)
        part = critique_part(getattr(analyzer, "project", None), llm,
                             bool(getattr(analyzer, "compact", False)), text)
    except Exception as e:                                  # noqa: BLE001
        print(f"[genre] {e}")
        return base
    return f"{base}\n\n{part}\n" if part else base


def join(text: str, project: Any, llm: Any = None, compact: bool = False, *,
         chapter: str = "", mark: bool = True) -> str:
    """``text`` with the genre part after it; ``text`` unchanged with none."""
    try:
        part = critique_part(project, llm, compact, chapter, mark=mark)
    except Exception as e:                                  # noqa: BLE001
        print(f"[genre] {e}")
        return text
    return f"{text.rstrip()}\n\n{part}" if part else text


def passage_part(project: Any, compact: bool = False, text: str = "") -> str:
    """The part for the passage's context, under its own heading there
    (``PassageContext.sections``), so without the part's first line."""
    try:
        part = critique_part(project, None, compact, text)
    except Exception as e:                                  # noqa: BLE001
        print(f"[genre] {e}")
        return ""
    return part.split("\n", 1)[1] if "\n" in part else ""


# ── Reading the mark ──────────────────────────────────────────────────

def _key(s: str) -> str:
    s = re.sub(r"[_\-]+", " ", (s or "").lower())
    s = re.sub(r"[^a-z0-9 ]+", "", s)
    s = " ".join(s.split())
    return s[4:] if s.startswith("the ") else s


def find(name: str, cards: Optional[List[Any]] = None) -> Optional[Tuple[Any, Any]]:
    """(card, convention) named ``name`` (any case and spacing; with or
    without "the"; by its name or its id), or None."""
    want = _key(name)
    if not want:
        return None
    for card in (cards if cards is not None else gc.all_cards()):
        for c in card.conventions:
            if want in (_key(c.name), _key(c.id)):
                return card, c
    return None


def convention_of(words: str, cards: Optional[List[Any]] = None
                  ) -> Tuple[str, Optional[Any], Optional[Any]]:
    """(the words without the mark, card, convention). A mark naming no
    convention is left as plain words: (words, None, None)."""
    for rx in (MARK_RE, SHOWN_RE):
        for m in rx.finditer(words or ""):
            hit = find(m.group(1), cards)
            if hit is not None:
                clean = (words[:m.start()] + words[m.end():]).strip()
                return clean, hit[0], hit[1]
    return words, None, None


def shown(words: str, cards: Optional[List[Any]] = None) -> str:
    """Each mark that names a convention, shown as the model's reading."""
    if not words or "genre" not in words.lower():
        return words

    def one(m: "re.Match") -> str:
        hit = find(m.group(1), cards)
        return " " + SHOWN.format(name=hit[1].name) if hit else m.group(0)
    return MARK_RE.sub(one, words)


def show_section(section: Any) -> None:
    """A report section's narrative and lists, marks shown (a call line
    in ``_BaseAnalyzer.run``)."""
    try:
        if "genre" not in (getattr(section, "narrative", "") or "").lower() and not any(
                "genre" in str(x).lower() for name in ("major_issues", "minor_issues",
                                                      "suggestions")
                for x in (getattr(section, name, None) or [])):
            return
        cards = gc.all_cards()
        section.narrative = shown(section.narrative or "", cards)
        for name in ("major_issues", "minor_issues", "suggestions"):
            items = getattr(section, name, None)
            if items:
                setattr(section, name, [shown(x, cards) if isinstance(x, str) else x
                                        for x in items])
    except Exception as e:                                  # noqa: BLE001
        print(f"[genre] {e}")


def mark_note(note: Any, cards: Optional[List[Any]] = None) -> Any:
    """A revision note from a convention: the model's, minor, its source
    ``genre:<convention id>``, shown with the convention's name."""
    for attr in ("problem", "fix"):
        clean, _card, conv = convention_of(getattr(note, attr, "") or "", cards)
        if conv is None:
            continue
        setattr(note, attr, clean)
        note.problem = f"{note.problem.rstrip()} {SHOWN.format(name=conv.name)}".strip()
        note.source = SOURCE + conv.id
        note.by = "model"
        note.weight = "minor"
        break
    return note


def asks_tick(note: Any) -> bool:
    """A note a revision takes only when the writer names it (never in
    "do them all" or "the major ones")."""
    return str(getattr(note, "source", "") or "").startswith(SOURCE)
