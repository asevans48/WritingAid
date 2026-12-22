"""The Companion's three views (piece D.15, part 4 (a)).

Asked for by the writer (29 Nov 2026): "Tests and details run together and
are not well delineated". Settled the same day ("i'll take the
recommendations"): a small row under the Companion's title line,

    This chapter · Whole book · Tests (4)

shows one group at a time. **This chapter** and **Whole book** are the two
groups the panel already divided with its lines "THIS CHAPTER" and "WHOLE
BOOK" (those lines are kept, hidden, as the row names the group); **Tests**
holds the cards (``test_result_card``). The Companion's inner tabs go from
0 to 3, agreed by the writer; no section or button is added.

* Running a test shows Tests (``show_tests``). With no result yet Tests is
  greyed and its tooltip says "Run a test from Write ▸ Tests".
* The row remembers the view for the session (``_LAST``; nothing stored):
  a chapter opened later starts on it. Typing never switches it.
* ``open_section`` and every "open in the Companion" go to the view that
  holds the section (``show_for``); Companion on the ribbon opens This
  chapter at Where you left off, as Details did.

Also here (part 3, empty sections give their room back): Notes as you write
shows its list and Go to · Suggest fix · Ask · Dismiss only once there is a
note (``fit_notes``); Reader's eye shows one line of what it gives, and its
result box only once there is a reading (``fit_reader``).
"""

from __future__ import annotations

from typing import Any, Iterator, List, Optional

from PyQt6.QtWidgets import QLabel, QTabBar, QVBoxLayout, QWidget

CHAPTER, BOOK, TESTS = 0, 1, 2
# The third view's name, in one place: Results since D.19, when Review's
# results joined the Tests cards (checklist section 3, D.16 to D.19 (d)).
TESTS_NAME = "Results"
NAMES = ("This chapter", "Whole book", TESTS_NAME)
TIPS = ("This chapter: where you left off, notes as you write, next fixes and the reader's "
        "eye for the open chapter",
        "Whole book: the story memory and your style sheet",
        f"{TESTS_NAME}: what Write ▸ Tests and Review found in this chapter")
NO_TESTS_TIP = (f"{TESTS_NAME}: Run a test from Write ▸ Tests, or a check or report from "
                "Review. Its results show here.")
BOOK_KEYS = frozenset({"memory", "style_sheet"})
DIVIDERS = ("THIS CHAPTER", "WHOLE BOOK")
READER_ABOUT = "Where attention dips, what a reader is wondering, and which emotional beats land."

_LAST = {"view": CHAPTER}                         # this session only


def _alive(obj: Any) -> bool:
    if obj is None:
        return False
    try:
        from PyQt6 import sip
        return not sip.isdeleted(obj)
    except Exception:
        return True


class Views:
    """The row and the three pages it shows, one at a time."""

    def __init__(self, panel: Any, bar: QTabBar, pages: List[QWidget]):
        self.panel, self.bar, self.pages = panel, bar, pages
        self.waiting_for_tests = False            # the session's view is Tests, none yet
        bar.currentChanged.connect(self._changed)

    def current(self) -> int:
        return self.bar.currentIndex()

    def show(self, view: int, remember: bool = True) -> None:
        if not self.bar.isTabEnabled(view):
            view = CHAPTER
        if remember:
            _LAST["view"] = view
            self.waiting_for_tests = False
        self.bar.blockSignals(True)
        self.bar.setCurrentIndex(view)
        self.bar.blockSignals(False)
        self._pages(view)

    def _changed(self, view: int) -> None:        # the writer's click
        try:
            self.show(view)
        except Exception as e:                    # never escape a slot
            print(f"[companion views] {e}")

    def _pages(self, view: int) -> None:
        for i, page in enumerate(self.pages):
            page.setVisible(i == view)
        try:
            from src.ui.ui_kit import relayout
            relayout(self.pages[view])
            self.panel.to_top()                   # E.4
        except Exception:
            pass

    def view_of(self, key: str) -> int:
        if key == "tests":
            return TESTS
        return BOOK if key in BOOK_KEYS else CHAPTER

    def show_for(self, key: str) -> None:
        self.show(self.view_of(key), remember=False)

    def sync_tests(self, count: int) -> None:
        """Results (4), or greyed with nothing to show (the Tests cards and,
        since D.19, Review's)."""
        from src.ui import review_cards
        count += review_cards.count(self.panel)
        enabled = count > 0 or self.panel_running()
        if not enabled and self.current() == TESTS:
            self.show(CHAPTER, remember=False)    # before Qt moves on to a tab of its choosing
        self.bar.blockSignals(True)
        self.bar.setTabEnabled(TESTS, enabled)
        self.bar.blockSignals(False)
        self.bar.setTabText(TESTS, f"{NAMES[TESTS]} ({count})" if count else NAMES[TESTS])
        self.bar.setTabToolTip(TESTS, TIPS[TESTS] if count else NO_TESTS_TIP)
        if count and self.waiting_for_tests and self.current() != TESTS:
            self.show(TESTS, remember=False)

    def panel_running(self) -> bool:
        from src.ui import review_cards
        return getattr(self.panel, "_tests_running", None) is not None \
            or bool(getattr(self.panel, "_tests_status", "")) \
            or review_cards.running(self.panel)

    def each_shown(self) -> Iterator[int]:
        """Every view that can be shown, in turn, then back (the harness
        counts the panel across its views: rule 13)."""
        was = self.current()
        try:
            for view in range(len(self.pages)):
                if self.bar.isTabEnabled(view):
                    self.bar.blockSignals(True)
                    self.bar.setCurrentIndex(view)
                    self.bar.blockSignals(False)
                    for i, page in enumerate(self.pages):
                        page.setVisible(i == view)
                    yield view
        finally:
            self.show(was, remember=False)


