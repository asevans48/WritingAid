"""A card's text from any subproject (piece B.4; subproject_studios.md,
*Bring in ▸ A part's text*).

A card reads the text of its own part. Under a new Video whose script is
empty, or when the writer pulls a part of another subproject into it, the
card's text is somewhere else. This module notes where, and gives every
reader one answer for "this card's text".

**Stored** in ``<project>.studios.json`` (B.1's file) under one key, by
card id, through ``studio_store.change`` (every other key kept; nothing
written for a card that reads its own part; the file is made only by the
first note)::

    {"sources": {"scene_1a2b3c4d5e": {"scope": "main", "chapter": "<part id>"}}}

* ``scope`` is the subproject the part was in when noted (``"main"`` for
  the first, else its id); the part is found by its id wherever it is now.
* A note naming a part or a subproject that is gone is kept and ignored.
* A part given a new id by a move takes its notes with it
  (``follow_chapters``, called by ``chapter_move``).

**The card's text** (``part_for``, ``text_for``): its own part's, when
that part has any text; else its noted source's; else the first of its
part's **Adapted from** sources (G.2), in the order they are listed; else
its own part (empty), or none.

A card is anything with an ``id`` and a ``chapter_id`` (a ``Scene``, a
deck). Nothing here adds a field to a Studio model. No Qt; no model.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, Optional, Sequence, Tuple

KEY = "sources"
MAIN = "main"


def _key(scope: Any) -> str:
    return scope or MAIN


def _find(project: Any, chapter_id: Optional[str]) -> Tuple[Optional[str], Any]:
    """(scope key, part) for a part id in any subproject; (None, None) when
    no subproject has it."""
    if project is None or not chapter_id:
        return None, None
    finder = getattr(project, "find_chapter_with_scope", None)
    if finder is None:                       # a project-like object: its open manuscript
        ms = getattr(project, "manuscript", None)
        ch = next((c for c in (getattr(ms, "chapters", None) or [])
                   if getattr(c, "id", "") == chapter_id), None)
        return (None, None) if ch is None else (_key(getattr(project, "active_subproject_id", None)), ch)
    try:
        scope, ch = finder(chapter_id)
    except Exception:
        return None, None
    if ch is None:
        return None, None
    return _key(scope), ch


def _text(ch: Any) -> str:
    return (getattr(ch, "content", "") or "") if ch is not None else ""


def _id_of(card: Any) -> str:
    if isinstance(card, str):
        return card
    return getattr(card, "id", "") or ""


# ── The note ───────────────────────────────────────────────────────────

def stored(project: Any) -> Dict[str, Any]:
    """The key as stored (a copy; {} when none)."""
    from src.data import studio_store
    try:
        part = studio_store.load(project).get(KEY)
    except Exception:
        return {}
    return dict(part) if isinstance(part, dict) else {}


def source_of(project: Any, card: Any) -> Optional[Tuple[str, str]]:
    """``(scope, chapter id)`` as noted for a card (or a card id); None when
    it has no note. The part may be gone: ``part_for`` checks."""
    entry = stored(project).get(_id_of(card))
    if not isinstance(entry, dict):
        return None
    scope, chapter = entry.get("scope"), entry.get("chapter")
    if not isinstance(chapter, str) or not chapter:
        return None
    return (scope if isinstance(scope, str) and scope else MAIN), chapter


def note_all(project: Any, notes: Iterable[Tuple[str, Any, str]]) -> bool:
    """Note several cards' sources in one write: ``(card id, scope,
    chapter id)`` each. True when the file holds them."""
    todo = [(str(cid), _key(scope), str(ch)) for cid, scope, ch in notes if cid and ch]
    if not todo:
        return False
    from src.data import studio_store

    def fn(data: Dict[str, Any]) -> Any:
        part = data.get(KEY, {})
        if not isinstance(part, dict):
            return False                     # a newer app's shape: not ours to overwrite
        for cid, scope, ch in todo:
            entry = part.get(cid) if isinstance(part.get(cid), dict) else {}
            entry = dict(entry)
            entry["scope"], entry["chapter"] = scope, ch     # other keys in it kept
            part[cid] = entry
        data[KEY] = part
    return studio_store.change(project, fn)


def note(project: Any, card_id: str, scope: Any, chapter_id: str) -> bool:
    """Note that the card ``card_id`` reads ``chapter_id`` (a part of
    ``scope``: ``"main"``, None or a subproject's id)."""
    return note_all(project, [(card_id, scope, chapter_id)])


def forget(project: Any, card_id: str) -> bool:
    """Take a card's note away. Nothing is written (and no file made) when
    it has none. True when it has none now."""
    card_id = _id_of(card_id)
    if card_id not in stored(project):
        return True
    from src.data import studio_store

    def fn(data: Dict[str, Any]) -> Any:
        part = data.get(KEY)
        if not isinstance(part, dict):
            return False
        part.pop(card_id, None)
        if part:
            data[KEY] = part
        else:
            data.pop(KEY, None)
    return studio_store.change(project, fn)


def chosen(project: Any, card: Any, chapter_id: str, own_scope: Any) -> bool:
    """The writer chose ``chapter_id`` for ``card`` in a list of the Studio
    of ``own_scope`` (None: the open subproject's; Pull from chapter). A part of that subproject is the
    card's own: its note goes (the card's tie changes as it does today). A
    part of another subproject is noted as the card's source and the card's
    tie is left alone. True when the part is another subproject's."""
    scope, ch = _find(project, chapter_id)
    if ch is None:
        return False
    if own_scope is None:                    # the open subproject's Studio
        own_scope = getattr(project, "active_subproject_id", None)
    if scope == _key(own_scope):
        forget(project, _id_of(card))
        return False
    note(project, _id_of(card), scope, chapter_id)
    return True


# ── The card's text ────────────────────────────────────────────────────

def part_for(project: Any, card: Any) -> Tuple[Optional[str], Any]:
    """``(scope, part)`` a card reads: its own part when that has any text;
    else its noted source; else the first of its part's Adapted from
    sources; else its own part (empty); else ``(None, None)``."""
    if project is None or card is None:
        return None, None
    own_scope, own = _find(project, getattr(card, "chapter_id", None))
    if own is not None and _text(own).strip():
        return own_scope, own
    noted = source_of(project, card)
    if noted is not None:
        scope, ch = _find(project, noted[1])
        if ch is not None:
            return scope, ch
    if own is not None:
        try:
            from src.data import adapted_from
            for link in adapted_from.sources(project, own.id):
                scope, ch = _find(project, link.source)
                if ch is not None:
                    return scope, ch
        except Exception as e:               # noqa: BLE001 — the card's own part, then
            print(f"[studio sources] Adapted from not read: {e}")
        return own_scope, own
    return None, None


def text_for(project: Any, card: Any) -> str:
    """The text of the part a card reads (``part_for``), as the Studio reads
    a chapter's text today; "" when none."""
    return _text(part_for(project, card)[1])


def elsewhere(project: Any, card: Any, scope: Any) -> Tuple[Optional[str], Any]:
    """``(scope, part)`` when the part a card reads is in a subproject other
    than ``scope``; ``(None, None)`` otherwise."""
    found_scope, ch = part_for(project, card)
    if ch is None or found_scope == _key(scope):
        return None, None
    return found_scope, ch


# ── A part given a new id ──────────────────────────────────────────────

def follow_chapters(project: Any, renamed: Sequence[Tuple[str, str]]) -> Optional[bool]:
    """After a chapter move gave a part a new id: the notes naming it name
    the new id, with the subproject it is in now. None when nothing needed
    changing; else whether the file was saved."""
    ids = {old: new for old, new in (renamed or []) if old != new}
    part = stored(project)
    if not ids or not any(isinstance(e, dict) and e.get("chapter") in ids for e in part.values()):
        return None
    from src.data import studio_store

    def fn(data: Dict[str, Any]) -> Any:
        p = data.get(KEY)
        if not isinstance(p, dict):
            return False
        for cid, e in list(p.items()):
            if isinstance(e, dict) and e.get("chapter") in ids:
                new = ids[e["chapter"]]
                e = dict(e)
                e["chapter"] = new
                scope, ch = _find(project, new)
                if ch is not None:
                    e["scope"] = scope
                p[cid] = e
    return studio_store.change(project, fn)
