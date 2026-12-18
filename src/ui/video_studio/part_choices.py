"""The parts the Studio lets the writer choose from (piece B.4;
subproject_studios.md, *Bring in ▸ A part's text*).

**Pull from chapter** (the scene editor's picker) and **AI fill from
chapter** list, in groups:

1. this Studio's own parts, as today;
2. **Adapted from**: the sources of the card's part, when it has any;
3. each other subproject, under its name, with its parts.

Headings cannot be chosen. A project with one subproject sees today's
list exactly (no heading, today's labels). Each part of another
subproject is named in its own subproject's words ("Episode 2: Low
Water"). A part the spoiler guard holds back from models is listed: it is
the writer's to read.

Also here, for the slim chapter editor of the slide and video editors:
the rows of text that a card of the Studio reads from another subproject
(``editor_rows``), shown read-only with **Open in The Storm**; and that
link's switch (``open_owner``).

No control is added. Nothing here writes a chapter.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional, Sequence, Tuple

from src.data import studio_sources
from src.ui import studio_words as words

MAIN = "main"
MW_ATTR = "_b4_main_window"


def _key(scope: Any) -> str:
    return scope or MAIN


def _scope(key: Optional[str]) -> Optional[str]:
    return None if key in (None, "", MAIN) else key


def open_key(project: Any) -> str:
    return _key(getattr(project, "active_subproject_id", None))


@dataclass
class Choice:
    label: str
    scope: Optional[str] = None             # "main" or a subproject's id; None for a heading
    chapter: Any = None
    heading: bool = False
    group: str = "own"                      # "own", "adapted" or "other"
    tip: str = ""

    @property
    def chapter_id(self) -> str:
        return getattr(self.chapter, "id", "") or ""


# ── Labels ─────────────────────────────────────────────────────────────

def own_label(ch: Any) -> str:
    """Today's label in the Studio's lists: "Ch. 3: Low Water"."""
    num = getattr(ch, "number", 0)
    title = getattr(ch, "title", "") or "(untitled)"
    return f"Ch. {num}: {title}" if num else title


def part_label(project: Any, key: str, ch: Any) -> str:
    """A part in its own subproject's words: "Episode 2: Low Water"."""
    word = "Chapter"
    try:
        from src.models import project_kind as pk
        with pk.as_manuscript(project, _scope(key)):
            word = pk.word(project, "chapter", capital=True)
    except Exception:                        # noqa: BLE001 — a label never breaks a list
        pass
    n = getattr(ch, "number", "")
    title = (getattr(ch, "title", "") or "").strip()
    return f"{word} {n}: {title}" if title else f"{word} {n}"


def name_of(project: Any, key: str) -> str:
    return words.name_of(project, _scope(key)) or key


# ── The list ───────────────────────────────────────────────────────────

def _manuscripts(project: Any) -> List[Tuple[str, Any]]:
    try:
        return [(_key(s), ms) for s, ms in project.iter_manuscripts()]
    except Exception:
        ms = getattr(project, "manuscript", None)
        return [(MAIN, ms)] if ms is not None else []


