"""Add from a source ▸ on an outline card (piece Z.4; articles_and_papers.md,
*Private stays private*).

The part's outline cards are the reporting: what a draft may draw its facts
from (``not_in_reporting.reporting``). To give a card a quotation, the
writer right-clicks the card's text: its menu (the text box's own Cut, Copy,
Paste…) gains **Add from a source ▸**, for a true story's part only. It
lists each source that is **on the record**, by its outside name. Choosing
one puts a line at the cursor in the card: the name, what the source is
(``about``), a colon and an empty pair of quote marks for the writer to
fill: ``Ana Shaw, council member: “”``. Nothing else of the source is
copied: never how to reach it or its notes. A source off the record is not
listed. With no source on the record the entry opens the Sources list.

**Nothing is sent by this piece.** A card's text reaches a draft as it did;
the sources file is never read into a prompt: only what the writer can see
in the card goes anywhere.

The card has no menu of its own (``_BeatCard``), so the entry is in its
text's right-click menu. No model. Nothing stored but the card's own text,
as the Planner stores it.

Z.9: an on-the-record source with quotes picked from its interview is a
submenu: its plain line first, then each picked quote, which goes into the
card in full between the quote marks. An off-the-record source's quotes are
never offered.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import QMenu

ENTRY = "Add from a source"
ENTRY_TIP = ("Puts a source's name and who they are into this card, with quote marks for "
             "their words. Only sources on the record are listed; nothing else of a source "
             "is copied.")
NONE_TIP = "No source on the record yet: opens the Sources list (Revise ▸ Attributions)."


def applies(project: Any) -> bool:
    """A true story's part (sources are shown)."""
    try:
        from src.data import source_links
        return source_links.applies(project)
    except Exception:
        return False


def on_record(project: Any) -> List[Dict[str, Any]]:
    """The sources that may be named: on the record, in the list's order."""
    try:
        from src.data import sources_store as store
        return [s for s in store.sources(project) if s.get("on_record") is not False]
    except Exception:
        return []


def line_for(source: Dict[str, Any]) -> str:
    """``Ana Shaw, council member: “”``: the outside name and ``about``, and
    nothing else of the source."""
    from src.data import sources_store as store
    name = store.outside_name(source)
    about = " ".join(str(source.get("about") or "").split())
    return f"{name}, {about}: “”" if about else f"{name}: “”"


def attach(project: Any, card: Any) -> bool:
    """The call in ``planner_outline._card_extras``: the card's text gets
    the entry in its right-click menu, for a true story only. True when it
    was added."""
    body = getattr(card, "body", None)
    if body is None or not applies(project):
        return False
    body.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    body.customContextMenuRequested.connect(lambda pos, b=body: show_menu(project, b, pos))
    return True


def show_menu(project: Any, body: Any, pos: QPoint) -> None:
    try:
        menu = build_menu(project, body)
        menu.exec(body.mapToGlobal(pos))
    except Exception as e:                        # never escape a slot
        print(f"[card sources] menu: {e}")


def build_menu(project: Any, body: Any) -> QMenu:
    """The text box's own menu, then Add from a source ▸."""
    menu = body.createStandardContextMenu()
    menu.addSeparator()
    add_entry(menu, project, body)
    return menu


def add_entry(menu: QMenu, project: Any, body: Any) -> Any:
    """Add from a source ▸ (a submenu), or Add from a source… opening the
    Sources list when no source is on the record. Z.15: in a paper, Add a
    reference ▸ first, and Add from a source ▸ only for what is not a
    reference."""
    sources = on_record(project)
    from src.ui import card_references
    if card_references.offered(project):
        made = card_references.add_entry(menu, project, body)
        from src.data import references as refs
        sources = [s for s in sources if not refs.is_reference(s)]
        if not sources:
            return made
    if not sources:
        act = menu.addAction(ENTRY + "…")
        act.setData("own words")
        act.setToolTip(NONE_TIP)
        act.triggered.connect(lambda _c=False: open_list(body))
        return act
    sub = menu.addMenu(ENTRY)
    sub.menuAction().setData("own words")
    sub.menuAction().setToolTip(ENTRY_TIP)
    sub.setToolTipsVisible(True)
    from src.data import sources_store as store
    for s in sources:
        about = " ".join(str(s.get("about") or "").split())
        picked = picked_quotes(project, s)
        if picked:                               # Z.9: the quotes picked from its interview
            each = sub.addMenu(store.outside_name(s))
            each.menuAction().setData("own words")
            each.setToolTipsVisible(True)
            act = each.addAction(PLAIN_LINE)
            act.setData("own words")
            act.triggered.connect(lambda _c=False, src=s: insert(body, src))
            each.addSeparator()
            for q in picked:
                words = " ".join(str(q.get("text") or "").split())
                qa = each.addAction(f"“{words[:57] + '…' if len(words) > 58 else words}”")
                qa.setData("own words")
                qa.setToolTip(PICKED_TIP)
                qa.triggered.connect(lambda _c=False, src=s, w=words: insert(body, src, w))
            continue
        act = sub.addAction(store.outside_name(s))
        act.setData("own words")
        if about:
            act.setToolTip(about)
        act.triggered.connect(lambda _c=False, src=s: insert(body, src))
    return sub


#: Z.9: a source with quotes picked from its interview is a submenu.
PLAIN_LINE = "Name and who they are, with empty quote marks"
PICKED_TIP = "A quote you picked from this source's interview: put into the card in full."


def picked_quotes(project: Any, source: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Z.9: the quotes picked from an on-the-record source's interview ([]
    for one off the record, or with none)."""
    if source.get("on_record") is False:
        return []
    try:
        from src.data import interviews
        return interviews.picks(interviews.get(project, source.get("id") or ""))
    except Exception:
        return []


def insert(body: Any, source: Dict[str, Any], words: str = "") -> str:
    """Put the source's line at the cursor, the cursor between the quote
    marks, the card's text open for typing (Z.9: ``words``, a picked quote,
    put between them, the cursor after). Returns the line."""
    text = line_for(source)
    if words:
        text = text[:-1] + words + text[-1]
    cursor = body.textCursor()
    before = body.toPlainText()[:cursor.position()]
    lead = "" if not before or before.endswith(("\n", " ")) else " "
    cursor.insertText(lead + text)
    if not words:
        cursor.movePosition(QTextCursor.MoveOperation.Left)
    body.setTextCursor(cursor)
    try:
        body.setReadOnly(False)
        body.setFocus(Qt.FocusReason.OtherFocusReason)
    except Exception:
        pass
    return text


def open_list(widget: Any) -> bool:
    """The Sources list (Revise ▸ Attributions, its Sources view)."""
    try:
        w = widget.window() if hasattr(widget, "window") else None
        tab = getattr(w, "attributions_tab", None)
        if tab is None:
            return False
        from src.ui import screen_groups
        screen_groups.show(w, tab)
        tab.show_source("")
        return True
    except Exception as e:
        print(f"[card sources] the list: {e}")
        return False
