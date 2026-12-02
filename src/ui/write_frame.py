"""Write's frame in Nocturne (piece N.5): the chapters list and the status line.

DESIGN.md, *Layout* and *Screen layouts* (Write); the mock
``write_unified_manuscript_chapter_navigator``. Everything here dresses
widgets the editor already built, in Nocturne only; in Light every
function returns at once, so Light is today's app.

* ``dress_chapters(manuscript_editor)``: the chapters list is a ``panel``
  with a thin edge on its inner side. Its head is a card: "CHAPTERS" in
  small capitals over the project's name and, in figures, its size. The
  tree's counts are set in figures. When a daily or weekly goal is set,
  its bar sits at the list's foot (``ui_parts.progress_line``), under the
  add and move buttons. Nothing is moved off the list, nothing renamed.
* ``dress_status(chapter_editor)``: the line under the page (words,
  total, reading grade, grammar) in the figures face.

No word on screen changes; the card adds the project's name and size,
which the app already holds.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Optional, Tuple

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from src.ui import fonts, theme
from src.ui.styles import COLORS, T


def _deleted(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is None or sip.isdeleted(obj)
    except Exception:
        return obj is None


# ── The project's size ───────────────────────────────────────────────────

def project_size(project: Any) -> Tuple[int, int]:
    """(chapters, words) in the open manuscript, from what the project
    holds. (0, 0) when it cannot be read."""
    try:
        chapters = list(project.manuscript.chapters)
        words = 0
        for ch in chapters:
            n = getattr(ch, "word_count", None)
            if not isinstance(n, int) or n <= 0:     # not counted yet: count the text
                content = getattr(ch, "content", "") or ""
                n = len(content.split())
            words += n
        return len(chapters), words
    except Exception:
        return 0, 0


def size_line(project: Any) -> str:
    chapters, words = project_size(project)
    unit = "chapter" if chapters == 1 else "chapters"
    try:
        from src.models import project_kind
        unit = project_kind.word(project, "chapter", plural=chapters != 1) or unit
    except Exception:
        pass
    return f"{chapters} {unit} · {words:,} words"


def goal_figures(today: Optional[date] = None) -> Optional[Tuple[int, int, str]]:
    """(done, of, what) for the daily goal, else the weekly one; None when
    no goal is set."""
    try:
        from src.data import writing_habit as wh
        daily, weekly = wh.goals()
        if not (daily or weekly):
            return None
        days = wh.load()["days"]
        today = today or date.today()
        if daily:
            return wh.words_on(days, today), int(daily), "Today"
        return wh.week_words(days, today), int(weekly), "This week"
    except Exception:
        return None


# ── The chapters list ────────────────────────────────────────────────────

class ChaptersHead(QWidget):
    """The card at the top of the chapters list."""

    def __init__(self, label: QLabel, manuscript_editor: Any, parent=None):
        super().__init__(parent)
        self.me = manuscript_editor
        self.setObjectName("chaptersHead")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            f"QWidget#chaptersHead {{ background: {T['card']}; border: 1px solid {T['border']};"
            f" border-radius: {T['radius-lg']}px; }}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(2)
        self.label = label                       # "Chapters", the words it always had
        fonts.give(label, "eyebrow", f"color: {T['text-soft']}; background: transparent;"
                                     " padding: 0;")
        lay.addWidget(label)
        from src.ui.ui_kit import ElidedLabel          # titles shorten with "…", never widen
        self.name = ElidedLabel()
        fonts.give(self.name, "group-title", f"color: {T['text']}; background: transparent;")
        lay.addWidget(self.name)
        self.size = ElidedLabel()
        fonts.give(self.size, "metric", f"color: {T['text-soft']}; background: transparent;")
        lay.addWidget(self.size)
        self.refresh()

    def refresh(self) -> None:
        project = getattr(self.me, "project", None)
        name = getattr(project, "name", "") or ""
        self.name.setText(name)
        self.name.setToolTip(name)
        self.name.setVisible(bool(name))
        self.size.setText(size_line(project) if project is not None else "")
        self.size.setVisible(project is not None)


class GoalFoot(QWidget):
    """The daily goal's bar at the foot of the chapters list."""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(2, 4, 2, 0)
        lay.setSpacing(2)
        from src.ui.ui_kit import ElidedLabel
        self.what = ElidedLabel()
        fonts.give(self.what, "eyebrow", f"color: {T['text-soft']};")
        lay.addWidget(self.what)
        self.line: Optional[QWidget] = None
        self.lay = lay
        self.refresh()

    def refresh(self) -> None:
        figures = goal_figures()
        self.setVisible(figures is not None)
        if figures is None:
            return
        done, of, what = figures
        self.what.setText(f"{what}'s goal")
        from src.ui.ui_parts import progress_line
        if self.line is not None and not _deleted(self.line):
            self.line.setParent(None)
            self.line.deleteLater()
        self.line = progress_line(done, of)
        self.line.setToolTip(f"{what}: {done:,} of {of:,} words. Set the goal from the "
                             "Companion's writing record.")
        self.lay.addWidget(self.line)


