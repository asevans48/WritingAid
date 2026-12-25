"""Chat joins the side panel, and the separate sidebar goes (piece D.18).

Since E.4 and E.7 the panel's tabs are Preview · Planner · Feedback · Chat (``panel_tabs``): the
Companion named below as a tab is inside Feedback.

Before, the chat had a sidebar of its own at the main window's right edge
(a container with a ▶ Hide bar, one tab and a folded strip), beside
every screen, while Write had its own side panel (Planner · Feedback ·
Companion). Now there is one side panel:

* **On Write** (a chapter open, Write in the main window) Chat is the
  panel's fourth tab: **Planner · Feedback · Companion · Chat**.
* **On every other screen** (and on Write with no chapter open) the same
  panel shows **Chat alone**, at the main window's right edge, as the
  sidebar did (``Holder``). *D.20:* the whole panel instead, Planner ·
  Feedback · Companion · Chat: the open chapter's own panel, moved into
  the box at the right edge (``panel_away``), or with no chapter open the
  box's own four tabs (``Holder``).

**One chat.** There is one ``ChatWidget`` (``main_window.chat_widget``).
It is moved between the holder and the open chapter's Chat tab
(``ChatPage``) as the screen changes, never rebuilt, so its conversation,
its mode, what is typed and where it is scrolled to stay. Each chapter
editor's Chat tab is always there (the tab the writer last had on Write
comes back with it); the chat is taken out before a chapter editor goes
(``rescue``, the call line in ``ManuscriptEditor._clear_editor``).

**A reply while Chat is out of sight** lands in the conversation and
marks the Chat tab "Chat •" until the chat is seen.

**Every older way in stays** (rule 11): Ctrl+Shift+C (View ▸ Toggle Chat;
it was Ctrl+B until SP.17 (e), 21 Dec, when Ctrl+B was left to Bold) and
the toolbar's ✨ Chat
show the panel at Chat, or hide it when Chat is showing (``toggle_chat``);
Ctrl+\\ shows and hides the side panel, as ◧ Panel does
(``toggle_panel``; the strip's tooltip named it, it was never bound);
everything that opened the chat (✨ on a beat, Ask About This in the
Critique, 🎤 Interview…, the draft window's Ask AI, a voice command, the
Prose Profile's "ask the chat") calls ``show_chat``.

**Nothing stored changes.** The old sidebar's width and folded state were
never saved (no ``saveState``, no settings key), and neither is the side
panel's, so there is nothing to carry over or to keep readable; the
chat's own stored setting (its conversation splitter's sizes) is the
chat's and is read as before.

**Open until the writer closes it (LF.12).** Choosing a chapter, Next,
Previous and coming back to Write change neither whether the panel is open
nor its tab. Four things say it, each for one thing only:

* ``write_open``: the panel is open on **Write**, whichever chapter is open
  there, or none. While a chapter's panel is in its place on Write the panel
  itself says so (its Hide ✕, ◧ Panel, the divider), and this is read from it
  as it leaves: its chapter goes (``rescue``) or Write does (``panel_away``).
* ``want_open``: the panel is open **beside the other screens**.
* ``_carry``: the tab that was in sight as a chapter editor went, for the next.
* ``bring_open``: Write is being shown for a panel's own action, this once.

With no chapter open the box at the right is the one panel there is, so
closing or opening it is both (``wish``). A chapter chosen in the list beside
another screen keeps on Write a panel that is in sight there (``chosen``).

A screen in its own window (D.4) had no
chat and has none: the chat stays with the main window, and Write's Chat
tab, while Write is out, says where it is.
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import QEvent, QObject, Qt, QTimer
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QLabel, QTabWidget, QVBoxLayout, QWidget

from src.ui import layout_words

TAB = layout_words.CHAT
UNREAD = "Chat •"
UNREAD_TIP = "A reply arrived while Chat was out of sight"
PANEL_KEY = "Ctrl+\\"
CHAT_KEY = "Ctrl+Shift+C"     # View ▸ Toggle Chat (SP.17 (e): Ctrl+B is Bold)
ELSEWHERE = "Chat is in the main window's side panel."
MIN_W = 300          # as Write's side panel
# Four names and Hide ✕ at the panel's least width (300 px): the tabs keep
# 4 px each side instead of 10, so every name is whole at 1024 × 600 and
# at 150% (with 10 px Qt shortened all four to "Pla…", "C…").
TAB_PAD = " QTabBar::tab { padding: 4px 4px; }"
# Chat's head at the panel's least width: shorter words before anything is
# cut (narrow rows); the full words head the tooltip.
SHORT = {"remember_btn": ("📌 Remember", "📌 Keep"), "add_event_btn": ("+ Arc event", "+ Event")}
MAX_W = 460          # as the old sidebar


def _deleted(obj: Any) -> bool:
    if obj is None:
        return True
    try:
        from PyQt6 import sip
        return sip.isdeleted(obj)
    except Exception:
        return True


def panel_style() -> str:
    """The look of Write's side panel (``ChapterEditor.right_panel``)."""
    from src.ui.ui_kit import plain_look
    return ("QTabWidget::pane { border: none; } QTabBar::tab { font-size: 11px; padding: 4px 10px; }"
            + plain_look(size=13, pad="8px 16px") + TAB_PAD)


