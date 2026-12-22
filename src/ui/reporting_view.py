"""**Not in your reporting**, drawn (piece Z.5).

One small box for a drafted beat's window: the heading, a row for each
figure, date, name or quotation the draft holds that is not in the part's
cards (a changed quotation with the card's words under it), and the line
that the app does not say whether any of it is true. It is drawn only when
it has a row, so a Novel's window, a part with no form, and a draft with
nothing missing look as they did. The rows come from
``reporting_check.found``; no model, no setting.
"""

from __future__ import annotations

import html
from typing import Any, Optional, Sequence

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

MOST = 12


def rows_html(rows: Sequence[Any], muted: str = "") -> str:
    """The box's words as rich text ("" when there are no rows)."""
    from src.ai import reporting_check as rc
    if not rows:
        return ""
    blocks = []
    for heading, group, under in rc.groups(rows):       # Z.15: a paper's two sections
        out = [f"<b>{html.escape(heading)}</b>"]
        for m in list(group)[:MOST]:
            words, what, theirs = rc.row(m)
            line = f"“{html.escape(words)}” <i>({html.escape(what)})</i>"
            if theirs:
                line += f"<br>&nbsp;&nbsp;&nbsp;Your cards: “{html.escape(theirs)}”"
            out.append(line)
        if len(group) > MOST:
            out.append(f"and {len(group) - MOST} more")
        style = f" style='color:{muted}'" if muted else ""
        out.append(f"<span{style}>{html.escape(under)}</span>")
        blocks.append("<br>".join(out))
    return "<br><br>".join(blocks)


class ReportingBox(QWidget):
    """Hidden until :meth:`show_rows` is given at least one row."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("notInReporting")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel("")
        self.label.setObjectName("notInReportingRows")
        self.label.setWordWrap(True)
        self.label.setTextFormat(Qt.TextFormat.RichText)
        self.label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lay.addWidget(self.label)
        self.count = 0
        self.hide()

    def show_rows(self, rows: Sequence[Any]) -> None:
        rows = list(rows or [])
        self.count = len(rows)
        if not rows:
            self.label.setText("")
            self.hide()
            return
        try:
            from src.ui import theme
            muted = theme.color("text_muted")
        except Exception:                                   # noqa: BLE001
            muted = ""
        self.label.setText(rows_html(rows, muted))
        self.show()