def _divider(w: Any) -> bool:
    """"THIS CHAPTER" or "WHOLE BOOK" (no isinstance on what Qt hands back)."""
    return w.inherits("QLabel") and callable(getattr(w, "text", None)) and w.text() in DIVIDERS


def install(panel: Any, outer: QVBoxLayout, layout: QVBoxLayout) -> Optional[Views]:
    """The call line at the end of ``CompanionPanel.__init__``: the row
    under the title line, and the panel's sections moved, in their order,
    into the page of the group they were under."""
    try:
        return _install(panel, outer, layout)
    except Exception as e:                        # the panel stays one scroll, as before
        print(f"[companion views] {e}")
        return None


def _install(panel: Any, outer: QVBoxLayout, layout: QVBoxLayout) -> Views:
    from src.ui import tab_names
    pages = []
    for name in ("companionChapterView", "companionBookView", "companionTestsView"):
        page = QWidget()
        page.setObjectName(name)
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(layout.spacing())
        pages.append(page)
    tests_section = getattr(panel, "tests_section", None)
    group, moved = CHAPTER, []
    for i in range(layout.count()):
        item = layout.itemAt(i)
        w = item.widget()
        if w is None:
            continue
        if _divider(w):
            group = CHAPTER if w.text() == DIVIDERS[0] else BOOK
            w.hide()                              # the row names the group now
            continue
        moved.append((w, TESTS if w is tests_section else group))
    for w, view in moved:
        layout.removeWidget(w)
        pages[view].layout().addWidget(w)
    if tests_section is not None:                 # the row's Tests (4) is its heading now
        tests_section.header.hide()
        tests_section.set_open(True)
    at = 0
    for i in range(layout.count()):              # the pages go where the first section was
        w = layout.itemAt(i).widget()
        if w is not None and _divider(w) and w.text() == DIVIDERS[0]:
            at = i + 1
            break
    for n, page in enumerate(pages):
        layout.insertWidget(at + n, page)
    empty = QLabel(f"{NO_TESTS_TIP.split(': ', 1)[1]}")
    empty.setObjectName("companionNoTests")
    empty.setWordWrap(True)
    from src.ui.ui_kit import text_style
    empty.setStyleSheet(text_style("ink_faint", 11))
    pages[TESTS].layout().addWidget(empty)
    panel.companion_no_tests = empty
    from src.ui import review_cards; review_cards.install(panel, pages[TESTS].layout())   # D.19

    bar = QTabBar()
    bar.setObjectName("companionViews")
    bar.setDrawBase(False)
    bar.setExpanding(False)
    bar.setDocumentMode(True)
    for name, tip in zip(NAMES, TIPS):
        bar.setTabToolTip(bar.addTab(name), tip)
    tab_names.whole(bar, 11)
    from src.ui import side_look; side_look.segment_bar(bar)   # N.7: segmented in Nocturne
    outer.insertWidget(1, bar)                    # under the title line
    views = Views(panel, bar, pages)
    panel.views = views
    views.sync_tests(0)
    start = _LAST["view"]
    views.waiting_for_tests = start == TESTS
    views.show(start if start != TESTS else CHAPTER, remember=False)
    fit_reader(panel, False)
    return views


def _views(panel: Any) -> Optional[Views]:
    views = getattr(panel, "views", None)
    return views if views is not None and _alive(views.bar) else None


def show_for(panel: Any, key: str) -> None:
    """The view that holds section ``key`` (``open_section``, Feedback's
    "Open in the Companion", the ribbon's Companion)."""
    views = _views(panel)
    if views is not None:
        views.show_for(key)


def show_tests(panel: Any) -> None:
    """A test was run: show Tests (and remember it for the session)."""
    views = _views(panel)
    if views is not None:
        views.bar.blockSignals(True)
        views.bar.setTabEnabled(TESTS, True)      # a run under way shows before its result
        views.bar.blockSignals(False)
        views.show(TESTS)


def sync_tests(panel: Any, count: int) -> None:
    views = _views(panel)
    if views is not None:
        views.sync_tests(count)
        empty = getattr(panel, "companion_no_tests", None)
        if empty is not None and _alive(empty):
            from src.ui import review_cards
            empty.setVisible(count + review_cards.count(panel) == 0
                             and not views.panel_running())


# ── Empty sections give their room back (part 3) ──────────────────────

def fit_notes(panel: Any) -> None:
    """The call line in ``_update_note_buttons``: the list and its buttons
    show with the first note (greyed and of no use before it)."""
    try:
        has = bool(getattr(panel, "notes", None))
        panel.notes_list.setVisible(has)
        for b in (panel.go_btn, panel.fix_note_btn, panel.ask_btn, panel.dismiss_btn):
            b.setVisible(has)
    except Exception as e:
        print(f"[companion views] {e}")


def fit_reader(panel: Any, shown: bool) -> None:
    """Reader's eye: its button and one line of what it shows; the result
    box once there is a reading (or one is under way)."""
    try:
        about = getattr(panel, "reader_about", None)
        if about is None:
            about = QLabel(READER_ABOUT)
            about.setObjectName("readerAbout")
            about.setWordWrap(True)
            from src.ui import empty_shut; empty_shut.standing(about)   # E.4b
            from src.ui.ui_kit import text_style
            about.setStyleSheet(text_style("ink_faint", 10))
            lay = panel.sections["reader"].body_layout
            lay.insertWidget(lay.indexOf(panel.reader_view), about)
            panel.reader_about = about
        panel.reader_view.setVisible(shown)
        about.setVisible(not shown)
    except Exception as e:
        print(f"[companion views] {e}")


def forget() -> None:
    """Back to This chapter (tests; a new run of the app starts so)."""
    _LAST["view"] = CHAPTER