class ChatPage(QWidget):
    """A Chat tab's page: holds the chat when it is here; otherwise a line
    saying where it is."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("chatPage")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.note = QLabel(ELSEWHERE)
        self.note.setWordWrap(True)
        self.note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        from src.ui.ui_kit import text_style
        self.note.setStyleSheet(text_style("ink_soft", 12))
        lay.addWidget(self.note, 1)
        self.tabs: Optional[QTabWidget] = None

    def chat(self) -> Optional[QWidget]:
        lay = self.layout()
        for i in range(lay.count()):
            w = lay.itemAt(i).widget()
            if w is not None and w is not self.note:
                return w
        return None

    def take(self, chat: QWidget) -> None:
        if chat.parentWidget() is self:
            return
        old = chat.parentWidget()
        if old is not None and old.layout() is not None:
            old.layout().removeWidget(chat)
        if isinstance(old, ChatPage):
            old.note.setVisible(True)
        self.layout().insertWidget(0, chat, 1)
        self.note.setVisible(False)
        chat.setVisible(True)                 # shown with its page, hidden with it


class Holder(QTabWidget):
    """The side panel's own tabs at the main window's right edge, while no
    chapter is open (D.20: Planner · Feedback · Companion · Chat; D.18 had
    Chat alone), in the side panel's look. With a chapter open, the
    chapter's own panel shows instead (``panel_away``)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("chatSidePanel")
        self.setStyleSheet(panel_style())
        from src.ui import tab_names
        tab_names.whole(self, 11)
        from src.ui import seen
        self.setStyleSheet(self.styleSheet() + seen.field_edges())   # LF.8b
        from src.ui import panel_away
        from src.ui import panel_tabs
        self.preview_page = panel_away.placeholder(layout_words.PREVIEW_EMPTY)   # E.7
        self.planner_page = panel_away.placeholder()
        # E.4: Feedback holds the Companion, here at its Whole book.
        self.companion_page = panel_away.placeholder()
        self.feedback_page = QWidget()
        inside = QVBoxLayout(self.feedback_page)
        inside.setContentsMargins(0, 0, 0, 0)
        inside.addWidget(self.companion_page)
        self.feedback_page.label = self.companion_page.label
        self.page = ChatPage()
        self.page.tabs = self
        pages = {layout_words.PREVIEW: self.preview_page, layout_words.PLANNER: self.planner_page,
                 layout_words.FEEDBACK: self.feedback_page, layout_words.CHAT: self.page}
        for name in panel_tabs.names():
            self.addTab(pages[name], name)
        # Chat, as the panel beside the screens was, until another tab has been used (E.4)
        panel_tabs.follow(self, first=layout_words.CHAT)
        from src.ui.companion_panel import close_button
        self.close_btn = close_button(
            f"Hide the side panel: show it again with ✨ Chat ({CHAT_KEY}) or {PANEL_KEY}",
            label="Hide ✕")
        self.setCornerWidget(self.close_btn, Qt.Corner.TopRightCorner)
        self.setMinimumWidth(MIN_W)
        self.setMaximumWidth(MAX_W)


