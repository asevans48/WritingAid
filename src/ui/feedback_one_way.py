"""Feedback: one way in (LF.5; docs/publishing/write_made_plain.md).

The Feedback tab had fifteen buttons in nine sections and nothing said which
to use. Now, top to bottom:

* the chapter's line and its stage, as before;
* **"Get feedback on this chapter"**, the tab's one coloured button. It is the
  next-fix card's own button (``NextFixCard.find_btn``), moved up here, so it
  does what it always did. **"More reports ▾"** is beside it;
* a line saying what the button gives, and "The three that matter most";
* the three views. Under This chapter, Next fixes is first and always there;
* **"From readers"** at the foot: the writer's own cards, "Add ▾", "Which of
  these have I dealt with?", and what readers sent back.

**More reports ▾ is read as it opens** from the parts that already exist: the
entries of Analyze ▾ (each marked ``REPORT`` where it is made), the widgets of
the Tests page (as ``write_line`` reads them) and the two sections' own
buttons. Nothing is written twice, and a test added to that page is here by
itself.

**A section with nothing in it is not drawn** (``ONLY_HELD``, and
``feedback_sources``). One the writer has asked for is, whatever the answer
(``asked``), and is open until they shut it (``open_now``). Shown only:
nothing is stored.

``install`` is ``feedback_whole.build``'s call line. If it fails the tab is
as it was before this piece, for that run.
"""

from __future__ import annotations

from typing import Any, List, Set, Tuple

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMenu, QVBoxLayout, QWidget

from src.models import project_kind
from src.ui import empty_shut, kind_words, ui_kit
from src.ui.styles import T

MORE = "More reports"
MORE_TIP = ("More reports: every other way of asking about this chapter, one at a time. Each "
            "answer shows in this tab.")
LINE = "What to fix next, most important first."
THREE = "The three that matter most"
REPORTS = "Reports"
AS_A_READER = "As a reader"
READ_AS_A_READER = "Read as a reader"
OVERLY = "Overly descriptive"
OVERLY_TIP = ("Overly descriptive: sentences that tell where they could show. A scan of the words; "
              "with a model, its judgement too. The answer shows under This chapter.")
FROM_READERS = "From readers"
ADD = "Add"
ADD_TIP = "Add: type a note a reader gave you, or bring in a file of their comments."
TYPE_A_NOTE = "Type a note…"
TYPE_A_NOTE_TIP = "Type a note: a card for something a reader or an editor said."
IMPORT = "Import readers' comments…"
#: Under the question, when a model is there to be asked (LF.8c).
SENT = ("The titles and the words of your cards are sent to the model; who they came from "
        "is not.")
NEEDS_A_MODEL = "This needs a model: choose one in Settings."
#: The property ``chapter_parts`` gives each entry of Analyze ▾ that is a
#: report: "critique", or the report's key.
REPORT = "feedbackReport"
CRITIQUE = "critique"
#: The Companion's sections drawn only when they hold something.
ONLY_HELD = ("notes", "overdescribed", "reader")
#: The first ones under This chapter, in order.
FIRST = ("fixes", "notes", "left_off")


# ── More reports ▾ ─────────────────────────────────────────────────────

