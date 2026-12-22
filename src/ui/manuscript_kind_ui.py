"""A kind for each manuscript, on screen (piece G.1).

The kind itself and the one lookup are in ``src/models/project_kind.py``
(``kind_of``, ``set_manuscript_kind``). This module puts it on screen:

* **The tree's manuscript right-click ▸ Kind ▸**: "Same as the project
  (Novel)" first, then the five kinds, the current one ticked. Choosing
  one says so on the status bar with **Undo**; the text is never touched.
  An unsaved project shows the entries greyed (the kind is kept in the
  file beside the project).
* **＋ New novella…**: its name box has the kind in a list beside the
  name, the project's kind chosen (``ask_name``, ``after_new``).
* **Switching manuscripts** redraws what a kind change redraws (the Prose
  Profile's ``kind_changed`` path), once, and only when the two
  manuscripts' kinds differ; a Novel project with no manuscript kinds
  never redraws anything new.

No new screen, button or setting.
"""

from __future__ import annotations

from typing import Any, Optional, Tuple

from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit, QMenu, QVBoxLayout,
)

from src.models import project_kind as pk
from src.ui import subproject_words as sw

KIND_MENU = "Kind"
SAME = "Same as the project ({})"
UNSAVED_TIP = ("Save the project first: a manuscript's own kind is kept in the file "
               "beside the project.")
MENU_TIP = ("What this manuscript is. Its words on screen, its checks, its length in "
            "minutes or words and its exports follow it; its text is never changed.")


# ── The tree's Kind ▸ ──────────────────────────────────────────────────

def add_kind_menu(tree: Any, menu: QMenu, scope: Optional[str]) -> QMenu:
    """Add Kind ▸ to a manuscript row's right-click (``ManuscriptTree.manuscript_menu``)."""
    project = tree.me.project
    sub = menu.addMenu(KIND_MENU)
    sub.menuAction().setData("kind")             # its own words: not relabelled
    sub.setToolTipsVisible(True)
    sub.menuAction().setToolTip(pk.say(project, MENU_TIP))
    group = QActionGroup(sub)
    group.setExclusive(True)
    saved = pk.can_have_own(project)
    own = pk.own_kind(project, scope)
    mine = own if own in pk.KINDS else None
    base = pk.kind_of(project, pk.PROJECT)
    entries = [("", SAME.format(pk.label(base)))] + [(k, sw.kind_label(project, scope, k)) for k in pk.ORDER]   # E.13: Novella, for one
    for i, (k, text) in enumerate(entries):
        act = QAction(text, sub)
        act.setData(k)                           # a stand-for entry: never relabelled
        act.setCheckable(True)
        act.setChecked((mine or "") == k)
        act.setEnabled(saved)
        act.setToolTip(UNSAVED_TIP if not saved else (
            "Use the project's kind (Prose Profile ▸ Kind)." if not k else pk.about(k)))
        act.triggered.connect(lambda _c=False, kk=k: choose(tree, scope, kk or None))
        group.addAction(act)
        sub.addAction(act)
        if i == 0:
            sub.addSeparator()
    if own and own not in pk.KINDS:             # from a newer app: kept, read as the project's
        note = sub.addAction(f"(“{own}” from a newer version: kept)")
        note.setData("note")
        note.setEnabled(False)
    return sub


def row_note(project: Any, scope: Optional[str]) -> str:
    """A manuscript row's tooltip line when it has a kind of its own ("")."""
    own = pk.own_kind(project, scope) if project is not None else None
    if own not in pk.KINDS:
        return ""
    return f"\n{sw.kind_label(project, scope, own)}: its own kind (right-click ▸ Kind to change it)"


def _name(project: Any, scope: Optional[str]) -> str:
    try:
        return project.scope_label(scope) or ""
    except Exception:
        return ""