class _Seen(QObject):
    """The chat shown: its Chat tab loses its mark."""

    def __init__(self, side: "ChatSide"):
        super().__init__(side)
        self.side = side

    def eventFilter(self, obj, event):
        try:
            if event.type() == QEvent.Type.Show:
                self.side.clear_unread()
        except Exception:
            pass
        return False


class _HeadFit(QObject):
    """Chat's head (💬 Chat, Clear, + Arc event, 📌 Remember): where the
    panel is too narrow for the words, the two longer buttons say
    "📌 Keep" and "+ Event"; their tooltips start with the full words.
    E.5: only if they are in the head, which they are when More ▾
    (``chat_more``) could not be made; in it they keep their full words."""

    def __init__(self, chat: QWidget):
        super().__init__(chat)
        self.chat = chat
        self.tips = {}
        head = getattr(chat, "header_frame", None)
        if head is None:
            return
        for name in SHORT:
            btn = getattr(chat, name, None)
            if btn is not None:
                self.tips[name] = btn.toolTip()
                btn.installEventFilter(self)       # shown or hidden: fit again
        head.installEventFilter(self)

    def eventFilter(self, obj, event):
        try:
            if event.type() in (QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.Hide):
                self.fit()
        except Exception:
            pass
        return False

    def _need(self, short: bool) -> int:
        head = self.chat.header_frame
        lay = head.layout()
        m = lay.contentsMargins()
        total, shown = m.left() + m.right(), 0
        for i in range(lay.count()):
            w = lay.itemAt(i).widget()
            if w is None or w.isHidden():
                continue
            w.ensurePolished()
            width = w.sizeHint().width()
            for name, (long, brief) in SHORT.items():
                if w is getattr(self.chat, name, None):
                    fm = w.fontMetrics()
                    want = brief if short else long
                    width += fm.horizontalAdvance(want) - fm.horizontalAdvance(w.text())
            total += width
            shown += 1
        return total + max(0, shown - 1) * lay.spacing()

    def fit(self) -> None:
        head = getattr(self.chat, "header_frame", None)
        if head is None or _deleted(head) or head.width() <= 0:
            return
        short = self._need(False) > head.width()
        for name, (long, brief) in SHORT.items():
            btn = getattr(self.chat, name, None)
            if btn is None or _deleted(btn) or not head.isAncestorOf(btn):
                continue
            text = brief if short else long
            if btn.text() != text:
                btn.setText(text)
                tip = self.tips.get(name, "")
                btn.setToolTip(f"{long}: {tip}" if short else tip)


