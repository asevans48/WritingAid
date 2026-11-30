"""From the earlier books, in the Companion's Details (piece G.16).

In a chapter of a later book of the series (the books put in reading
order: the tree's Order in the series…), **Where you left off** (the
section Details opens on) ends with one line, **From the earlier books ▸**
("3 people · 2 open threads · 9 facts" once read). Clicking it shows what
the book carries over (``series_carry``, no model): where each person was
left, the open threads and the facts fixed so far, each saying where it
comes from. Clicking again folds it. No new section, button or setting:
the line is a link in the section that is already there, open or folded
while the app runs. Nothing is stored. A chapter with no earlier books (no
order, the first book, a manuscript not in the series) sees nothing.
"""

from __future__ import annotations

import html
from typing import Any, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel

from src.ui.ui_kit import PALETTE, FitLabel, text_style

LINK = "series-carry"
_OPEN = {"open": False}         # folded or open, while the app runs


def _e(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def install(panel: Any, layout: Any) -> Optional[QLabel]:
    """The call line in ``CompanionPanel`` (the Where you left off section)."""
    try:
        # G.19: a long list must not squeeze the section's header (as G.18's
        # Said before): the label reports its height at its width.
        label = FitLabel("")
        label.setObjectName("seriesCarry")
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                      | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        label.setStyleSheet(text_style("ink_soft", 10))
        label.hide()
        label.linkActivated.connect(lambda href, p=panel: _on_link(p, href))
        layout.addWidget(label)
        panel.series_carry_label = label
        panel._series_carry = None
        return label
    except Exception as e:
        print(f"[series] no line in the Companion: {e}")
        return None


def _on_link(panel: Any, href: str) -> None:
    try:
        if href == LINK:
            _OPEN["open"] = not _OPEN["open"]
            draw(panel)
    except Exception as e:                       # never escape a Qt slot
        print(f"[series] {e}")


def show(panel: Any, project: Any, chapter: Any) -> None:
    """The call line in ``CompanionController.refresh_left_off``: the line
    for this chapter's book (hidden when it has no earlier books)."""
    label = getattr(panel, "series_carry_label", None)
    if label is None:
        return
    try:
        from src.ai import series_carry
        scope = series_carry.scope_of(project, chapter) if project is not None and \
            chapter is not None else None
        books = series_carry.earlier(project, scope) if project is not None else []
        panel._series_carry = (project, scope) if books else None
        draw(panel)
    except Exception as e:
        print(f"[series] {e}")
        label.hide()


def draw(panel: Any) -> None:
    label = panel.series_carry_label
    held = getattr(panel, "_series_carry", None)
    if not held:
        label.setText("")
        label.hide()
        return
    project, scope = held
    from src.ai import series_carry
    from src.data import book_order
    books = book_order.word(project, scope, plural=True)
    head = f"From the earlier {books}"
    if not _OPEN["open"]:
        label.setText(f"<a href='{LINK}'>{_e(head)} ▸</a>")
        label.setToolTip(f"What this {book_order.word(project, scope)} carries over from the "
                         f"earlier {books}: where each person was left, open threads and the "
                         "facts fixed so far (no model).")
        label.show()
        return
    carry = series_carry.carried(project, scope)
    label.setText(html_for(project, scope, carry, head))
    label.show()


def _line(text: str, where: str = "", quote: str = "") -> str:
    tail = []
    if where:
        tail.append(_e(where))
    if quote:
        tail.append(f"“{_e(quote[:120])}”")
    rest = f" <span style='color:{PALETTE['ink_faint']}'>· {' · '.join(tail)}</span>" \
        if tail else ""
    return f"<li>{_e(text)}{rest}</li>"


def html_for(project: Any, scope: Optional[str], carry: Any, head: str) -> str:
    from src.ai import series_carry
    from src.data import book_order
    names = ", ".join(book_order.label(project, s) for s in carry.books)
    count = series_carry.summary(carry)
    out = [f"<a href='{LINK}'>{_e(head)} ▾</a>"
           + (f" <span style='color:{PALETTE['ink_faint']}'>— {_e(count)}</span>"
              if count else ""),
           f"<div style='color:{PALETTE['ink_faint']}'>From {_e(names)}, as their style "
           "sheets, the plot and story memory recorded it (no model).</div>"]
    if carry.empty:
        out.append(f"<div style='color:{PALETTE['ink_faint']}'>Nothing recorded yet: the "
                   "style sheet fills in as the Critique reads each chapter with a model, "
                   "and story memory as you settle things.</div>")
        return "".join(out)
    if carry.people:
        out.append("<div style='margin-top:4px'><b>Where each person was left</b></div>")
        for name, lines in carry.people:
            out.append(f"<div>{_e(name)}</div><ul style='margin-left:-20px; margin-top:0'>"
                       + "".join(_line(l.text, "" if l.text.startswith("Last seen")
                                       else l.where, l.quote) for l in lines) + "</ul>")
    if carry.threads:
        out.append("<div style='margin-top:4px'><b>Open threads</b></div>"
                   "<ul style='margin-left:-20px; margin-top:0'>"
                   + "".join(_line(l.text, l.where) for l in carry.threads) + "</ul>")
    if carry.fixed:
        out.append("<div style='margin-top:4px'><b>Fixed so far</b></div>"
                   "<ul style='margin-left:-20px; margin-top:0'>"
                   + "".join(_line(l.text, l.where, l.quote) for l in carry.fixed) + "</ul>")
    return "".join(out)