class _More:
    """The menu, filled from the parts that exist each time it opens."""

    def __init__(self, way: "OneWay", button: Any):
        self.way, self.menu = way, button.menu()
        self.reports, self.reader = self.new_menu(self.menu), self.new_menu(self.menu)
        self.menu.aboutToShow.connect(lambda: _quiet(self.fill))

    def new_menu(self, menu: QMenu) -> QMenu:              # what ``write_line``'s entries ask for
        sub = QMenu(menu)
        sub.setToolTipsVisible(True)
        return sub

    def fill(self) -> None:
        from src.ui import write_line as wl, write_ribbon as wr
        ce, panel, menu = self.way.ce, self.way.panel, self.menu
        for m in (menu, self.reports, self.reader):
            m.clear()
        reports = [a for a in ce.analyze_btn.menu().actions() if a.property(REPORT)]
        menu.addActions([a for a in reports if a.property(REPORT) == CRITIQUE])
        self.reports.addActions([a for a in reports if a.property(REPORT) != CRITIQUE])
        act = menu.addMenu(self.reports)
        act.setText(REPORTS)
        act.setProperty("standsFor", ce.analyze_btn)       # LF.6: neither button is drawn now
        self._asks(self.reader, READ_AS_A_READER, "reader", panel.reader_btn,
                   f"{READ_AS_A_READER}: {_reader_about()} The answer shows under This chapter.")
        as_reader = menu.addMenu(self.reader)
        as_reader.setText(AS_A_READER)
        row, foot = getattr(ce, "tests_row", None), []
        if row is not None:
            row.sync()                                     # the kind, the model: as they are now
            as_reader.setProperty("standsFor", row.reader)
            self.reader.addSeparator()
            self.reader.addActions(row.reader.menu().actions())
            menu.addSeparator()
            foot = [wl._addr(row.model), wl._addr(row.change)]
            tests = [w for w in wl._widgets(row.flow) if not wl._put_away(w)]
            for w in tests:
                if wl._addr(w) not in (*foot, wl._addr(row.reader)):
                    wl._entry(self, menu, w, row.flow)
        self._asks(menu, OVERLY, "overdescribed", panel.over_btn, OVERLY_TIP)
        page = ce.write_ribbon.rows[wr.REVIEW]             # LF.6: a tool added to the Review page
        for w in wl._widgets(page):
            if not wl._put_away(w) and not wl._is_divider(w):
                wl._entry(self, menu, w, page)
        if foot:
            menu.addSeparator()
            for w in tests:
                if wl._addr(w) in foot:
                    wl._entry(self, menu, w, row.flow)

    def _asks(self, menu: QMenu, words: str, key: str, button: Any, tip: str) -> None:
        """An entry that presses ``button``, which is no longer drawn."""
        act = menu.addAction(words)
        act.setProperty("standsFor", button)
        act.setEnabled(button.isEnabled())
        act.setToolTip(project_kind.say(None, tip))
        act.triggered.connect(lambda _=False: _quiet(self.way.ask, key, button))


def _reader_about() -> str:
    from src.ui.companion_views import READER_ABOUT
    return READER_ABOUT


# ── The head: the button, More reports ▾ and the line ──────────────────

class Head(QWidget):
    def __init__(self, way: "OneWay"):
        super().__init__()
        self.setObjectName("feedbackHead")
        self.way = way
        from src.ui.write_line import menu_button
        self.more_btn = menu_button(self, MORE, MORE_TIP)
        self.more_btn.setObjectName("feedbackMore")
        self.more = _More(way, self.more_btn)
        column = QVBoxLayout(self)
        column.setContentsMargins(6, 4, 6, 4)
        column.setSpacing(4)
        self.row = ui_kit.FlowLayout()                     # the button first, full width, where narrow
        column.addLayout(self.row)
        self.line = kind_words.app_text(QLabel())
        self.line.setWordWrap(True)
        self.line.setTextFormat(Qt.TextFormat.RichText)
        self.line.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                          | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        self.line.setStyleSheet(ui_kit.text_style("text-body-strong", 12))
        self.line.linkActivated.connect(lambda _href: _quiet(way.ask_three))
        column.addWidget(self.line)
        self.offer_three(False)

    def offer_three(self, on: bool) -> None:
        """The model's three, offered while a model may be set up."""
        from src.ui.planner_empty import LINK
        self.line.setText(LINE + (f" <a href='three' style='color:{T[LINK]}'>{THREE}</a>" if on else ""))

    def event(self, event) -> bool:
        if event.type() in (QEvent.Type.Show, QEvent.Type.WindowActivate):
            _quiet(self.way.look)                          # back from Settings, say
        return super().event(event)


# ── From readers ───────────────────────────────────────────────────────