def for_card(project: Any, scope: Any = None, card: Any = None) -> List[Choice]:
    """The choices for a card of the Studio of ``scope`` (None: the open
    subproject), in groups. ``card`` may be None (AI fill)."""
    if project is None:
        return []
    own_key = _key(scope) if scope is not None else open_key(project)
    groups = _manuscripts(project)
    own_ms = next((ms for k, ms in groups if k == own_key), None)
    if own_ms is None:
        own_ms = getattr(project, "manuscript", None)
    own = [Choice(own_label(ch), own_key, ch) for ch in (getattr(own_ms, "chapters", None) or [])]

    adapted: List[Choice] = []
    cid = getattr(card, "chapter_id", None) if card is not None else None
    if cid:
        try:
            from src.data import adapted_from
            for link in adapted_from.sources(project, cid):
                try:
                    s, ch = project.find_chapter_with_scope(link.source)
                except Exception:
                    s, ch = None, None
                if ch is None:
                    continue
                k = _key(s)
                label = words.IN_OTHER.format(name=name_of(project, k),
                                              part=part_label(project, k, ch))
                adapted.append(Choice(label, k, ch, group="adapted", tip=label))
        except Exception as e:               # noqa: BLE001
            print(f"[part choices] Adapted from not listed: {e}")

    others: List[Tuple[str, List[Choice]]] = []
    for k, ms in groups:
        if k == own_key:
            continue
        parts = [Choice(part_label(project, k, ch), k, ch, group="other",
                        tip=words.IN_OTHER.format(name=name_of(project, k),
                                                  part=part_label(project, k, ch)))
                 for ch in (getattr(ms, "chapters", None) or [])]
        if parts:
            others.append((k, parts))

    if not adapted and not others:
        return own                           # today's list, item for item
    out: List[Choice] = []
    if own:
        out.append(Choice(name_of(project, own_key), heading=True, group="own"))
        out += own
    if adapted:
        out.append(Choice(words.ADAPTED_FROM, heading=True, group="adapted"))
        out += adapted
    for k, parts in others:
        out.append(Choice(name_of(project, k), heading=True, group="other"))
        out += parts
    return out


def parts_of(choices: Sequence[Choice]) -> List[Any]:
    """The parts a list offers (headings left out)."""
    return [c.chapter for c in choices if not c.heading]


def initial_for(project: Any, card: Any) -> Optional[str]:
    """The part a list starts on for a card: the part it reads
    (``studio_sources.part_for``), else its own."""
    try:
        ch = studio_sources.part_for(project, card)[1]
    except Exception:
        ch = None
    return getattr(ch, "id", None) or getattr(card, "chapter_id", None)


# ── Filling a combo box ────────────────────────────────────────────────

def fill(combo: Any, choices: Sequence[Choice], *, data: str = "id",
         suffix=None) -> List[Any]:
    """Fill ``combo`` with ``choices``: headings shown and not choosable.
    Each part's item data is its id (``data="id"``) or the part itself
    (``"chapter"``); ``suffix(chapter)`` adds to a part's label. Returns
    the part at each row (None for a heading). The first part is chosen."""
    from PyQt6.QtCore import Qt
    rows: List[Any] = []
    for c in choices:
        if c.heading:
            combo.addItem(c.label, None)
            i = combo.count() - 1
            try:
                item = combo.model().item(i)
                item.setFlags(Qt.ItemFlag.NoItemFlags)       # cannot be chosen
                f = item.font()
                f.setBold(True)
                item.setFont(f)
            except Exception:
                pass
            rows.append(None)
            continue
        label = c.label + (suffix(c.chapter) if suffix else "")
        combo.addItem(label, c.chapter_id if data == "id" else c.chapter)
        if c.tip:
            combo.setItemData(combo.count() - 1, c.tip, Qt.ItemDataRole.ToolTipRole)
        rows.append(c.chapter)
    first = next((i for i, r in enumerate(rows) if r is not None), -1)
    if first > 0:
        combo.setCurrentIndex(first)
    return rows


# ── AI fill from chapter ───────────────────────────────────────────────

def ai_fill_list(project: Any) -> Tuple[List[Any], List[Choice]]:
    """(the parts, the choices) AI fill offers: the open subproject's, then
    each other subproject's."""
    choices = for_card(project, None, None)
    return parts_of(choices), choices


def after_fill(project: Any, chapter: Any, scenes: Sequence[Any]) -> int:
    """Cards AI fill made from a part of another subproject stay in the
    open Studio: they are tied to no part here, and each notes the part
    as its source. Returns how many were noted."""
    if project is None or chapter is None or not scenes:
        return 0
    try:
        found, _ch = project.find_chapter_with_scope(getattr(chapter, "id", ""))
    except Exception:
        return 0
    key = _key(found)
    if _ch is None or key == open_key(project):
        return 0
    for sc in scenes:
        sc.chapter_id = None
        try:
            sc.chapter_number = None
        except Exception:
            pass
    studio_sources.note_all(project, [(sc.id, key, chapter.id) for sc in scenes])
    return len(scenes)


# ── The slim chapter editor (slide and video editors) ──────────────────