def choose(tree: Any, scope: Optional[str], kind: Optional[str], undo: bool = True) -> bool:
    """Give manuscript ``scope`` the kind ``kind`` (None: the project's), then
    redraw: everything if it is the open one, else its rows in the tree."""
    me = tree.me
    project = me.project
    if project is None:
        return False
    before = pk.own_kind(project, scope)
    before = before if before in pk.KINDS else None
    open_kind = pk.kind_of(project)
    try:
        done = pk.set_manuscript_kind(project, scope, kind)
    except Exception as e:                       # never escape a slot
        print(f"[manuscript kind] not set: {e}")
        done = False
    if not done:
        tree.announce("The kind could not be saved (the file beside the project could not "
                      "be written). Nothing was changed.", undo=False)
        return False
    redraw_after(me, open_kind)
    if undo:
        shown = sw.kind_label(project, scope, pk.kind_of(project, scope))
        same = pk.own_kind(project, scope) is None
        text = (f"“{_name(project, scope)}” is now {_a(shown)}"
                + (" (the project's kind)" if same else "") + ". Its text is unchanged.")
        tree.announce(text, undo=True,
                      undo_fn=lambda: choose(tree, scope, before, undo=False))
    return True


def _a(label: str) -> str:
    return ("" if label == "Journalism" else ("an " if label[:1] in "AEIOU" else "a ")) + label


def redraw_after(me: Any, open_kind_before: str) -> None:
    """After a manuscript's kind changed: the full kind-change redraw when the
    open manuscript's kind changed, else the tree's rows."""
    project = me.project
    redraw = getattr(me, "_kind_redraw", None)
    if pk.kind_of(project) != open_kind_before and redraw is not None:
        redraw()
        return
    tree = getattr(me, "manuscript_tree", None)
    if tree is not None:
        tree.rebuild()
    if pk.kind_of(project) != open_kind_before:  # an editor on its own (no main window)
        try:
            from src.ui import kind_words
            kind_words._STATE["active"] = True
            kind_words.relabel(me)
        except Exception as e:
            print(f"[manuscript kind] words not redrawn: {e}")


# ── ＋ New subproject…: the kind, then the name (G.1, J.2) ─────────────

class NameAndKind(QDialog):
    """The new-subproject box (G.1; J.2): its kind first, then its name.
    The kind is the project's until changed; the name offered follows the
    kind ("Novella 2" for a Novel, "Podcast 1" for a podcast) until the
    writer types one of their own. One coloured button, **Create**."""

    def __init__(self, parent: Any, title: str, label: str, text: str, project: Any):
        super().__init__(parent)
        self._project = project
        self.setWindowTitle(title)
        lay = QVBoxLayout(self)
        prompt = QLabel(label)
        prompt.setWordWrap(True)
        lay.addWidget(prompt)
        row = QHBoxLayout()
        row.addWidget(QLabel(sw.KIND_LABEL))
        self.kind_combo = QComboBox()
        base = pk.kind_of(project, pk.PROJECT)
        for k in pk.ORDER:
            self.kind_combo.addItem(sw.NOVELLA if k == pk.NOVEL else pk.label(k), k)   # E.13
        self.kind_combo.setCurrentIndex(max(0, self.kind_combo.findData(base)))
        saved = pk.can_have_own(project)
        self.kind_combo.setEnabled(saved)
        self.kind_combo.setToolTip(
            "Its kind: the project's to start with. It can be changed later (right-click "
            "it in the list ▸ Kind)." if saved else sw.UNSAVED)
        sw.mark(self.kind_combo)
        row.addWidget(self.kind_combo, 1)
        lay.addLayout(row)
        self.unsaved_note = QLabel(sw.UNSAVED)
        self.unsaved_note.setWordWrap(True)
        sw.mark(self.unsaved_note)
        self.unsaved_note.setVisible(not saved)
        lay.addWidget(self.unsaved_note)
        self.name_edit = QLineEdit(text or "")
        # The name offered for the kind (a Novel's "Novella N" stays as given).
        self._offered = text or ""
        if (text or "") == sw.offered_name(project, pk.NOVEL) and base != pk.NOVEL:
            self._offered = sw.offered_name(project, base)
            self.name_edit.setText(self._offered)
        self.name_edit.selectAll()
        lay.addWidget(self.name_edit)
        self.kind_combo.currentIndexChanged.connect(self._kind_changed)
        from src.ui import paper_sets; paper_sets.add_chooser(self)   # Z.11b: Start with:, a paper only
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        self.create_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.create_button.setText(sw.CREATE)
        sw.mark(self.create_button)
        try:
            from src.ui.ui_kit import make_main
            make_main(self.create_button)
        except Exception as e:                   # the look never stops the box
            print(f"[manuscript kind] {e}")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.name_edit.setFocus()
        self.resize(420, self.sizeHint().height())

    def _kind_changed(self, _i: int = 0) -> None:
        """A name the writer typed is kept; the offered one follows the kind."""
        try:
            if self.name_edit.text().strip() != self._offered.strip():
                return
            self._offered = sw.offered_name(self._project, self.kind()) or self._offered
            self.name_edit.setText(self._offered)
            self.name_edit.selectAll()
        except Exception as e:                   # never escape a slot
            print(f"[manuscript kind] {e}")

    def kind(self) -> str:
        return self.kind_combo.currentData()


