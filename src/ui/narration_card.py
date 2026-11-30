"""Whose narration?'s card in Details (piece C.12), drawn inside C.1's card
(``tests_cards.card_html``) with C.4's body (``who_card.lines``: the figure
beside chance, who was taken for whom, the "read alike" note with Right ·
Not right, each passage with Go to, Try it yourself and Keep the score).

Above it, *This passage*: whose telling the highlight (or the scene at the
cursor) is nearest, beside its chapter's planned narrator. The passages come
from several chapters, so **Go to** (``ngo``) opens the passage's own
chapter when it is not the open one (C.14's ``facts_card._open_chapter``)
and selects its first paragraph. Nothing in the text changes.
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.ai import character_prompts as cp
from src.ai import character_tests as ct

LINKS = frozenset({"ngo"})


def _tc():
    from src.ui import tests_cards
    return tests_cards


def here_line(res: Dict[str, Any]) -> str:
    """"This passage (the scene at the cursor): reads most like Jonah's
    chapters; this is Mara's chapter ✗"."""
    tc = _tc()
    e = tc._e
    h = res.get("here") or {}
    if not h:
        return ""
    ch = res.get("chapter_word") or "chapter"
    chs = res.get("chapters_word") or ch + "s"
    head = f"<b>This passage</b> ({e(h.get('what') or 'the highlight')}): "
    planned = h.get("planned") or ""
    key = (f"this is {planned}'s {ch}" if planned else
           f"this {ch}'s plan names no point of view")
    chosen = h.get("chosen") or ""
    by = res.get("by")
    if not chosen:
        if by == ct.SCAN and not h.get("measured"):
            return head + e("too little narration here to measure (60 words in five sentences "
                            f"or more, the dialogue left out); {key}.")
        if by == ct.MODEL:
            return head + e(f"not asked; {key}.")
        return head + e(f"{key}.")
    if chosen == cp.UNSURE:
        said = "can't tell whose telling it is nearest"
        mark = " ✗" if planned else ""
    else:
        said = f"reads most like {chosen}'s {chs}"
        mark = (" ✓" if chosen == planned else " ✗") if planned else ""
    line = head + e(f"{said}; {key}") + mark
    compared = h.get("compared")
    if planned and compared is not None and planned not in compared:
        line += tc._faint(e(f" ({planned} has no other {ch} to compare with)"))
    if h.get("why"):
        line += tc._faint(" · " + e(h["why"]))
    return line


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    from src.ui import who_card
    out: List[str] = []
    first = here_line(res)
    if first and panel._tests_said.get((res["_id"], "try")) is None:
        out.append(first)
        out.append(_tc()._faint(_tc()._e(f"The {res.get('where') or 'manuscript'}:")))
    return out + who_card.lines(panel, res)


def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    """``ngo:<card>:<passage>``: show the passage in its own chapter."""
    if what != "ngo":
        return
    try:
        i = int(parts[2]) if len(parts) > 2 else -1
    except ValueError:
        i = -1
    open_passage(panel, res, i)


def open_passage(panel: Any, res: Dict[str, Any], i: int) -> bool:
    """Select the passage's first paragraph: in the open chapter, or in its
    own chapter, opened in Write. Nothing in the text changes."""
    from src.ui import facts_card
    tc = _tc()
    items = res.get("items") or []
    if not 0 <= i < len(items):
        return False
    r = items[i]
    quote = r.get("quote") or ""
    ce = tc._ce(panel)
    if ce is None or not quote:
        return False
    cid = r.get("chapter_id") or ""
    if cid == getattr(getattr(ce, "chapter", None), "id", None):
        if facts_card._select(ce, quote, r.get("start", -1)):
            return True
        opened = None
    else:
        opened = facts_card._open_chapter(ce, cid)
        if opened is not None and facts_card._select(opened, quote, r.get("start", -1)):
            return True
    ch = res.get("chapter_word") or "chapter"
    if opened is None and cid != getattr(getattr(ce, "chapter", None), "id", None):
        panel._tests_said[(res["_id"], "status")] = (
            f"Open “{r.get('title') or 'that ' + ch}” to see it: “{cp._clip(quote, 60)}”.")
    else:
        panel._tests_said[(res["_id"], "status")] = "Those words are no longer in the text."
    if tc._alive(panel):
        tc.draw(panel)
    return False
