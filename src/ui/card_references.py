"""Add a reference ▸ on an outline card (piece Z.15): a paper's section is
drafted from its cards, and cites only what they hold.

In a paper (Academic writing), the card's text menu gains **Add a
reference ▸** (Z.4's Add from a source, in this kind's word). It lists the
references by their short form and title; choosing one puts into the card
the mark, a colon and the title, ``(Shaw, 2025): Reservoir levels after the
2024 drought``, for the writer to say beside it what the reference is to
support. Nothing else of a reference is copied: never its notes, its file
places or anything off the record. A source that is not a reference (a
person, a document) is still offered under Add from a source ▸, as before.

Nothing is sent and nothing is stored here but the card's own text, as the
Planner stores it. No model.
"""

from __future__ import annotations

from typing import Any, Dict, List

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor

ENTRY = "Add a reference"
TIP = ("Puts a reference's mark and title into this card. A draft of this section cites only "
       "the references its cards hold.")
NONE_TIP = "No reference yet: opens the References list (Revise ▸ Attributions)."
MOST_TITLE = 60


def offered(project: Any) -> bool:
    """A paper (the open manuscript's kind is Academic writing)."""
    try:
        from src.models import project_kind as pk
        return project is not None and pk.kind_of(project) == "academic"
    except Exception:                                       # noqa: BLE001
        return False


def references(project: Any) -> List[Dict[str, Any]]:
    """The references, as an export may see them (id, kind, outside name,
    public details)."""
    try:
        from src.data import citations
        return citations.references(project)
    except Exception:                                       # noqa: BLE001
        return []


def line_for(ref: Dict[str, Any], refs: List[Dict[str, Any]]) -> str:
    """``(Shaw, 2025): Reservoir levels after the 2024 drought``."""
    from src.data import citations
    mark = citations.mark_for(ref, refs)
    title = " ".join(str(ref.get("title") or ref.get("name") or "").split())
    return f"{mark}: {title}" if title else mark


def label_for(ref: Dict[str, Any], refs: List[Dict[str, Any]]) -> str:
    from src.data import citations
    mark = citations.mark_for(ref, refs)[1:-1]
    title = " ".join(str(ref.get("title") or "").split())
    if len(title) > MOST_TITLE:
        title = title[:MOST_TITLE - 1] + "…"
    return f"{mark} — {title}" if title else mark


def add_entry(menu: Any, project: Any, body: Any) -> Any:
    """Add a reference ▸ (a submenu), or Add a reference… opening the list
    when there is none."""
    refs = references(project)
    if not refs:
        act = menu.addAction(ENTRY + "…")
        act.setData("own words")
        act.setToolTip(NONE_TIP)
        from src.ui import card_sources
        act.triggered.connect(lambda _c=False: card_sources.open_list(body))
        return act
    sub = menu.addMenu(ENTRY)
    sub.menuAction().setData("own words")
    sub.menuAction().setToolTip(TIP)
    sub.setToolTipsVisible(True)
    for r in refs:
        act = sub.addAction(label_for(r, refs))
        act.setData("own words")
        title = " ".join(str(r.get("title") or "").split())
        if title:
            act.setToolTip(title)
        act.triggered.connect(lambda _c=False, ref=r: insert(body, ref, references(project)))
    return sub


def insert(body: Any, ref: Dict[str, Any], refs: List[Dict[str, Any]]) -> str:
    """Put the reference's line at the cursor, the cursor after it, the
    card open for typing. Returns the line."""
    text = line_for(ref, refs)
    cursor = body.textCursor()
    before = body.toPlainText()[:cursor.position()]
    lead = "" if not before or before.endswith(("\n", " ")) else " "
    cursor.insertText(lead + text)
    cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
    body.setTextCursor(cursor)
    try:
        body.setReadOnly(False)
        body.setFocus(Qt.FocusReason.OtherFocusReason)
    except Exception:                                       # noqa: BLE001
        pass
    return text