def dress_chapters(manuscript_editor: Any) -> None:
    """The editor's call line, once its chapters list is built."""
    if not theme.is_nocturne():
        return
    me = manuscript_editor
    try:
        panel = me.left_panel
        lay = panel.layout()
        panel.setObjectName("chaptersPanel")
        panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        panel.setStyleSheet(
            f"QWidget#chaptersPanel {{ background: {T['panel']};"
            f" border-right: 1px solid {T['border-subtle']}; }}")
        first = lay.itemAt(0).widget() if lay.count() else None   # "Chapters", in its kind's word
        label = first if isinstance(first, QLabel) else None
        if label is not None:
            at = lay.indexOf(label)
            lay.removeWidget(label)
            head = ChaptersHead(label, me)
            lay.insertWidget(max(at, 0), head)
            me.chapters_head = head
        total = getattr(me, "total_word_count_label", None)     # "Total: …", a figure
        if total is not None:
            fonts.give(total, "metric", f"color: {COLORS['ink_faint']};")
        foot = GoalFoot()
        lay.addWidget(foot)
        me.goal_foot = foot
        tree = getattr(me, "manuscript_tree", None)
        if tree is not None:
            _figures_in(tree)
            _follow_tree(tree, me)
        changed = getattr(me, "chapter_switched", None)
        if changed is not None:
            changed.connect(lambda *_: refresh(me))
    except Exception as e:                       # never break the Write tab
        print(f"[write frame] chapters: {e}")


def refresh(manuscript_editor: Any) -> None:
    me = manuscript_editor
    for name in ("chapters_head", "goal_foot"):
        part = getattr(me, name, None)
        if part is not None and not _deleted(part):
            try:
                part.refresh()
            except Exception:
                pass


def _figures_in(tree: Any) -> None:
    """The tree's count column in the figures face, right-aligned."""
    try:
        from PyQt6.QtWidgets import QTreeWidgetItemIterator
        figure = fonts.font("metric")
        it = QTreeWidgetItemIterator(tree)
        while it.value():
            item = it.value()
            if item.text(1):
                item.setFont(1, figure)
                item.setTextAlignment(1, int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter))
            it += 1
    except Exception:
        pass


def _follow_tree(tree: Any, me: Any) -> None:
    """Keep the figures and the head current as the tree is rebuilt."""
    timer = QTimer(tree)
    timer.setSingleShot(True)
    timer.setInterval(0)

    def again():
        if not _deleted(tree):
            _figures_in(tree)
            refresh(me)
    timer.timeout.connect(again)
    model = tree.model()
    for sig in (model.rowsInserted, model.modelReset, model.dataChanged):
        sig.connect(lambda *_: timer.start())


# ── The status line ──────────────────────────────────────────────────────

def dress_status(chapter_editor: Any) -> None:
    """The chapter editor's call line, once its bottom line is built."""
    if not theme.is_nocturne():
        return
    ce = chapter_editor
    try:
        for name, colour in (("word_count_label", T["text"]),
                             ("readability_label", COLORS["ink_soft"]),
                             ("grammar_status_label", COLORS["ink_faint"])):
            label = getattr(ce, name, None)
            if label is not None:
                padding = " padding-left: 8px;" if name != "word_count_label" else ""
                fonts.give(label, "metric", f"color: {colour};{padding}")
    except Exception as e:
        print(f"[write frame] status: {e}")
