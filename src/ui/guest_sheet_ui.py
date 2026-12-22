"""The guest sheet on screen (piece G.7), inside the package's view.

No new screen: "Guest sheet" is one more document in the Podcast or Video
package's list (``submission_package_view``). When it is shown, this part
takes the plain text box's place (the box stays, hidden, and still carries
the text to the store, so saving, Earlier versions and Export work as for
every other document):

* **Guests ▾**: a tick for each person on Story ▸ People (or Characters);
  ticking adds them, filled in from their page and the plan; unticking
  asks first when they have questions of the writer's, and the sheet is
  kept in Earlier versions.
* For each guest: their name (with their talk time when they speak in the
  script, G.6), the **Introduction** to read out, the **Questions** in
  order (tick when asked; drag, or right-click ▸ Move up / Move down, to
  move; double-click to change; follow-ups under each), and **Avoid**.
* **Insert into the script** puts the questions at the cursor in Write as
  ``HOST: …`` lines (follow-ups as notes), through the editor's own path:
  one edit, Ctrl+Z undoes it, nothing is replaced.

Copy and Insert are in More ▾ too.
"""

from __future__ import annotations

from typing import Any, List, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QHBoxLayout, QLabel, QMenu, QMessageBox,
    QPlainTextEdit, QPushButton, QSizePolicy, QToolButton, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)

from src.data import guest_sheet as gs
from src.data import submission_store as store
from src.ui import ui_kit
from src.ui.ui_kit import GAP

HINT = ("Tick a question when it is asked. Drag a question, or right-click it, to move it; "
        "double-click to change it.")
INSERT = "Insert into the script"
INSERT_TIP = ("Insert into the script: the questions go in at your cursor in Write as the "
              "host's lines (HOST: …), follow-ups as notes. Nothing is replaced; Ctrl+Z in "
              "Write takes them out.")


def is_shown(view: Any) -> bool:
    return gs.is_guest_doc(getattr(view, "kind", "") or "")


def _box(lines: int, widget: QPlainTextEdit) -> QPlainTextEdit:
    widget.setTabChangesFocus(True)
    h = widget.fontMetrics().lineSpacing()
    widget.setMinimumHeight(h * lines + 12)
    widget.setMaximumHeight(h * (lines + 3) + 12)
    widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
    return widget


def _label(text: str, style: str = "ink_soft", bold: bool = False) -> QLabel:
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setStyleSheet(ui_kit.text_style(style, bold=bold) if bold else ui_kit.text_style(style))
    return lab