class ChatSide(QObject):
    """``main_window.chat_side``: where the one chat is, and the holder."""

    def __init__(self, main_window: Any):
        super().__init__(main_window)
        self.mw = main_window
        self.chat = main_window.chat_widget
        self.holder = Holder()
        self.holder.close_btn.clicked.connect(self.hide_holder)
        from src.ui import panel_away
        self.box = panel_away.Box(self.holder)    # D.20: the panel beside every screen but Write
        self.want_open = True                 # open beside the other screens (the sidebar was open)
        self.unread = False
        self._carry = ""                      # the tab in sight as a chapter editor went (LF.12: any of the four)
        self.away_ce = None                   # D.20: the chapter editor whose panel is in the box
        self.away_role = None                 # its tab, kept for the next chapter's panel
        self.write_open = True                # open on Write, from chapter to chapter (LF.12; see the top)
        self.write_sizes = []
        self.write_tip = ""
        self.book_panel = None                # the Companion with no chapter (Whole book)
        self.book_wanted = False              # SP.19: built when its page first shows
        self.bring_open = False               # Write shown for a panel's action: its panel open
        self.holder.page.take(self.chat)
        self._seen = _Seen(self)
        self.chat.installEventFilter(self._seen)
        self._wrap_add_message()
        self._head = _HeadFit(self.chat)

    # ── Where the chat goes ──────────────────────────────────────────

    def write_out(self) -> bool:
        return self._write_out()

    def _write_out(self) -> bool:
        groups = getattr(self.mw, "screen_groups", None)
        if groups is None:
            return False
        try:
            unit = groups.screen_unit(self.mw.manuscript_editor)
            if unit is None:
                return False
            group = groups.group_of(unit)
            return unit.is_out or (group is not None and group.is_out)
        except Exception:
            return False

    def _main_screen(self) -> Any:
        groups = getattr(self.mw, "screen_groups", None)
        if groups is not None:
            return groups.current_screen()
        tabs = getattr(self.mw, "tab_widget", None)
        return tabs.currentWidget() if tabs is not None else None

    def current_editor(self) -> Any:
        """The chapter last open in Write (its chapter editor), wherever the
        writer is: its panel is the side panel (D.20)."""
        me = getattr(self.mw, "manuscript_editor", None)
        ce = getattr(me, "current_chapter_editor", None) if me is not None else None
        page = getattr(ce, "chat_page", None) if ce is not None else None
        if _deleted(ce) or _deleted(page) or getattr(ce, "chapter", None) is None \
                or _deleted(getattr(ce, "right_panel", None)):
            return None
        return ce

    def editor(self) -> Any:
        """The chapter editor whose panel is in its place: Write's open
        chapter, while Write is the main window's screen."""
        ce = self.current_editor()
        if ce is None:
            return None
        if self._main_screen() is not self.mw.manuscript_editor or self._write_out():
            return None
        return ce

    def _on_write(self) -> bool:
        return self._main_screen() is self.mw.manuscript_editor and not self._write_out()

    def place(self) -> None:
        if _deleted(self.chat) or _deleted(self.box):
            return
        from src.ui import panel_away, panel_tabs
        here = self.editor()
        ce = here if here is not None else self.current_editor()
        if here is not None:                  # Write: the panel in its chapter editor
            new = self.chat.parentWidget() is not here.chat_page   # LF.12: a chapter just opened
            panel_away.give_back(self)
            panel_away.drop_book(self)
            self._move(here.chat_page)
            self.box.setVisible(False)
            self.holder.setVisible(False)     # its tab is no longer the one last used
            if self.bring_open:
                here._show_right_panel()
            elif self._carry or (new and self.write_open):   # LF.12: as it was, on the same tab
                here._show_right_panel(panel_tabs.named(here.right_panel, self._carry))
            from src.ui.soon import soon
            soon(here._sync_panel_state, here)   # ◧ Panel pressed or not, once the page is drawn
        elif ce is not None:                  # elsewhere: the same panel, beside the screen
            panel_away.take(self, ce)
            self._move(ce.chat_page)
        else:                                 # no chapter open: the box's own tabs
            panel_away.give_back(self)
            panel_away.no_chapter(self)
            if self._carry:                   # E.7: the Preview waits for the next part
                panel_tabs.show(self.holder, self._carry)
            self._move(self.holder.page)
            self.box.setVisible(self.write_open if self._on_write() else self.want_open)
        self._carry, self.bring_open = "", False
        self._marks()
        panel_away.sync_head(self)
        from src.ui import chapters_away; chapters_away.place(self.mw)   # N.5, E.2: the list beside

    def fill_change(self) -> None:
        from src.ui import panel_away
        try:
            panel_away.fill_change(self)
        except Exception as e:                # never escape a slot
            print(f"[chat side] {e}")

    def change_to(self, chapter_id: str) -> bool:
        from src.ui import panel_away
        try:
            return panel_away.change_to(self, chapter_id)
        except Exception as e:
            print(f"[chat side] {e}")
            return False

    def project_changed(self) -> None:
        """The Companion with no chapter changed the story memory or the
        style sheet: the project is changed, as from a chapter's."""
        on_changed = getattr(self.mw, "_on_content_changed", None)
        if callable(on_changed):
            try:
                on_changed()
            except Exception as e:
                print(f"[chat side] {e}")

    def _move(self, page: ChatPage) -> None:
        if self.chat.parentWidget() is page:
            return
        history = getattr(self.chat, "chat_history", None)
        bar = history.verticalScrollBar() if history is not None else None
        value = bar.value() if bar is not None else 0
        at_end = bar is not None and value >= bar.maximum()
        page.take(self.chat)
        if bar is not None:
            self._scroll(bar, value, at_end)
            QTimer.singleShot(0, lambda: self._scroll(bar, value, at_end))

    def _scroll(self, bar: Any, value: int, at_end: bool) -> None:
        if _deleted(self) or _deleted(bar):
            return
        bar.setValue(bar.maximum() if at_end else value)

    def _showing(self) -> str:
        """The tab to open the next part's panel on: the one in front, if the
        panel can be seen now (LF.12; it was Chat and Preview only)."""
        from src.ui import panel_tabs
        tabs = getattr(self.chat.parentWidget(), "tabs", None)
        return panel_tabs.current(tabs) if not _deleted(tabs) and tabs.isVisible() else ""

    def rescue(self) -> None:
        """Before a chapter editor goes: the chat comes out of its Chat
        tab, and comes back into the next chapter's on the same tab; a panel
        away from Write goes home first, so it goes with its chapter
        editor (D.20), and the next chapter's panel opens on its tab."""
        if _deleted(self.chat) or _deleted(self.box):
            return
        carry = self._showing()
        from src.ui import panel_away
        page = self.chat.parentWidget()
        if page is not self.holder.page:
            if self.away_ce is None and not _deleted(page.tabs):   # LF.12: in its place on Write
                self.write_open = not page.tabs.isHidden()
            panel_away.give_back(self, leaving=True)
            self._carry = carry
            self._move(self.holder.page)
        elif carry:                           # no part was open: the box's own tab waits for one (LF.12)
            self._carry = carry
        QTimer.singleShot(0, lambda: None if _deleted(self) else self.place())

    # ── Showing and hiding ───────────────────────────────────────────

    def chat_showing(self) -> bool:
        return not _deleted(self.chat) and self.chat.isVisible()

    def wish(self, shown: bool) -> None:
        """The writer opened or closed the panel beside a screen. With no
        chapter open it is the only panel there is, so it is Write's too."""
        self.want_open = shown
        if self.current_editor() is None:
            self.write_open = shown

    def chosen(self) -> None:
        """A chapter was chosen in the list beside another screen, and Write
        is about to show: a panel in sight stays in sight (LF.12)."""
        if not self.write_out() and not _deleted(self.box) and self.box.isVisible():
            self.write_open = True

    def show_chat(self) -> Any:
        self.wish(True)
        from src.ui import list_room; list_room.opening(self.mw, list_room.PANEL)   # E.2: the panel is kept
        self.place()
        ce = self.current_editor()
        if ce is not None:                    # on Write, or its panel beside this screen
            ce._show_right_panel(ce.chat_page)
            if self.away_ce is ce:
                self.box.setVisible(True)
        else:
            self.box.setVisible(True)
            self.holder.setCurrentWidget(self.holder.page)
        list_room.settle(self.mw)
        self.clear_unread()
        return self.chat

    def hide_chat(self, for_room: bool = False) -> None:
        """``for_room``: closed to make room for the list (``list_room``),
        not by the writer, so Write's own stays as it was (LF.12)."""
        if for_room:
            self.want_open = False
        else:
            self.wish(False)
        ce = self.current_editor()
        if ce is not None:
            ce._hide_right_panel()            # away: the box follows its panel
        self.box.setVisible(False)

    def hide_holder(self) -> None:
        self.wish(False)
        rp = getattr(self.away_ce, "right_panel", None) if self.away_ce is not None else None
        if not _deleted(rp):
            rp.setVisible(False)
        self.box.setVisible(False)

    def toggle_chat(self) -> None:
        if self.chat_showing():
            self.hide_chat()
        else:
            self.show_chat()

    def toggle_panel(self) -> None:
        ce = self.current_editor()
        if ce is not None:                    # on Write, or its panel beside this screen
            if self.editor() is None:
                self.place()
            ce._toggle_side_panel()
            if self.chat_showing():
                self.clear_unread()
            return
        self.wish(not self.box.isVisible())
        self.box.setVisible(self.want_open)
        if self.want_open:
            from src.ui import list_room; list_room.settle(self.mw, list_room.PANEL)   # E.2

    # ── A reply while Chat is out of sight ───────────────────────────

    def _wrap_add_message(self) -> None:
        chat = self.chat
        original = chat.add_message
        side = self

        def add_message(sender, message, *args, **kwargs):
            if _deleted(chat):
                return None                   # the window has gone: nothing to land in
            result = original(sender, message, *args, **kwargs)
            if sender != "You":
                side.reply_landed()
            return result
        chat.add_message = add_message

    def reply_landed(self) -> None:
        try:
            from PyQt6.QtWidgets import QApplication
            if QApplication.instance() is None or _deleted(self) or _deleted(self.chat):
                return
            if not self.chat.isVisible():
                self.unread = True
                self._marks()
        except Exception as e:                # never break a reply
            print(f"[chat side] {e}")

    def clear_unread(self) -> None:
        if self.unread:
            self.unread = False
            self._marks()

    def _pages(self):
        pages = [self.holder.page]
        ce = getattr(getattr(self.mw, "manuscript_editor", None), "current_chapter_editor", None)
        page = getattr(ce, "chat_page", None) if ce is not None else None
        if not _deleted(page):
            pages.append(page)
        return pages

    def _marks(self) -> None:
        for page in self._pages():
            tabs = page.tabs
            if _deleted(tabs):
                continue
            i = tabs.indexOf(page)
            if i >= 0:
                tabs.setTabText(i, UNREAD if self.unread else TAB)
                tabs.setTabToolTip(i, UNREAD_TIP if self.unread else "")