def ask_name(me: Any, title: str, label: str, text: str) -> Tuple[str, bool]:
    """Like ``QInputDialog.getText``, with the kind beside the name; the kind
    chosen is kept on ``me`` for ``after_new``."""
    me._new_novella_kind = None
    me._new_paper_set = None
    box = NameAndKind(me, title, label, text, me.project)
    ok = box.exec() == QDialog.DialogCode.Accepted
    if ok and box.kind() != pk.kind_of(me.project, pk.PROJECT):
        me._new_novella_kind = box.kind()
    if ok:
        from src.ui import paper_sets
        me._new_paper_set = paper_sets.chosen(box)   # Z.11b
    return box.name_edit.text(), ok


def after_new(me: Any, name: str) -> None:
    """The novella ``name`` was just made from ＋ New novella…: give it the
    kind chosen beside its name (none: the project's)."""
    kind, me._new_novella_kind = getattr(me, "_new_novella_kind", None), None
    start, me._new_paper_set = getattr(me, "_new_paper_set", None), None   # Z.11b
    project = me.project
    if project is None:
        return
    sp = next((s for s in project.subprojects if s.name == name), None)
    if sp is None:
        return
    if not kind:
        _start_set(me, sp, start)
        return
    if not pk.set_manuscript_kind(project, sp.id, kind):
        return
    _start_set(me, sp, start)
    tree = getattr(me, "manuscript_tree", None)
    made = getattr(tree, "_made_as", None) if getattr(tree, "_last_made", None) == sp.id else None
    if isinstance(made, dict):                   # given when made: Undo may still remove it
        made["own_kind"] = kind
    if project.active_subproject_id == sp.id:
        redraw = getattr(me, "_kind_redraw", None)
        if redraw is not None:
            redraw()


def _start_set(me: Any, sp: Any, start: Any) -> None:
    """Z.11b: a new paper's sections, when a starting set was chosen."""
    if start:
        try:
            from src.ui import paper_sets
            paper_sets.after_new(me, sp, start)
        except Exception as e:                   # the subproject is made either way
            print(f"[manuscript kind] sections not made: {e}")


# ── Switching manuscripts (one call line in ``MainWindow.__init__``) ───

def redraw(main_window: Any) -> None:
    """What a kind change in the Prose Profile redraws, for the open
    manuscript's kind: the Prose Profile's rows, then ``kind_changed``."""
    project = getattr(main_window, "current_project", None)
    ppw = getattr(main_window, "prose_profile_widget", None)
    try:
        if ppw is not None and project is not None:
            ppw.set_project(project)
            ppw.kind_changed.emit()
    except Exception as e:                       # a redraw never breaks a switch
        print(f"[manuscript kind] not redrawn: {e}")
    _remember(main_window)


def _remember(main_window: Any) -> None:
    project = getattr(main_window, "current_project", None)
    main_window._kind_seen = (project, pk.kind_of(project) if project is not None else None)


def _switched(main_window: Any) -> None:
    project = getattr(main_window, "current_project", None)
    seen = getattr(main_window, "_kind_seen", (None, None))
    if project is not None and seen[0] is project and seen[1] != pk.kind_of(project):
        redraw(main_window)
    else:
        _remember(main_window)


def install(main_window: Any) -> None:
    try:
        me = getattr(main_window, "manuscript_editor", None)
        main_window.project_changed.connect(lambda: _remember(main_window))
        ppw = getattr(main_window, "prose_profile_widget", None)
        if ppw is not None and hasattr(ppw, "kind_changed"):
            ppw.kind_changed.connect(lambda: _remember(main_window))
        if me is not None:
            me._kind_redraw = lambda: redraw(main_window)
            me.subproject_switched.connect(lambda: _switched(main_window))
    except Exception as e:
        print(f"[manuscript kind] not installed: {e}")