class GuestBox(QWidget):
    """One guest: name, introduction, questions, avoid."""

    def __init__(self, part: "GuestSheetPart", guest: gs.Guest, talk: str = ""):
        super().__init__()
        self.part = part
        self.name = guest.name
        self.details = guest.details
        self.extra = list(guest.extra)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, GAP, 0, GAP)
        lay.setSpacing(GAP // 2 or 2)
        head = QLabel(guest.name)
        head.setWordWrap(True)
        head.setStyleSheet(ui_kit.text_style("ink", 13, bold=True))
        lay.addWidget(head)
        line = " · ".join(x for x in (guest.details, talk) if x)
        if line:
            lay.addWidget(_label(line, "ink_faint"))
        lay.addWidget(_label("Introduction, to read out"))
        self.intro = _box(2, QPlainTextEdit(guest.intro))
        self.intro.textChanged.connect(part.changed)
        lay.addWidget(self.intro)

        lay.addWidget(_label("Questions"))
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(1)
        self.tree.setWordWrap(True)
        self.tree.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.tree.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked
                                  | QAbstractItemView.EditTrigger.EditKeyPressed)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._menu)
        rows = self.tree.fontMetrics().lineSpacing() + 6
        self.tree.setMinimumHeight(rows * 6)
        self.tree.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tree.setToolTip(HINT)
        for q in guest.questions:
            self._add(q)
        self.tree.expandAll()
        self.tree.itemChanged.connect(lambda *_: part.changed())
        from src.ui.kept import kept
        model, changed = self.tree.model(), kept(self.tree, lambda *_: part.changed())
        model.rowsInserted.connect(changed)
        model.rowsRemoved.connect(changed)
        lay.addWidget(self.tree, 1)
        lay.addWidget(_label(HINT, "ink_faint"))
        row = QHBoxLayout()
        add_q = QPushButton("＋ Question")
        add_q.setToolTip("Add a question at the end")
        add_q.clicked.connect(lambda: self.new_question())
        ui_kit.plain(add_q, size=12, pad="4px 10px")
        row.addWidget(add_q)
        add_f = QPushButton("＋ Follow-up")
        add_f.setToolTip("Add a follow-up under the chosen question")
        add_f.clicked.connect(lambda: self.new_follow())
        ui_kit.plain(add_f, size=12, pad="4px 10px")
        row.addWidget(add_f)
        row.addStretch(1)
        lay.addLayout(row)

        lay.addWidget(_label("Avoid, one per line"))
        self.avoid = _box(2, QPlainTextEdit("\n".join(guest.avoid)))
        self.avoid.textChanged.connect(part.changed)
        lay.addWidget(self.avoid)

    # ── the questions ──

    def _flags(self, top: bool) -> Qt.ItemFlag:
        f = (Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
             | Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsDragEnabled)
        if top:
            f |= Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsDropEnabled
        return f

    def _add(self, q: gs.Question, at: Optional[int] = None) -> QTreeWidgetItem:
        item = QTreeWidgetItem([q.text])
        item.setFlags(self._flags(True))
        item.setCheckState(0, Qt.CheckState.Checked if q.asked else Qt.CheckState.Unchecked)
        for f in q.follow:
            child = QTreeWidgetItem([f])
            child.setFlags(self._flags(False))
            item.addChild(child)
        if at is None:
            self.tree.addTopLevelItem(item)
        else:
            self.tree.insertTopLevelItem(at, item)
        return item

    def questions(self) -> List[gs.Question]:
        out = []
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            follow: List[str] = []

            def walk(node):
                for j in range(node.childCount()):
                    c = node.child(j)
                    if c.text(0).strip():
                        follow.append(c.text(0).strip())
                    walk(c)
            walk(item)
            if not item.text(0).strip() and not follow:
                continue
            out.append(gs.Question(item.text(0).strip(),
                                   item.checkState(0) == Qt.CheckState.Checked, follow))
        return out

    def guest(self) -> gs.Guest:
        avoid = [l.strip().lstrip("-•* ").strip() for l in self.avoid.toPlainText().split("\n")]
        return gs.Guest(self.name, self.details, " ".join(self.intro.toPlainText().split()),
                        self.questions(), [a for a in avoid if a], self.extra)

    def new_question(self, text: str = "New question") -> QTreeWidgetItem:
        item = self._add(gs.Question(text))
        self.tree.setCurrentItem(item)
        self.tree.editItem(item, 0)
        return item

    def new_follow(self, text: str = "Follow-up") -> Optional[QTreeWidgetItem]:
        item = self.tree.currentItem()
        if item is None:
            return None
        if item.parent() is not None:
            item = item.parent()
        child = QTreeWidgetItem([text])
        child.setFlags(self._flags(False))
        item.addChild(child)
        item.setExpanded(True)
        self.tree.setCurrentItem(child)
        self.tree.editItem(child, 0)
        return child

    def move(self, item: QTreeWidgetItem, step: int) -> bool:
        parent = item.parent()
        if parent is None:
            i = self.tree.indexOfTopLevelItem(item)
            j = i + step
            if not 0 <= j < self.tree.topLevelItemCount():
                return False
            was = item.isExpanded()
            self.tree.takeTopLevelItem(i)
            self.tree.insertTopLevelItem(j, item)
            item.setExpanded(was or item.childCount() > 0)
        else:
            i = parent.indexOfChild(item)
            j = i + step
            if not 0 <= j < parent.childCount():
                return False
            parent.takeChild(i)
            parent.insertChild(j, item)
        self.tree.setCurrentItem(item)
        return True

    def remove(self, item: QTreeWidgetItem) -> None:
        parent = item.parent()
        if parent is None:
            self.tree.takeTopLevelItem(self.tree.indexOfTopLevelItem(item))
        else:
            parent.takeChild(parent.indexOfChild(item))

    def _menu(self, pos) -> None:
        try:
            item = self.tree.itemAt(pos)
            menu = QMenu(self)
            if item is not None:
                menu.addAction("Move up", lambda: self.move(item, -1))
                menu.addAction("Move down", lambda: self.move(item, 1))
                menu.addAction("Add a follow-up", lambda: (self.tree.setCurrentItem(item),
                                                           self.new_follow()))
                menu.addAction("Change", lambda: self.tree.editItem(item, 0))
                menu.addSeparator()
                menu.addAction("Remove", lambda: self.remove(item))
            else:
                menu.addAction("＋ Question", lambda: self.new_question())
            menu.exec(self.tree.viewport().mapToGlobal(pos))
        except Exception as e:
            print(f"[guest sheet] menu: {e}")


