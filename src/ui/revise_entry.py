"""Revise ▸ Critique's **Revise from this critique…** button (A.35, 4 Dec).

One button in the Critique's export row, beside **Export to File**.
Enabled when the report shown is for one chapter; it opens the side
panel's chat with the revision offered at **Start · Not now** (A.34).
When the Critique is in its own window, the main window comes forward
first. Narrow rows: "Revise from this critique…", then "Revise from
this…", then "Revise…"; the full words head the tooltip.
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtWidgets import QApplication, QPushButton, QSizePolicy

WORDS = ("Revise from this critique…", "Revise from this…", "Revise…")
TIP = ("Revise from this critique: go over its notes in the chat, a few at a time, then a new "
       "draft with every change highlighted. Your main draft is left as it is.")


class ReviseButton(QPushButton):
    """Its words shorten before they would be cut."""

    def __init__(self, parent=None):
        super().__init__(WORDS[0], parent)
        self.setToolTip(TIP)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def _fits(self, words: str, width: int) -> bool:
        return self.fontMetrics().horizontalAdvance(words) + 28 <= width

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit(self.width())

    def fit(self, w: int) -> None:
        for words in WORDS:
            if self._fits(words, w):
                if self.text() != words:
                    self.setText(words)
                return
        if self.text() != WORDS[-1]:
            self.setText(WORDS[-1])

    def minimumSizeHint(self):
        self.ensurePolished()
        hint = super().minimumSizeHint()
        hint.setWidth(self.fontMetrics().horizontalAdvance(WORDS[-1]) + 28)
        return hint


def button(grader: Any, row: Any) -> QPushButton:
    """The call line in ``grader_widget`` after **Export to File** is built."""
    btn = ReviseButton()
    try:
        from src.ui.ui_kit import plain_look
        btn.setStyleSheet(plain_look(size=13, pad="6px 12px"))
    except Exception:                                       # noqa: BLE001
        pass
    btn.setEnabled(False)
    btn.clicked.connect(lambda: open_revision(grader))
    row.addWidget(btn)
    grader.revise_btn = btn
    return btn


def chapter_of(grader: Any) -> Any:
    """The one chapter the report shown is for, or None."""
    report = getattr(grader, "_last_report", None)
    project = getattr(grader, "project", None)
    chapters = getattr(report, "chapters", None) or []
    if report is None or project is None or len(chapters) != 1:
        return None
    from src.ai import revise_notes as rn
    return rn.chapter_for(project, chapters[0].chapter_title, getattr(report, "scope_id", None))


def refresh(grader: Any) -> None:
    """The call line at the end of ``_render_critique_report``."""
    btn = getattr(grader, "revise_btn", None)
    if btn is None:
        return
    ch = chapter_of(grader)
    btn.setEnabled(ch is not None)
    if ch is None:
        btn.setToolTip(TIP + "\n\nFor a report on one chapter only.")
    else:
        btn.setToolTip(TIP)


def main_window_of(grader: Any) -> Any:
    w = grader.window() if hasattr(grader, "window") else None
    if w is not None and hasattr(w, "chat_widget"):
        return w
    app = QApplication.instance()
    for top in (app.topLevelWidgets() if app is not None else []):
        pop = getattr(top, "critique_popout", None)
        if pop is not None and getattr(pop, "grader", None) is grader:
            return top
    return None


def open_revision(grader: Any) -> bool:
    ch = chapter_of(grader)
    mw = main_window_of(grader)
    if ch is None or mw is None:
        return False
    pop = getattr(mw, "critique_popout", None)
    if pop is not None:
        try:
            pop.bring_main_forward()
        except Exception as e:                              # noqa: BLE001
            print(f"[revise entry] {e}")
    try:
        from src.ui import chat_side
        chat_side.show_chat(mw)
    except Exception as e:                                  # noqa: BLE001
        print(f"[revise entry] chat: {e}")
    from src.ui import revise_chat
    host = revise_chat.WindowHost(mw)
    return revise_chat.offer(mw, host, ch)