class PartRow(tuple):
    """``(chapter id, label, text)``, as the slim editor's rows are, with
    ``owner`` (the subproject's name), ``scope`` and ``stands_for`` (the
    own parts whose cards read it). A row with an owner is read-only."""
    owner: str = ""
    scope: str = ""
    stands_for: Tuple[str, ...] = ()
    words: Tuple[str, str, str] = ()        # (the line, the button, its tooltip)


def _plain(text: str) -> str:
    if text and "<" in text and ">" in text:
        try:
            from bs4 import BeautifulSoup
            return BeautifulSoup(text, "html.parser").get_text(separator="\n")
        except Exception:
            pass
    return text


def editor_rows(project: Any, manuscript: Any, studio: Any, rows: Sequence[Any]) -> List[Any]:
    """``rows`` (the editor's own subproject's parts) and, after them, each
    part of another subproject that a card or deck of ``studio`` reads,
    read-only."""
    out = list(rows or [])
    if project is None or studio is None:
        return out
    try:
        own_key = next((_key(s) for s, ms in project.iter_manuscripts() if ms is manuscript),
                       open_key(project))
    except Exception:
        own_key = open_key(project)
    seen = {r[0] for r in out if r}
    extra: dict = {}
    items = (list(getattr(studio, "scenes", None) or [])
             + list(getattr(studio, "chapter_decks", None) or [])
             + list(getattr(studio, "slide_decks", None) or []))
    for item in items:
        try:
            key, ch = studio_sources.elsewhere(project, item, own_key)
        except Exception:
            key, ch = None, None
        if ch is None or ch.id in seen and ch.id not in extra:
            continue
        own_part = getattr(item, "chapter_id", None) or ""
        if ch.id in extra:
            row = extra[ch.id]
            if own_part and own_part not in row.stands_for:
                row.stands_for = row.stands_for + (own_part,)
            continue
        name = name_of(project, key)
        row = PartRow((ch.id, words.IN_OTHER.format(name=name, part=part_label(project, key, ch)),
                       _plain(getattr(ch, "content", "") or "")))
        row.owner, row.scope = name, key
        row.stands_for = (own_part,) if own_part else ()
        row.words = owner_words(project, row)
        extra[ch.id] = row
        seen.add(ch.id)
    return out + list(extra.values())


def owner_words(project: Any, row: Any) -> Tuple[str, str, str]:
    """(the line, the button, its tooltip) for a read-only row."""
    name = getattr(row, "owner", "") or ""
    part = "chapter"
    try:
        from src.models import project_kind as pk
        with pk.as_manuscript(project, _scope(getattr(row, "scope", None))):
            part = pk.word(project, "chapter")
    except Exception:
        pass
    return (words.THEIRS.format(name=name), words.OPEN_IN.format(name=name),
            words.OPEN_IN_TIP.format(name=name, part=part))


# ── Open in The Storm ──────────────────────────────────────────────────

def install(mw: Any) -> None:
    """The Studio's screen knows its main window, so its "Open in writer"
    can switch to the subproject a part is in."""
    sw = getattr(mw, "video_studio_widget", None)
    if sw is not None:
        try:
            setattr(sw, MW_ATTR, mw)
        except Exception:
            pass


def open_owner(sw: Any, chapter_id: str) -> bool:
    """"Open in writer" for a part of another subproject than the open one:
    switch to it with the part open (J.9's way). False for a part of the
    open subproject (the old way does it)."""
    project = getattr(sw, "_project", None)
    mw = getattr(sw, MW_ATTR, None)
    if project is None or mw is None or not chapter_id:
        return False
    try:
        found, ch = project.find_chapter_with_scope(chapter_id)
    except Exception:
        return False
    if ch is None or _key(found) == open_key(project):
        return False
    try:
        from src.ui import beside_window
        done = beside_window._open_part(mw, found, chapter_id)
    except Exception as e:                   # noqa: BLE001
        print(f"[part choices] could not open {chapter_id}: {e}")
        return False
    if done:
        try:
            mw.raise_()
            mw.activateWindow()
        except Exception:
            pass
    return bool(done)
