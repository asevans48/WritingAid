"""File ▸ Put Back Deleted…: what was deleted from the project, and the way back
(LF.24). What is kept, and the putting back, is ``src/models/deleted_store.py``;
this module lists it, asks when something new is in its place, and has the Write
screen show the result. ``main_window.py`` has a call line only.

A row is a ``deleted_store.Deleted``. A dropped draft's and a dropped
subproject's (LF.25) have their words and their deeds in ``src/ui/dropped_things.py``;
:data:`WAYS` has the deed for each ``what``. The end of every row is :func:`when` it
went and the days :func:`left` before it is erased (LF.26; ``deleted_erased``)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable, Dict, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QListWidget, QMessageBox, QPushButton,
                             QVBoxLayout)

from src.models import deleted_erased, folder_moves
from src.models import deleted_store as store
from src.models import project_kind as pk
from src.ui import deleted_erasing, dropped_things, ui_kit

TITLE = "Put Back Deleted"
ENTRY = "Put Back Deleted…"
TIP = ("See the chapters, the drafts and the subprojects deleted from this project, and put one back with "
       "everything it had.")
UNSAVED = "Save the project first: what is deleted is kept in the project's folder."
HEAD = (f"What you delete is kept inside the project's folder for {deleted_erased.KEEP_DAYS} days, then erased the next "
        "time the project is opened. Choose one to put it back where it was.")
EMPTY = "Nothing deleted from this project is waiting to be put back: no chapter, no draft and no subproject."
OLD = ("Deleted before the app kept a chapter whole: its words and versions come back, but its title, its "
       "Planner and its annotations were not kept. It goes to the place it had.")
WHOLE = "It comes back with its versions, its saved copies, its Planner and its annotations."
WHOLE_DRAFT = "It comes back with its versions, its Planner and its annotations."
GONE = ("It cannot be put back now: {name} it came from is not in the project any more. If that is in "
        "this list, put that back first.")
UNREADABLE = ("What was kept about it cannot be read, so the app does not put it back. Nothing in it was changed. "
              "Its files are in the project's folder, in:\n{folder}")
NEWER = "A newer version of the app deleted it. Open the project with that version to put it back."
KEPT = "kept until you remove it"
IN_USE = "kept: the project may still use it"
USED = "The app does not erase it, because the project may still use what is in its folder."
NEVER = "The app does not erase it: it is kept until you remove its folder yourself."
FOLDER = " In the project's folder it is:\n{folder}"
NOT_BACK = "It was not put back. The manuscript is as it was, and it is still in this list."
NOT_SAVED = ("It was not put back: the project could not be saved with it, so everything was put as it was. It is "
             "still in this list.")
PART_WAY = ("The disk stopped part way, and would not undo what was done, so what you see in the manuscript now is "
            "what the disk has. No words are lost: each chapter is in the manuscript or in this list. If the project "
            "is on an outside drive, check that it is still connected, then save.")
REPLACE, KEEP_BOTH, CANCEL = "Replace", "Keep Both", "Cancel"


# ── The way in ─────────────────────────────────────────────────────────

def add_to_file_menu(mw: Any, menu: Any) -> Any:
    """The call line in ``MainWindow._create_menu_bar``, after Project Checkpoints."""
    entry = QAction(ENTRY, menu)
    entry.setToolTip(TIP)
    entry.triggered.connect(lambda *_: open_from(mw))
    menu.addAction(entry)
    return entry


def open_from(mw: Any) -> None:
    project = mw.current_project
    if not project or not project.project_path:
        tell(mw, UNSAVED)
        return
    deleted_erasing.stop(mw)                               # nothing goes while it is being put back
    run_window(mw.manuscript_editor, mw)


def run_window(me: Any, parent: Any) -> None:
    dlg = DeletedWindow(me, parent)
    try:
        dlg.exec()
    finally:
        dlg.deleteLater()


def tell(parent: Any, text: str) -> None:
    QMessageBox.warning(parent, TITLE, text)


# ── The words ──────────────────────────────────────────────────────────

def when(at: Optional[datetime], now: Optional[datetime] = None) -> str:
    """"Deleted 24 December, 5:20 pm"; the year when it is not this one."""
    if at is None:
        return "Deleted, the day is not known"
    return f"Deleted {clock(at, now)}"


def clock(at: datetime, now: Optional[datetime] = None) -> str:
    """"24 December, 5:20 pm"."""
    year = "" if at.year == (now or datetime.now()).year else f" {at.year}"
    return f"{at.day} {at:%B}{year}, {at.hour % 12 or 12}:{at:%M} {'pm' if at.hour >= 12 else 'am'}"


def left(d: Any, now: Optional[datetime] = None) -> str:
    """"erased in 9 days"; for one that is never erased, that it is kept."""
    end, now = deleted_erased.ends(d), now or datetime.now()
    if end is None:
        return IN_USE if d.held == store.USED else KEPT
    if end <= now:
        return "erased the next time the project is opened"
    days = (end.date() - now.date()).days
    return f"erased in {days} days" if days > 1 else "erased tomorrow" if days else "erased today"


def _say(project: Any, d: Any, text: str) -> str:
    """In the words of the manuscript it came from (a podcast's episode)."""
    with pk.as_manuscript(project, d.scope):
        return pk.say(project, text)


def from_where(project: Any, d: Any) -> str:
    """The manuscript or the draft it was in, by its name now."""
    if d.draft:
        draft = project.get_draft(d.draft)
        return f"the draft “{draft.name if draft else d.name}”"
    if d.scope:
        sub = project.get_subproject(d.scope)
        name = sub.name if sub else d.name
        return f"“{name}”" if name else "a subproject"
    return _say(project, d, "Main manuscript")


def row_words(project: Any, d: Any) -> str:
    """A row: what it is, then whose it was, its words, and when it went."""
    went = f"{when(d.deleted_at)} · {left(d)}"
    if d.what != store.CHAPTER:
        return dropped_things.row_words(project, d, went)
    where = from_where(project, d)
    head = d.title or _say(project, d, f"Chapter {d.number}")
    if d.begins:
        head += f": “{d.begins}…”"
    count = f"{d.words:,} word{'' if d.words == 1 else 's'}"
    return f"{head}\n{where[:1].upper()}{where[1:]} · {count} · {went}"


def why_not(project: Any, d: Any) -> str:
    """Why it cannot be put back; "" when it can."""
    if d.problem == store.UNREADABLE:
        return UNREADABLE.format(folder=d.folder)
    if d.problem == store.NEWER:
        return NEWER
    if d.what == store.VERSIONS:
        return dropped_things.NO_DRAFT
    if store.home_of(project, d) is None:
        return GONE.format(name=from_where(project, d))
    return ""


def about(project: Any, d: Any) -> str:
    """Under the list, for the row chosen: what comes back, or why it cannot; and
    whose folder is the writer's to remove."""
    text = _about(project, d)
    if deleted_erased.ends(d) is not None:
        return text
    stays = USED if d.held == store.USED else NEVER
    return f"{stays} {text}" if d.folder in text else f"{text} {stays}{FOLDER.format(folder=d.folder)}"


def _about(project: Any, d: Any) -> str:
    no = why_not(project, d)
    if d.what != store.CHAPTER and (not no or d.what == store.VERSIONS):
        return dropped_things.about(project, d)
    return no or _say(project, d, OLD if d.record is None else WHOLE_DRAFT if d.draft else WHOLE)


def ask(parent: Any, project: Any, d: Any, there: Any, chapters: Any) -> str:
    """Something new is in its place: REPLACE, KEEP_BOTH or CANCEL."""
    same = store.alike(there.title, d.title)
    return ask_box(parent, _say(project, d, f"Chapter {there.number} is called “{{0}}” too." if same else
                     f"Chapter {there.number}, “{{0}}”, is another copy of the one you are putting back.")
                   .replace("{0}", there.title), _say(
        project, d, f"{REPLACE}: the one in the manuscript now is deleted, and kept as this one was, so it can be "
        "put back too. This one takes its place.\n\n"
        f"{KEEP_BOTH}: this one comes back as “{{0}}”, with the date it was last changed.\n\n"
        f"{CANCEL}: nothing changes.").replace("{0}", store.dated(d, chapters)))


def ask_box(parent: Any, text: str, more: str) -> str:
    """The question, for every kind of thing: the word of the button pressed."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle(TITLE)
    box.setTextFormat(Qt.TextFormat.PlainText)             # a title is shown as it was typed
    box.setText(text)
    box.setInformativeText(more)
    buttons = {word: box.addButton(word, role) for word, role in (
        (REPLACE, QMessageBox.ButtonRole.DestructiveRole), (KEEP_BOTH, QMessageBox.ButtonRole.AcceptRole),
        (CANCEL, QMessageBox.ButtonRole.RejectRole))}
    box.setDefaultButton(buttons[KEEP_BOTH])
    box.setEscapeButton(buttons[CANCEL])
    box.exec()
    pressed = box.clickedButton()
    chosen = next((w for w, b in buttons.items() if pressed is not None and b.text() == pressed.text()), CANCEL)
    box.deleteLater()
    return chosen


# ── The deed ───────────────────────────────────────────────────────────

def put_chapter_back(me: Any, d: Any, parent: Any) -> str:
    """``d`` is in its manuscript again: what to say. "" when the writer said
    no, or it could not be, which has been told."""
    from src.ui import chapter_order
    project, page = me.project, me.current_chapter_editor
    if page is not None:                                   # what is typed, before the list is made again
        page.save_to_model()
    me._sync_active_draft_out()
    into = store.home_of(project, d)
    if d.draft and me._active_draft is into:
        into = me.manuscript                               # the page's own list of the draft's chapters
    on_screen, shown = into is me.manuscript, me._current_chapter_id
    there, answer = store.in_the_way(d, into.chapters), ""
    if there is not None:
        answer = ask(parent, project, d, there, into.chapters)
        if answer not in (REPLACE, KEEP_BOTH):
            return ""

    def follow() -> None:
        """The lists show what the manuscript has now."""
        me._sync_active_draft_out()
        if on_screen:
            open_ = me.current_chapter_editor
            if open_ is not None and not any(c is open_.chapter for c in me.manuscript.chapters):
                me.chapter_list.blockSignals(True)         # its page goes with it, as when it is deleted
                me._clear_editor()
                me._current_chapter_id = me.current_chapter_editor = None
                me.chapter_list.blockSignals(False)
            chapter_order._list_again(me, me._current_chapter_id)
            me._update_total_word_count()
        elif getattr(me, "manuscript_tree", None) is not None:
            me.manuscript_tree.schedule()

    def save() -> Any:
        follow()
        me.content_changed.emit()
        return chapter_order.save(me)

    new = refused = None
    try:
        new = store.put_back(project, d, into, save, {REPLACE: store.REPLACE, KEEP_BOTH: store.KEEP_BOTH}.get(
            answer, ""))
    except folder_moves.Refused as e:
        refused = e
    follow()
    if on_screen and shown and me.current_chapter_editor is None:       # the page that was replaced
        ids = [c.id for c in me.manuscript.chapters]
        again = shown if refused is not None and shown in ids else new.id if new is not None else None
        if again in ids:
            me.chapter_list.setCurrentRow(ids.index(again))
    if refused is not None:
        what = (NOT_SAVED if refused.unsaved else NOT_BACK) if refused.back else (
            chapter_order.STANDS if refused.unsaved else PART_WAY)
        tell(parent, _say(project, d, what)
             + f"\n\nThe {'save' if refused.unsaved else 'disk'} said: {refused.why}")
        return ""
    if there is not None and answer == REPLACE:
        me.memory_manager.cache.remove(there.id)
    where = from_where(project, d)
    return _say(project, d, f"{{0}} is back in {{1}}, as Chapter {new.number}.").replace(
        "{0}", f"“{new.title}”").replace("{1}", where if d.scope or d.draft else _say(project, d, "the manuscript"))


#: What puts each kind of thing back: (the Write screen, the row, the window) → what to say.
WAYS: Dict[str, Callable[[Any, Any, Any], str]] = {
    store.CHAPTER: put_chapter_back, store.DRAFT: dropped_things.put_draft_back,
    store.SUBPROJECT: dropped_things.put_subproject_back}


# ── The window ─────────────────────────────────────────────────────────

class DeletedWindow(QDialog):
    """What was deleted, the newest first, and one button."""

    def __init__(self, me: Any, parent: Any = None):
        super().__init__(parent)
        self.me, self.things = me, []
        project = me.project
        self.setWindowTitle(TITLE)
        box = QVBoxLayout(self)
        self.head = self._label(pk.say(project, HEAD))
        box.addWidget(self.head)
        self.rows = QListWidget()
        self.rows.setAccessibleName("What was deleted")
        ui_kit.wrap_items(self.rows)
        self.rows.setMinimumHeight(120)
        self.rows.currentRowChanged.connect(self._chosen)
        box.addWidget(self.rows, 1)
        self.empty = ui_kit.empty_state(pk.say(project, EMPTY))
        box.addWidget(self.empty, 1)
        self.note = self._label("")
        box.addWidget(self.note)
        foot = QHBoxLayout()
        foot.addStretch()
        close = QPushButton("Close")
        close.setAutoDefault(False)
        close.clicked.connect(self.reject)
        foot.addWidget(close)
        self.put_button = ui_kit.main_button("Put Back")
        self.put_button.setAutoDefault(False)
        self.put_button.clicked.connect(self._put_back)
        foot.addWidget(self.put_button)
        box.addLayout(foot)
        ui_kit.fit_to_screen(self, 640, 460)
        self.fill()

    def _label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        return label

    def fill(self) -> None:
        """Read again from the project's folder."""
        self.things = store.listing(self.me.project)
        self.rows.blockSignals(True)
        self.rows.clear()
        for d in self.things:
            self.rows.addItem(row_words(self.me.project, d))
        self.rows.blockSignals(False)
        self.head.setVisible(bool(self.things))
        self.rows.setVisible(bool(self.things))
        self.empty.setVisible(not self.things)
        self.put_button.setVisible(bool(self.things))
        self._chosen(self.rows.currentRow())

    def _chosen(self, row: int) -> None:
        d = self.things[row] if 0 <= row < len(self.things) else None
        self.put_button.setEnabled(d is not None and not why_not(self.me.project, d))
        self.note.setText(about(self.me.project, d) if d is not None else "")
        self.note.setVisible(bool(self.note.text()))

    def _put_back(self) -> None:
        d = self.things[self.rows.currentRow()]
        said = WAYS[d.what](self.me, d, self)
        self.fill()
        if said:
            self.rows.setCurrentRow(-1)
            self.note.setText(said)
            self.note.setVisible(True)