class GuestSheetPart(QWidget):
    """The sheet's part of the package view."""

    SAVE_AFTER_MS = 300

    def __init__(self, view: Any):
        super().__init__()
        self.view = view
        self.boxes: List[GuestBox] = []
        self.preamble: List[str] = []
        self._loading = False
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.SAVE_AFTER_MS)
        self._timer.timeout.connect(self.push)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(GAP)
        row = QHBoxLayout()
        self.guests_btn = QToolButton()
        self.guests_btn.setText("Guests ▾")
        self.guests_btn.setToolTip("Guests: choose who is on, from People or "
                                   "Characters")
        self.guests_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        ui_kit.plain(self.guests_btn, size=12, pad="4px 10px")
        self.guests_menu = QMenu(self.guests_btn)
        self.guests_menu.aboutToShow.connect(self._fill_guests)
        self.guests_btn.setMenu(self.guests_menu)
        row.addWidget(self.guests_btn)
        self.insert_btn = QPushButton("Insert into script")
        self.insert_btn.setToolTip(INSERT_TIP)
        ui_kit.plain(self.insert_btn, size=12, pad="4px 10px")
        self.insert_btn.clicked.connect(lambda: insert_into_script(self.view))
        row.addWidget(self.insert_btn)
        row.addStretch(1)
        lay.addLayout(row)
        self.empty = _label("", "ink_faint")
        lay.addWidget(self.empty)
        self.area = QVBoxLayout()
        self.area.setSpacing(GAP)
        lay.addLayout(self.area, 1)

    # ── text in, text out ──

    def load(self, text: str) -> None:
        self._timer.stop()
        self._loading = True
        try:
            for b in self.boxes:
                self.area.removeWidget(b)
                b.deleteLater()
            self.boxes = []
            sheet = gs.parse(text)
            self.preamble = sheet.preamble
            project = self.view.project
            script = _script(project, self.view.scope)
            for g in sheet.guests:
                box = GuestBox(self, g, _talk(project, g.name, script))
                self.area.addWidget(box, 1)
                self.boxes.append(box)
            shown = [l for l in sheet.preamble if l.strip()]
            if not sheet.guests:
                shown = shown or [f"No guest chosen yet: choose them with Guests ▾, from "
                                  f"{gs.people_word(project)}."]
            self.empty.setText("\n".join(shown))
            self.empty.setVisible(bool(shown))
        finally:
            self._loading = False

    def sheet(self) -> gs.Sheet:
        return gs.Sheet([b.guest() for b in self.boxes], list(self.preamble))

    def text(self) -> str:
        return gs.format_sheet(self.sheet())

    def changed(self) -> None:
        if not self._loading:
            self._timer.start()

    def push(self) -> None:
        """The sheet into the view's (hidden) text box, which stores it."""
        self._timer.stop()
        if self._loading or not is_shown(self.view):
            return
        new = self.text()
        ed = self.view.editor
        if ed.toPlainText() != new:
            ed.setPlainText(new)             # its textChanged stores it, as typing would
            self.view.flush()

    # ── the guests ──

    def _fill_guests(self) -> None:
        self.guests_menu.clear()
        project = self.view.project
        everyone = gs.people(project) if project is not None else []
        on = set(gs._key(n) for n in self.sheet().names())
        if not everyone:
            a = self.guests_menu.addAction(f"No one in {gs.people_word(project)} yet")
            a.setEnabled(False)
            return
        for c in everyone:
            a = self.guests_menu.addAction(c.name)
            a.setCheckable(True)
            a.setChecked(gs._key(c.name) in on)
            cid = c.id
            a.triggered.connect(lambda checked, cid=cid: self.toggle(cid, checked))

    def toggle(self, cid: str, on: bool, ask=None) -> bool:
        project = self.view.project
        person = next((c for c in gs.people(project) if c.id == cid), None)
        if person is None:
            return False
        self.push()
        text = self.view.editor.toPlainText()
        if on:
            new = gs.add_guest(text, project, self.view.scope, person)
        else:
            g = gs.parse(text).guest(person.name)
            mine = [q for q in (g.questions if g else []) if not gs.is_placeholder(q.text)]
            if g is not None and mine and store.is_edited(
                    store.document(project, self.view.scope, self.view.kind)):
                ask = ask or _ask
                if not ask(self, f"Take {person.name} off the guest sheet? Their "
                                 f"{len(mine)} question(s) go too; the sheet as it is now is "
                                 "kept in More ▾ › Earlier versions."):
                    return False
            store.keep_version(project, self.view.scope, self.view.kind)
            new = gs.remove_guest(text, person.name)
        self.view.editor.setPlainText(new)
        self.view.flush()
        self.load(new)
        return True