# ── Call lines (rule 14) ─────────────────────────────────────────────

def install(main_window: Any) -> Optional[ChatSide]:
    """The main window's call line, after ``main_splitter`` holds the
    screens: the holder takes the old sidebar's place."""
    try:
        side = ChatSide(main_window)
        main_window.chat_side = side
        splitter = main_window.main_splitter
        splitter.addWidget(side.box)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        from src.ui import chapters_away; chapters_away.install(main_window)   # N.5, E.2
        side.panel_shortcut = QShortcut(QKeySequence(PANEL_KEY), main_window)
        side.panel_shortcut.setObjectName("sidePanelShortcut")
        side.panel_shortcut.activated.connect(side.toggle_panel)
        me = getattr(main_window, "manuscript_editor", None)
        if me is not None:
            me.chapter_switched.connect(side.place)
        changed = getattr(main_window, "project_changed", None)
        if changed is not None:
            changed.connect(side.place)       # D.20: a project opened: its Whole book, its chapters
        side.place()
        return side
    except Exception as e:
        print(f"[chat side] not installed: {e}")
        return None


def add_tab(chapter_editor: Any) -> None:
    """``ChapterEditor``'s call line: the side panel's fourth tab."""
    try:
        page = ChatPage()
        page.tabs = chapter_editor.right_panel
        tabs = chapter_editor.right_panel
        if TAB_PAD not in tabs.styleSheet():
            tabs.setStyleSheet(tabs.styleSheet() + TAB_PAD)
            from src.ui import tab_names
            tab_names.whole(tabs, 11)             # its font rule stays last
        tabs.addTab(page, TAB)
        chapter_editor.chat_page = page
    except Exception as e:                    # the other three tabs stay
        print(f"[chat side] no Chat tab: {e}")


