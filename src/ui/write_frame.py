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
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget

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


class GoalFoot(QFrame):
    """The daily target's card at the foot of the chapters list, as the
    mocks: "DAILY TARGET" and the share done, the bar, "1,420 / 2,000 words".
    With no target set it says where to set one; a click opens the goals."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("goalFoot")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            f"QFrame#goalFoot {{ background: {T['card']}; border: 1px solid {T['border']};"
            f" border-radius: {T['radius-lg']}px; }}")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(4)
        from src.ui.ui_kit import ElidedLabel
        top = QHBoxLayout()
        top.setSpacing(6)
        self.what = ElidedLabel()
        fonts.give(self.what, "eyebrow", f"color: {T['text-soft']}; background: transparent;")
        top.addWidget(self.what, 1)
        self.share = QLabel("")
        fonts.give(self.share, "metric", f"color: {T['success-text']}; background: transparent;")
        top.addWidget(self.share)
        lay.addLayout(top)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.setStyleSheet(
            f"QProgressBar {{ background: {T['border']}; border: none; border-radius: 3px; }}"
            f" QProgressBar::chunk {{ background: {T['success']}; border-radius: 3px; }}")
        lay.addWidget(self.bar)
        self.figure = QLabel("")
        self.figure.setWordWrap(True)
        fonts.give(self.figure, "metric", f"color: {T['text-soft']}; background: transparent;")
        lay.addWidget(self.figure)
        self.refresh()

    def refresh(self) -> None:
        figures = goal_figures()
        if figures is None:                      # where to set one
            self.what.setText("Daily target")
            self.share.setText("")
            self.bar.setVisible(False)
            self.figure.setText("Set one in Settings ▸ Writing Tools, or click here.")
            self.setToolTip("Daily target: the new words you aim for each day, in every "
                            "project. Click to set it.")
            return
        done, of, what = figures
        self.what.setText("Daily target" if what == "Today" else "Weekly target")
        share = int(round(100 * done / of)) if of else 0
        self.share.setText(f"{share}%")
        self.bar.setVisible(True)
        self.bar.setRange(0, max(of, 1))
        self.bar.setValue(max(0, min(done, max(of, 1))))
        self.figure.setText(f"{done:,} / {of:,} words")
        self.setToolTip(f"{what}: {done:,} of {of:,} new words. Click to change the target "
                        "(also in Settings ▸ Writing Tools).")

    def mousePressEvent(self, event):            # noqa: N802 (Qt)
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_target()
        super().mousePressEvent(event)

    def enterEvent(self, event):                 # noqa: N802 (Qt): today's words since
        self.refresh()
        super().enterEvent(event)

    def set_target(self) -> bool:
        try:
            from PyQt6.QtWidgets import QDialog
            from src.ui.habit_view import GoalDialog
            if GoalDialog(self).exec() == QDialog.DialogCode.Accepted:
                self.refresh()
                return True
        except Exception as e:
            print(f"[write frame] daily target: {e}")
        return False


def add_goal_foot(manuscript_editor: Any) -> Optional[GoalFoot]:
    """The daily target's card at the list's foot, in either theme."""
    me = manuscript_editor
    try:
        lay = me.left_panel.layout()
        foot = GoalFoot()
        lay.addWidget(foot)
        me.goal_foot = foot
        return foot
    except Exception as e:                       # never break the Write tab
        print(f"[write frame] daily target: {e}")
        return None


def dress_chapters(manuscript_editor: Any) -> None:
    """The editor's call line, once its chapters list is built."""
    if not theme.is_nocturne():
        _project_title(manuscript_editor)         # J.1: the project as the title, in both
        add_goal_foot(manuscript_editor)          # the daily target, asked for in both (2 Dec)
        _follow_saves(manuscript_editor)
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
        _project_title(me)                        # J.1: the project as the title (was ChaptersHead)
        total = getattr(me, "total_word_count_label", None)     # "Total: …", a figure
        if total is not None:
            fonts.give(total, "metric", f"color: {COLORS['ink_faint']};")
        add_goal_foot(me)
        _follow_saves(me)
        tree = getattr(me, "manuscript_tree", None)
        if tree is not None:
            _figures_in(tree)
            _follow_tree(tree, me)
        changed = getattr(me, "chapter_switched", None)
        if changed is not None:
            changed.connect(lambda *_: refresh(me))
    except Exception as e:                       # never break the Write tab
        print(f"[write frame] chapters: {e}")


def _project_title(me: Any) -> None:
    """J.1: the card at the top of the chapters list is the project's title
    (``project_title``), in place of the first label ("Chapters", kept)."""
    try:
        lay = me.left_panel.layout()
        first = lay.itemAt(0).widget() if lay.count() else None
        from src.ui import project_title
        project_title.install(me, first if isinstance(first, QLabel) else None)
    except Exception as e:                       # never break the Write tab
        print(f"[write frame] project title: {e}")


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


def _follow_saves(me: Any) -> None:
    """The daily target follows the day's saves: a look once a minute while
    it shows, and on each chapter switch."""
    foot = getattr(me, "goal_foot", None)
    if foot is None or _deleted(foot):
        return
    timer = QTimer(foot)
    timer.setInterval(60_000)
    timer.timeout.connect(lambda: (not _deleted(foot) and foot.isVisible()
                                   and foot.refresh()))
    timer.start()
    foot.follow_timer = timer
    if not theme.is_nocturne():                  # Nocturne's refresh(me) already does
        changed = getattr(me, "chapter_switched", None)
        if changed is not None:
            try:
                changed.connect(lambda *_: not _deleted(foot) and foot.refresh())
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