def _ask(parent: Any, question: str) -> bool:
    if QApplication.instance() is None:
        return False
    return QMessageBox.question(parent, gs.LABEL, question,
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes


def _script(project: Any, scope: Optional[str]) -> str:
    if project is None:
        return ""
    try:
        from src.ai import media_package as mp
        return mp.part(project, scope).text
    except Exception:
        return ""


def _talk(project: Any, name: str, script: str) -> str:
    """"speaks for 0:27 (54% of the talk)" for a guest heard in the script."""
    try:
        label = gs.label_of(project, gs.person_named(project, name), script)
        if not label:
            return ""
        from src.data import talk_time as tt
        t = next((t for t in tt.talk(project, [script]) if t.label == label), None)
        return f"speaks for {t.time} ({t.percent}% of the talk)" if t and t.words else ""
    except Exception:
        return ""


# ── In the package view (call lines in submission_package_view) ──────────

def attach(view: Any, layout: QVBoxLayout) -> GuestSheetPart:
    """The part, next to the view's text box (hidden until the sheet is shown),
    and its two More ▾ entries."""
    part = GuestSheetPart(view)
    part.setVisible(False)
    layout.addWidget(part, 1)
    view.act_copy = view.menu.addAction("Copy the sheet", lambda: copy(view))
    view.act_insert = view.menu.addAction(INSERT, lambda: insert_into_script(view))
    view.act_copy.setVisible(False)
    view.act_insert.setVisible(False)
    return part


def show_for(view: Any) -> None:
    """The sheet's part in the text box's place (or back)."""
    on = is_shown(view)
    view.guest_part.setVisible(on)
    view.editor.setVisible(not on)
    view.act_copy.setVisible(on)
    view.act_insert.setVisible(on)


def loaded(view: Any) -> None:
    """The view loaded a document's text: show it as the sheet."""
    if is_shown(view):
        view.guest_part.load(view.editor.toPlainText())


def before_flush(view: Any) -> None:
    """Anything changed on the sheet reaches the text box before it is stored."""
    part = getattr(view, "guest_part", None)
    if part is not None and is_shown(view) and part._timer.isActive():
        part.push()


def label_buttons(view: Any, with_model: bool) -> None:
    view.act_template.setText("Fill in from their page and the plan (no model)")
    view.act_model.setText("Draft questions with the model")
    view.draft_btn.setText("✍ Draft questions" if with_model else "✍ Fill in")
    view.draft_btn.setToolTip(
        "Draft questions: ask your model for questions in your voice, from the guest's page "
        "and the plan only (never their notes, sources or the Avoid list). Your sheet is "
        "kept as an earlier version." if with_model else
        "Fill in: the guests, an introduction and questions from their page and the plan "
        "(no model). Your sheet is kept as an earlier version.")


def unlabel(view: Any) -> None:
    view.act_model.setText("Draft in my voice with the model")


def copy(view: Any) -> str:
    before_flush(view)
    text = view.editor.toPlainText()
    QApplication.clipboard().setText(text)
    view.status.setText("The guest sheet is on the clipboard.")
    return text


def insert_into_script(view: Any, main_window: Any = None) -> bool:
    """The questions into the part's script, at the cursor in Write (at the
    end when the part was not open), as one edit through the editor. Never
    replaces text. Says what happened on the package's status line."""
    try:
        return _insert(view, main_window)
    except Exception as e:
        print(f"[guest sheet] insert: {e}")
        view.status.setText(f"The questions were not put in ({e}); the script is unchanged.")
        return False


def _insert(view: Any, main_window: Any) -> bool:
    from src.models import project_kind as pk
    project = view.project
    before_flush(view)
    what = pk.word(project, "chapter") if project is not None else "part"
    cid = store.chapter_of(view.scope)
    if project is None or cid is None:
        view.status.setText(f"Choose one {what} in the list first: its questions go into its "
                            "script.")
        return False
    text = view.editor.toPlainText()
    if main_window is None:
        from src.ui.analysis_menu import main_window_of
        main_window = main_window_of(view)
    me = getattr(main_window, "manuscript_editor", None)
    if me is None:
        view.status.setText("Open Write first: the questions go in at its cursor.")
        return False
    ce = getattr(me, "current_chapter_editor", None)
    was_open = ce is not None and getattr(getattr(ce, "chapter", None), "id", None) == cid
    if not was_open:
        me.open_chapter(cid)
        QApplication.processEvents()
        ce = getattr(me, "current_chapter_editor", None)
    if ce is None or getattr(getattr(ce, "chapter", None), "id", None) != cid:
        view.status.setText(f"The {what} could not be opened in Write, so nothing was put in.")
        return False
    lines = gs.script_lines(project, text, ce.editor.toPlainText())
    if not lines:
        view.status.setText("No questions to put in yet (the [bracketed] ones are left out).")
        return False
    n = sum(1 for l in lines.split("\n") if l and not l.startswith("["))
    put_in(ce, lines, at_cursor=was_open)
    try:
        ce.content_changed.emit()
    except Exception:
        pass
    where = "at your cursor" if was_open else "at the end"
    view.status.setText(f"{n} question(s) put in “{getattr(ce.chapter, 'title', '')}” {where} "
                        "as the host's lines. Ctrl+Z in Write takes them out.")
    return True


def put_in(ce: Any, lines: str, at_cursor: bool = True) -> None:
    """``lines`` into the editor as one edit (the editor's own path, as a
    cue is put in), on lines of their own; any highlight is kept, the text
    going after it."""
    editor = ce.editor
    cur = QTextCursor(editor.textCursor())
    if at_cursor:
        pos = max(cur.position(), cur.anchor())
    else:
        end = QTextCursor(editor.document())
        end.movePosition(QTextCursor.MoveOperation.End)
        pos = end.position()
    cur.clearSelection()
    cur.setPosition(pos)
    block = cur.block().text()
    at = cur.positionInBlock()
    before, after = block[:at], block[at:]
    prev = cur.block().previous()
    if before.strip():
        lead = "\n\n"                         # after words on the line: a paragraph of its own
    elif not block.strip() and prev.isValid() and prev.text().strip():
        lead = "\n"                            # an empty line just under text: a blank line
    else:
        lead = ""
    trail = "\n\n" if after.strip() else ""
    cur.beginEditBlock()
    try:
        cur.insertText(lead + lines + trail)
    finally:
        cur.endEditBlock()
    editor.setTextCursor(cur)