def side_of(widget: Any) -> Optional[ChatSide]:
    """The ``ChatSide`` of ``widget``'s main window (a screen in its own
    window belongs to it too)."""
    w = widget
    while w is not None and not _deleted(w):
        side = getattr(w, "chat_side", None)
        if side is not None and not _deleted(side):
            return side
        try:
            w = w.parentWidget()
        except Exception:
            return None
    return None


def place(main_window: Any) -> None:
    side = side_of(main_window)
    if side is not None:
        side.place()


def rescue(manuscript_editor: Any) -> None:
    side = side_of(manuscript_editor)
    if side is not None:
        side.rescue()


def chosen(widget: Any) -> None:
    """The list's call line, before Write shows for a chapter chosen there."""
    side = side_of(widget)
    if side is not None:
        side.chosen()


def show_chat(widget: Any) -> Any:
    """The one call every "open in Chat" uses: the side panel at Chat.
    Returns the chat, or None when this window has none."""
    side = side_of(widget)
    if side is None:
        return None
    try:
        return side.show_chat()
    except Exception as e:
        print(f"[chat side] {e}")
        return None


def toggle_chat(main_window: Any) -> None:
    side = side_of(main_window)
    if side is not None:
        side.toggle_chat()


def toggle_panel(main_window: Any) -> None:
    side = side_of(main_window)
    if side is not None:
        side.toggle_panel()
