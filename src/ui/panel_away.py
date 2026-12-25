"""The whole side panel on every screen (piece D.20).

Since E.7 the panel's tabs are Preview · Planner · Feedback · Chat, and the
Companion named below is inside Feedback.

Asked for by the writer (30 Nov 2026): "we need to make sure we can open
the companion with the chat window from outside the write module", meaning
the whole side panel, **Planner · Feedback · Companion · Chat**, not Chat
alone.

**One panel, moved.** The side panel is the open chapter editor's own
``right_panel`` (its Planner, Feedback, Companion and Chat tabs). Away from
Write it is **moved**, whole, into the box at the main window's right edge
(``Box``), and moved back into the chapter editor when Write shows again,
as D.18 moves the one chat. Nothing is built twice: a Planner edit beside
Characters is made in the chapter's own Planner, saved by its own save;
Feedback's Dismiss and the Companion's Right · Not right and Keep write
the stores they always wrote. The chapter shown away from Write is the
chapter last open in Write (the manuscript editor's own); **Change ▾**
opens another there without going to Write. Nothing is stored.

**With no chapter opened yet**, the box shows its own four tabs
(``chat_side.Holder``): Planner and Feedback say "Open a chapter here, or
in Write"; the Companion is a Companion with no chapter, on **Whole book**
(story memory and your style sheet, read from the project), the only
Companion while no chapter editor exists, dropped when one opens, and built
the first time Feedback shows it (SP.19); Chat is the chat.

**What changes the text happens in Write.** Away from Write, the editor's
two ways in for a panel's actions, selecting words (``setTextCursor``: Go
to, Read it aloud) and the one way to change the text (``_replace_span``:
Accept, Insert, a fix), first show Write on that chapter (``bring``); the
action then does what it always did, where the writer sees it, and Ctrl+Z
takes it back. Any other change to the text while the panel is away (Fix
all from its list) brings Write the same way, just after.

**A screen in its own window:** with Write out, the panel stays with the
main window, and Write's window says where it is (``NOTE``).
"""

from __future__ import annotations

import weakref
from typing import Any, List, Optional

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QMenu, QToolButton, QVBoxLayout,
                             QWidget)

from src.ui import panel_tabs

OPEN_HERE = "Open a chapter here, or in Write"
NONE_OPEN = "No chapter open"
CHANGE = "Change ▾"
from src.ui.layout_words import CHANGE_TIP, PANEL_ELSEWHERE as WINDOW_NOTE  # noqa: E402
NO_CHAPTERS = "No chapters yet"
NOTE = "The side panel is in the main window: ◧ Panel shows and hides it."
HIDE_TIP = "Hide the side panel: show it again with ✨ Chat (Ctrl+Shift+C) or Ctrl+\\"
BOOK_TIP = "This chapter: " + OPEN_HERE
NOTE_W = 180
# The box's least width: the Planner's own least (320 px of content, its
# scroll bar and margins), so it never scrolls sideways beside a screen at
# 1024 × 600; Chat alone needed 300. The screens beside it need 477 there.
LEAST_W = 340


def _deleted(obj: Any) -> bool:
    if obj is None:
        return True
    try:
        from PyQt6 import sip
        return sip.isdeleted(obj)
    except Exception:
        return True


def _say(text: str, project: Any = None) -> str:
    try:
        from src.models.project_kind import say
        return say(project, text)
    except Exception:
        return text


def chapter_name(chapter: Any, project: Any = None) -> str:
    """"Chapter 4 · The Pier", in the kind's words."""
    number = getattr(chapter, "number", "") or ""
    title = getattr(chapter, "title", "") or ""
    head = _say(f"Chapter {number}", project) if number else ""
    return " · ".join(p for p in (head, title) if p) or _say("This chapter", project)


# ── The box at the main window's right edge ─────────────────────────────