class FromReaders(QWidget):
    """The writer's own cards and what readers sent back, one part."""

    def __init__(self, way: "OneWay"):
        super().__init__()
        self.setObjectName("feedbackFromReaders")
        self.way, self.said = way, False
        from src.ui.write_line import menu_button
        self.add_btn = menu_button(self, ADD, ADD_TIP)
        self.add_btn.setObjectName("feedbackAdd")
        self.add_btn.menu().aboutToShow.connect(lambda: _quiet(self.fill))
        column = QVBoxLayout(self)
        column.setContentsMargins(6, 6, 6, 0)
        column.setSpacing(4)
        head = QHBoxLayout()
        self.heading = QLabel(FROM_READERS)
        self.heading.setStyleSheet(ui_kit.text_style("text-body-strong", 12, bold=True))
        head.addWidget(self.heading)
        head.addStretch()
        head.addWidget(self.add_btn)
        column.addLayout(head)
        self.column = column

    def take(self) -> None:
        """What the part holds, from where each was."""
        fw, view = self.way.fw, self.way.ce.readers_view
        self.sent = QLabel(SENT)
        self.sent.setWordWrap(True)
        self.sent.setStyleSheet(ui_kit.text_style("text-body-strong", 11))
        for w in (fw.entries, fw.analyze_btn, self.sent, fw.analysis_frame, view):
            self.column.addWidget(w)
        self.column.setAlignment(fw.analyze_btn, Qt.AlignmentFlag.AlignLeft)
        fw.analyze_btn.clicked.disconnect(fw._run_analysis)
        fw.analyze_btn.clicked.connect(self._pressed)
        fw.cards_changed.connect(self.look)
        view.import_link.hide()                            # Add ▾ has it
        self.look()

    def give_back(self) -> None:
        fw = self.way.fw
        try:
            fw.cards_changed.disconnect(self.look)
            fw.analyze_btn.clicked.disconnect(self._pressed)
            fw.analyze_btn.clicked.connect(fw._run_analysis)
        except TypeError:                                  # it had not got so far
            pass

    def fill(self) -> None:
        from src.ui import write_line as wl
        menu, fw, view = self.add_btn.menu(), self.way.fw, self.way.ce.readers_view
        menu.clear()
        act = menu.addAction(TYPE_A_NOTE)
        wl._click_for(act, fw.add_feedback_btn)
        act.setEnabled(fw.add_feedback_btn.isEnabled())
        act.setToolTip(TYPE_A_NOTE_TIP)
        act = menu.addAction(IMPORT)
        act.setProperty("standsFor", view.import_link)
        act.setEnabled(view.import_link.isEnabled())
        act.setToolTip(view.import_link.toolTip())
        act.triggered.connect(lambda _=False: view._link("import"))

    def look(self) -> None:
        """The question is there with a card to ask it of; its answer once
        it has been asked."""
        from src.ui import planner_empty
        fw = self.way.fw
        cards = bool(fw._entry_widgets)
        fw.analyze_btn.setVisible(cards)
        self.sent.setVisible(cards and planner_empty.model_set(fw))
        fw.analysis_frame.setVisible(cards and self.said)

    def _pressed(self, _checked: bool = False) -> None:
        _quiet(self.ask)

    def ask(self) -> None:
        from src.ui import panel_tabs, planner_empty       # the Planner's requests go the same way
        fw = self.way.fw
        if planner_empty.model_set(fw):
            fw._run_analysis()                             # with nothing to read it says so itself
            self.said = self.said or fw._is_processing
        else:
            fw.analysis_display.setPlainText(NEEDS_A_MODEL)
            self.said = True
        self.look()
        if self.said:
            panel_tabs.scroll_to(fw.scroll, fw.analysis_frame)


# ── The tab ────────────────────────────────────────────────────────────