class Box(QWidget):
    """The side panel beside every screen but Write: a line naming the
    chapter with Change ▾, then the chapter's own panel (moved here) or,
    with no chapter open, the box's own four tabs (``holder``)."""

    def __init__(self, holder: QWidget, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("sidePanelAway")
        from src.ui import chat_side
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        head = QWidget()
        head.setObjectName("sidePanelAwayHead")
        row = QHBoxLayout(head)
        row.setContentsMargins(8, 3, 4, 1)
        row.setSpacing(4)
        from src.ui.ui_kit import ElidedLabel, text_style
        self.name = ElidedLabel("", least_chars=3, text_in_tip=True)
        self.name.setStyleSheet(text_style("primary_ink", 11, bold=True))
        row.addWidget(self.name, 1)
        self.change = QToolButton()
        self.change.setText(CHANGE)
        self.change.setToolTip(_say(CHANGE_TIP))
        self.change.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        from src.ui.ui_kit import plain_look
        self.change.setStyleSheet(plain_look("QToolButton", 11, "2px 8px"))
        self.change.setMenu(QMenu(self.change))
        row.addWidget(self.change)
        self.head = head
        lay.addWidget(head)
        self.holder = holder
        lay.addWidget(holder, 1)
        self.setMinimumWidth(LEAST_W)
        self.setMaximumWidth(chat_side.MAX_W)

    def put(self, panel: QWidget) -> None:
        """The chapter's own panel in the box (moved, not copied)."""
        self.layout().insertWidget(1, panel, 1)

    def panel(self) -> Optional[QWidget]:
        lay = self.layout()
        for i in range(lay.count()):
            w = lay.itemAt(i).widget()
            if w is not None and w is not self.head and w is not self.holder:
                return w
        return None


class _Follow(QObject):
    """While the chapter's panel is in the box, its own show and hide (◧
    Panel, Hide ✕, every "open in …") show and hide the box."""

    def __init__(self, side: Any):
        super().__init__(side)
        self.side = side

    def eventFilter(self, obj, event):
        try:
            kind = event.type()
            if kind in (QEvent.Type.ShowToParent, QEvent.Type.HideToParent) \
                    and obj is _panel_of(self.side.away_ce) and not _deleted(self.side.box):
                shown = kind == QEvent.Type.ShowToParent
                self.side.want_open = shown
                self.side.box.setVisible(shown)
                if shown:
                    from src.ui import list_room
                    list_room.settle(self.side.mw, list_room.PANEL)   # E.2
        except Exception:
            pass
        return False


def _panel_of(ce: Any) -> Any:
    if ce is None or _deleted(ce):
        return None
    rp = getattr(ce, "right_panel", None)
    return None if _deleted(rp) else rp


def _follow(side: Any) -> _Follow:
    f = getattr(side, "_follow", None)
    if f is None:
        f = side._follow = _Follow(side)
    return f


# ── Moving the panel ────────────────────────────────────────────────────

def take(side: Any, ce: Any) -> None:
    """The chapter editor's panel into the box (Write is not showing)."""
    rp = _panel_of(ce)
    if rp is None:
        return
    if side.away_ce is ce and rp.parentWidget() is side.box:
        side.box.setVisible(not rp.isHidden())
        return
    give_back(side)                              # another chapter's, home first
    role = side.away_role
    if role is None and not side.holder.isHidden():
        role = panel_tabs.current(side.holder)   # the box's own tab, last used
    side.away_role = None
    chat = getattr(side, "chat", None)
    if chat is not None and chat.parentWidget() is ce.chat_page:   # LF.12: it has been in its place on Write
        side.write_open = not rp.isHidden()
    side.write_sizes = list(ce.main_splitter.sizes())
    side.box.put(rp)
    side.holder.setVisible(False)
    if role is not None:
        panel_tabs.show(rp, role)                # by name (E.4)
    side.away_ce = ce
    rp.setVisible(side.want_open)
    rp.installEventFilter(_follow(side))
    side.box.setVisible(side.want_open)
    _note(ce, True)
    btn = getattr(ce, "close_panel_btn", None)
    if not _deleted(btn):
        side.write_tip = btn.toolTip()
        btn.setToolTip(HIDE_TIP)
    guard(ce)
    drop_book(side)


def give_back(side: Any, leaving: bool = False) -> None:
    """The panel back into its chapter editor: Write shows, or the chapter
    editor is about to go (``leaving``: its tab is kept for the next)."""
    ce, side.away_ce = side.away_ce, None
    rp = _panel_of(ce)
    if rp is None:
        return
    rp.removeEventFilter(_follow(side))
    if leaving:
        side.away_role = panel_tabs.current(rp)
    if rp.parentWidget() is side.box:
        side.want_open = not rp.isHidden()
    splitter = ce.main_splitter
    splitter.insertWidget(1, rp)
    rp.setVisible(side.write_open)
    sizes = side.write_sizes or []
    if side.write_open:
        from src.ui import panel_width            # S.27: 20 % of the window, or the width dragged
        splitter.setSizes(sizes if len(sizes) > 1 and sizes[1] > 0 else panel_width.sizes(ce))
    else:
        splitter.setSizes([1000, 0])
    _note(ce, False)
    btn = getattr(ce, "close_panel_btn", None)
    if not _deleted(btn) and getattr(side, "write_tip", ""):
        btn.setToolTip(side.write_tip)
    try:
        ce._sync_panel_state()
    except Exception:
        pass


def _note(ce: Any, on: bool) -> None:
    """Write's own window, while the panel is away: where the panel is."""
    lab = getattr(ce, "_away_note", None)
    if _deleted(lab):
        if not on:
            return
        lab = QLabel(NOTE)
        lab.setObjectName("sidePanelAwayNote")
        lab.setWordWrap(True)
        lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lab.setMaximumWidth(NOTE_W)
        from src.ui.ui_kit import text_style
        lab.setStyleSheet(text_style("ink_soft", 11, extra="padding: 8px;"))
        ce.main_splitter.addWidget(lab)
        ce._away_note = lab
    lab.setVisible(on)


def window_note(window: Any, unit: Any) -> None:
    """Another screen in its own window: one faint line saying where the
    side panel is (Write's own window says it beside the text, ``_note``)."""
    try:
        content = getattr(unit, "content", None)
        mw = window.parentWidget()
        me = getattr(mw, "manuscript_editor", None)
        if content is None or me is None or content is me or content.isAncestorOf(me):
            return
        lab = QLabel(WINDOW_NOTE)
        lab.setObjectName("sidePanelWhere")
        lab.setWordWrap(True)
        from src.ui.ui_kit import text_style
        lab.setStyleSheet(text_style("ink_soft", 11))
        window.layout().addWidget(lab)
    except Exception as e:                       # the window opens as before
        print(f"[panel away] {e}")


# ── No chapter open yet ─────────────────────────────────────────────────

def no_chapter(side: Any) -> None:
    """The box's own four tabs, on the tab last used."""
    side.holder.setVisible(True)
    if side.away_role is not None:
        panel_tabs.show(side.holder, side.away_role)
    side.away_role = None
    book(side)


def placeholder(text: str = OPEN_HERE) -> QWidget:
    page = QWidget()
    lay = QVBoxLayout(page)
    lay.setContentsMargins(12, 16, 12, 12)
    lab = QLabel(_say(text))
    lab.setObjectName("openHere")
    lab.setWordWrap(True)
    lab.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
    from src.ui.ui_kit import text_style
    lab.setStyleSheet(text_style("ink_soft", 12))
    lay.addWidget(lab)
    lay.addStretch(1)
    page.label = lab
    return page


class _BookWhenShown(QObject):
    """SP.19: the Companion with no chapter is built the first time its page
    shows (Feedback, with no chapter open), not as every project opens."""

    def __init__(self, side: Any):
        super().__init__(side)
        self.side = side

    def eventFilter(self, obj, event):
        try:
            if event.type() == QEvent.Type.Show and getattr(self.side, "book_wanted", False):
                book(self.side)
        except Exception as e:                   # never escape a slot
            print(f"[panel away] {e}")
        return False


def _book_when_shown(side: Any, page: QWidget) -> None:
    if getattr(side, "_book_shown", None) is None:
        side._book_shown = _BookWhenShown(side)
        page.installEventFilter(side._book_shown)


def book(side: Any) -> None:
    """The Companion with no chapter: Whole book, from the project. Built the
    first time its page is shown (SP.19): while the page is out of sight it
    is only wanted, and the page's showing builds it, before it is drawn."""
    project = getattr(side.mw, "current_project", None)
    page = side.holder.companion_page
    panel = getattr(side, "book_panel", None)
    if project is None:
        side.book_wanted = False
        drop_book(side)
        page.label.setVisible(True)
        return
    if _deleted(panel) and not page.isVisible():
        side.book_wanted = True
        _book_when_shown(side, page)
        return
    side.book_wanted = False
    if _deleted(panel):
        from src.ui.companion_panel import CompanionPanel
        panel = CompanionPanel()
        panel.setObjectName("bookCompanion")
        page.layout().insertWidget(0, panel, 1)
        panel.memory_changed.connect(side.project_changed)
        panel.style_sheet_changed.connect(side.project_changed)
        side.book_panel = panel
    page.label.setVisible(False)
    if panel.project is not project:
        panel.set_project(project)
    panel.chapter_label.setText(_say(OPEN_HERE, project))
    if page.isVisible() and panel.isHidden():    # built as its page shows: shown with it
        panel.setVisible(True)
    views = getattr(panel, "views", None)
    if views is not None:
        from src.ui import companion_views as cv
        views.show(cv.BOOK, remember=False)
        for view in (cv.CHAPTER, cv.TESTS):
            views.bar.setTabEnabled(view, False)
        views.bar.setTabToolTip(cv.CHAPTER, _say(BOOK_TIP, project))


def drop_book(side: Any) -> None:
    """A chapter editor exists: its Companion is the one."""
    side.book_wanted = False
    panel, side.book_panel = getattr(side, "book_panel", None), None
    if not _deleted(panel):
        panel.setParent(None)
        panel.deleteLater()
    page = getattr(side.holder, "companion_page", None)
    if not _deleted(page):
        page.label.setVisible(True)


# ── The line at the top: the chapter, and Change ▾ ─────────────────────

def sync_head(side: Any) -> None:
    box = side.box
    if _deleted(box):
        return
    ce = side.away_ce or side.current_editor()
    project = getattr(side.mw, "current_project", None)
    if ce is not None:
        box.name.setText(chapter_name(ce.chapter, project))
    else:
        box.name.setText(_say(NONE_OPEN, project))
    box.change.setToolTip(_say(CHANGE_TIP, project))
    box.change.setEnabled(bool(_chapters(side)))
    menu = box.change.menu()
    if not getattr(menu, "_d20", False):
        menu._d20 = True
        menu.aboutToShow.connect(side.fill_change)


def _chapters(side: Any) -> List[Any]:
    me = getattr(side.mw, "manuscript_editor", None)
    manuscript = getattr(me, "manuscript", None) if me is not None else None
    return list(getattr(manuscript, "chapters", None) or [])


def fill_change(side: Any) -> None:
    menu = side.box.change.menu()
    menu.clear()
    chapters = _chapters(side)
    if not chapters:
        menu.addAction(_say(NO_CHAPTERS)).setEnabled(False)
        return
    ce = side.away_ce or side.current_editor()
    now = getattr(getattr(ce, "chapter", None), "id", None)
    project = getattr(side.mw, "current_project", None)
    for ch in chapters:
        act = menu.addAction(chapter_name(ch, project).replace("&", "&&"))
        act.setCheckable(True)
        act.setChecked(ch.id == now)
        act.triggered.connect(lambda _=False, cid=ch.id: side.change_to(cid))


def change_to(side: Any, chapter_id: str) -> bool:
    """Change ▾: that chapter in Write's editor, Write staying out of sight."""
    me = getattr(side.mw, "manuscript_editor", None)
    if me is None or not chapter_id:
        return False
    ok = me.open_chapter(chapter_id)
    side.place()
    return ok


# ── What changes the text happens in Write ──────────────────────────────

def bring(ce: Any) -> None:
    """The chapter's panel is away and Write out of sight: show Write on
    that chapter first (the panel goes home with it, open)."""
    try:
        from PyQt6.QtWidgets import QApplication
        if QApplication.instance() is None or _deleted(ce):
            return
        from src.ui import chat_side
        side = chat_side.side_of(ce)
        if side is None or side.away_ce is not ce or side.write_out():
            return
        side.bring_open = True
        from src.ui import screen_groups as sg
        sg.show(side.mw, side.mw.manuscript_editor)
        if side.away_ce is ce:
            side.place()
    except Exception as e:                       # the action itself still runs
        print(f"[panel away] {e}")


class _Before:
    """``ce.<name>``: Write first, then the editor's own method."""

    def __init__(self, ce: Any, method: Any, on_editor: bool):
        self.ref = weakref.ref(ce)
        self.method = method
        self.on_editor = on_editor

    def __call__(self, *args, **kwargs):
        ce = self.ref()
        if ce is None or _deleted(ce):
            return None
        bring(ce)
        target = ce.editor if self.on_editor else ce
        return self.method(target, *args, **kwargs)


class _After:
    """A change to the text by any other way while the panel is away."""

    def __init__(self, ce: Any):
        self.ref = weakref.ref(ce)

    def __call__(self, *_args):
        ce = self.ref()
        if ce is not None and not _deleted(ce):
            bring(ce)


def guard(ce: Any) -> None:
    """Once per chapter editor, the first time its panel goes away."""
    if getattr(ce, "_away_guard", False):
        return
    try:
        ce._away_guard = True
        ce._replace_span = _Before(ce, type(ce)._replace_span, False)
        ce.editor.setTextCursor = _Before(ce, type(ce.editor).setTextCursor, True)
        ce._away_after = _After(ce)
        ce.editor.document().undoCommandAdded.connect(ce._away_after)
    except Exception as e:
        print(f"[panel away] no guard: {e}")