class OneWay:
    """What this piece adds to one chapter's Feedback tab."""

    def __init__(self, ce: Any):
        self.ce, self.fw, self.panel = ce, ce.feedback_widget, ce.companion.panel
        self.asked: Set[str] = set()                       # drawn, whatever it holds
        self.open_now: Set[str] = set()                    # open until the writer shuts it
        self.head, self.readers = Head(self), FromReaders(self)

    def place(self) -> None:
        panel, fw, card = self.panel, self.fw, self.panel.queue
        self.head.row.addWidget(card.find_btn, 1)
        self.head.row.addWidget(self.head.more_btn)
        panel.layout().insertWidget(1, self.head)          # under the chapter's line
        card.at_the_head(self.head)
        card.find_btn.setStyleSheet(ui_kit.MAIN_BUTTON + _darker())
        card.find_btn.show()
        card.find_btn.clicked.connect(self._found)
        card.accept_btn.setStyleSheet("")                  # one coloured button in the tab
        page = panel.views.pages[0].layout()
        for n, key in enumerate(FIRST):
            page.removeWidget(panel.sections[key])
            page.insertWidget(n, panel.sections[key])
        for b in (panel.over_btn, panel.reader_btn, fw.add_feedback_btn, fw.title_label):
            b.hide()                                       # each is in one of the two menus; the tab is named
        fw.sources_layout.addWidget(self.readers)
        self.readers.take()
        self.ce.feedback_sources.draw_only_held(True)
        panel.one_way = self
        panel._apply_collapsed()
        self.look()

    def back(self) -> None:
        """As before this piece."""
        panel, fw, card, view = self.panel, self.fw, self.panel.queue, self.ce.readers_view
        panel.one_way = None
        card.layout().insertWidget(1, card.find_btn)
        card.at_the_head(None)                             # shown again, once it is in its place
        card.accept_btn.setStyleSheet(ui_kit.MAIN_BUTTON)
        fw.sources_layout.insertWidget(0, fw.entries)
        fw.sources_layout.addWidget(view)
        fw.analysis_header.addWidget(fw.analyze_btn)
        self.readers.give_back()
        fw.sources_layout.addWidget(fw.analysis_frame)
        for w in (panel.over_btn, panel.reader_btn, fw.add_feedback_btn, fw.title_label,
                  view.import_link, fw.analyze_btn, fw.analysis_frame,
                  *(panel.sections[k] for k in ONLY_HELD)):
            w.show()
        self.ce.feedback_sources.draw_only_held(False)
        self.head.hide()
        self.readers.hide()

    # ── Asking ──────────────────────────────────────────────────────

    def _found(self, _checked: bool = False) -> None:
        _quiet(self.bring, "fixes")

    def ask_three(self) -> None:
        self.panel.queue.three_requested.emit()
        self.bring("fixes")

    def ask(self, key: str, button: Any) -> None:
        """A section's own button, pressed from the menu: its answer is seen,
        even when it is that there is nothing."""
        self.asked.add(key)
        self.open_now.add(key)
        button.click()
        self.bring(key)

    def bring(self, key: str) -> None:
        self.open_now.add(key)
        self.ce._show_right_panel(self.panel.sections[key])

    def open_menu(self, menu: Any = None) -> Any:
        """More reports ▾ (or ``menu``, one of its own) open under its button,
        the panel open there first (LF.6: it was Tests ▾, on Write's line)."""
        btn = self.head.more_btn
        menu = menu or btn.menu()
        self.ce._show_right_panel(self.head)
        menu.popup(btn.mapToGlobal(btn.rect().bottomLeft()))
        return menu

    def look(self) -> None:
        self.ce.companion.queue._three_link()              # it tells the head

    def fresh(self) -> None:
        """Another chapter: nothing has been asked of it yet."""
        self.asked.clear()
        self.open_now.clear()
        self.readers.said = False
        self.readers.look()

    # ── What is drawn ───────────────────────────────────────────────

    def redraw(self, only: str = "") -> List[Tuple[Any, bool]]:
        """(section, whether to draw it) for each that has to change."""
        out = []
        for key in ONLY_HELD:
            section = self.panel.sections[key]
            want = key in self.asked or not empty_shut.is_empty(section)
            if only in ("", key) and section.isHidden() == want:
                out.append((section, want))
        return out


def _darker() -> str:
    """LF.4's darker violet: on the usual one Light's white words are 4.47 to 1."""
    from src.ui.planner_empty import FILL, FILL_OVER
    return (f"QPushButton {{ background: {T[FILL]}; }}"
            f"QPushButton:hover {{ background: {T[FILL_OVER]}; }}")


def _quiet(work: Any, *args: Any) -> None:
    try:
        work(*args)
    except Exception as e:                                 # noqa: BLE001 never escape a slot
        print(f"[feedback] {e}")


def install(ce: Any) -> bool:
    """``feedback_whole.build``'s call line, once Feedback holds the Companion."""
    way = None
    try:
        way = OneWay(ce)
        way.place()
        ce.feedback_one_way = way
        return True
    except Exception as e:                                 # noqa: BLE001
        print(f"[feedback] as it was before LF.5: {e}")
        if way is not None:
            _quiet(way.back)
        return False
