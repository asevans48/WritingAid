"""Add a project as a subproject: the preview, the add and its Undo (piece
J.12; subprojects.md, *Add a project as a subproject*).

Reached from **File ▸ Add a Project as a Subproject…** and the project
title's right-click (**Add a project as a subproject…**). The work is in
``src/data/project_add.py``; this module asks, shows and tells:

1. an unsaved project is told to save first; the other project is picked
   and read from a scratch copy (refused in a sentence: the open project,
   a file that cannot be read, a newer app's);
2. a project of that file name added before asks first ("Harbour Light was
   added on 20 December. Add it again as new subprojects?");
3. the preview (``PreviewDialog``): what would be made, a tick beside each
   to leave it out, the names editable, what is not brought, one coloured
   **Add** and Cancel. Cancel changes nothing. When the other project has
   characters or world entries, the coloured button reads **Next** and a
   second page, **People and world** (J.13, ``WorldPage``), offers each one
   with a tick, and for a name this project already has, Keep mine · Keep
   both · Fill in what mine lacks (one at a time, or for all at once);
   **Back** returns to the first page;
4. the add, then the first new subproject opened and the status bar saying
   "Added “Harbour Light” as 3 subprojects" with **Undo**. Undo is also on
   the title's right-click until the writer next saves (``forget``, from
   ``manuscript_tree.forget_last``), and takes the add away only while
   nothing in it has changed since; otherwise it keeps it and says why.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout,
                             QLabel, QLineEdit, QMenu, QMessageBox, QPushButton, QSizePolicy,
                             QStackedWidget, QVBoxLayout, QWidget)

from src.data import project_add as pa
from src.data import project_add_world as paw

TITLE = "Add a project as a subproject"
FILE_ENTRY = "Add a Project as a Subproject…"
TITLE_ENTRY = "Add a project as a subproject…"
TIP = ("Copy another project's writing, plans and plot into this one as new subprojects. "
       "A preview comes first, and the other project's file is never changed.")
UNSAVED = ("Save this project first: an added project is copied into its folder, so it needs "
           "one.")
OPEN_FILTER = "Writer Project Files (*.writerproj);;All Files (*)"


# ── Small ways out, so a test can answer them ──────────────────────────

def pick_file(parent: Any) -> str:
    path, _ = QFileDialog.getOpenFileName(parent, TITLE, "", OPEN_FILTER)
    return path or ""


def tell(parent: Any, text: str) -> None:
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return
    QMessageBox.information(parent, TITLE, text)


def ask_again(parent: Any, text: str) -> bool:
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return False
    reply = QMessageBox.question(parent, TITLE, text,
                                 QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                 QMessageBox.StandardButton.No)
    return reply == QMessageBox.StandardButton.Yes


def run_dialog(dlg: "PreviewDialog") -> bool:
    return dlg.exec() == QDialog.DialogCode.Accepted


# ── Menus ──────────────────────────────────────────────────────────────

def add_to_file_menu(mw: Any, menu: Any) -> Any:
    """The call line in ``MainWindow._create_menu_bar``, after Save Project As…"""
    from PyQt6.QtGui import QAction
    act = QAction(FILE_ENTRY, mw)
    act.setToolTip(TIP)
    act.triggered.connect(lambda _=False: _safe(start, getattr(mw, "manuscript_editor", None)))
    menu.addAction(act)
    mw._project_add_action = act
    return act


def add_to_title_menu(me: Any, menu: QMenu, actions: Dict[Any, Any]) -> None:
    """The project title's right-click: Add a project as a subproject…, and
    Undo adding … while it can be undone."""
    project = getattr(me, "project", None)
    if project is None or not hasattr(project, "subprojects"):
        return
    menu.setToolTipsVisible(True)
    a = menu.addAction(TITLE_ENTRY)
    a.setToolTip(TIP)
    if not (getattr(project, "project_path", "") or ""):
        a.setEnabled(False)
        a.setToolTip(UNSAVED)
    actions[a] = lambda: _safe(start, me)
    last = _last(me)
    if last is not None:
        u = menu.addAction(f"Undo adding “{last['added'].name}”")
        u.setToolTip("Take the added subprojects away again, if nothing in them has changed "
                     "(until you next save the project)")
        actions[u] = lambda: _safe(run_undo, me)


def _safe(fn, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot
        print(f"[project add] {e}")
        return None


# ── The preview ────────────────────────────────────────────────────────

def _n(count: int, one: str, many: str = "") -> str:
    return f"{count:,} {one if count == 1 else (many or one + 's')}"


def _word(source: Any, scope: Optional[str], plural: bool) -> str:
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(source, scope):
            return pk.word(source, "chapter", plural)
    except Exception:
        return "parts" if plural else "part"


def part_lines(source: Any, part: pa.Part) -> List[str]:
    """One line for each of a subproject's parts: its title, words, plans,
    saved drafts and backups."""
    out = []
    for i, line in enumerate(part.parts, 1):
        plans = [w for w, on in (("outline", line.outline), ("notes", line.notes)) if on]
        if line.beats:
            plans.insert(1 if line.outline else 0, _n(line.beats, "beat"))
        bits = [f"{i}. {line.title}", _n(line.words, "word")]
        if plans:
            bits.append(", ".join(plans))
        bits.append(_n(line.revisions, "saved draft") + ", " + _n(line.backups, "backup"))
        out.append(" · ".join(bits))
    if not out:
        out.append(f"No {_word(source, part.scope, True)} yet.")
    return out


def plot_line(p: pa.Plan, part: pa.Part) -> str:
    holder = p.plot_holder()
    events, subplots, promises = part.plot_counts
    counts = (f"{_n(events, 'event')}, {_n(subplots, 'subplot')}, "
              f"{_n(promises, 'promise')}")
    if part.plot == "own" or part is holder:
        return f"Plot: its own ({counts})."
    if holder is not None:
        return (f"Plot: brings in the whole of “{holder.name}”'s plot, which it shared, so it "
                "shows what it showed.")
    return "Plot: it shared a plot that is left out, so it starts with an empty plot."


def summary_line(p: pa.Plan) -> str:
    kept = p.kept()
    what = _n(len(kept), "subproject")
    group = f", under a new group “{p.project_name}”" if p.grouped() else ""
    return (f"“{p.project_name}” will be copied into this project as {what}{group}. Its own "
            "file and folder are not changed. Untick one to leave it out; the names can be "
            "changed.")


class PreviewDialog(QDialog):
    """What would be made, before anything is: each subproject with its kind,
    parts, plans and plot, what is not brought, a tick to leave one out and
    its name. Add makes it; Cancel makes nothing."""

    def __init__(self, parent: Any, plan: pa.Plan):
        super().__init__(parent)
        self.plan = plan
        self.setWindowTitle(TITLE)
        from src.ui import subproject_words as sw
        from src.ui.ui_kit import DIALOG_MARGIN, GAP, card, main_button, section_header, \
            text_style
        from src.models import project_kind as pk
        sw.mark(self)                            # the other project's words stay its own
        outer = QVBoxLayout(self)
        outer.setContentsMargins(DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN)
        outer.setSpacing(GAP)
        self.pages = QStackedWidget()
        first = QWidget()
        lay = QVBoxLayout(first)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(GAP)
        self.pages.addWidget(first)
        self.about = QLabel()
        self.about.setWordWrap(True)
        lay.addWidget(self.about)
        self.ticks: List[QCheckBox] = []
        self.names: List[QLineEdit] = []
        self.plots: List[QLabel] = []
        lay.addWidget(section_header("What will be made"))
        for part in plan.parts:
            box = card()
            inner = box.layout()
            row = QHBoxLayout()
            tick = QCheckBox()
            tick.setChecked(part.keep)
            tick.setToolTip("Ticked: it is added. Untick to leave it out.")
            tick.setAccessibleName(f"Add {part.name}")
            row.addWidget(tick)
            name = QLineEdit(part.name)
            name.setToolTip("The new subproject's name (you can rename it later too)")
            row.addWidget(name, 1)
            kind = QLabel(pk.label(part.kind))
            kind.setStyleSheet(text_style("ink_faint"))
            kind.setToolTip(f"Its kind: {pk.label(part.kind)}")
            row.addWidget(kind)
            inner.addLayout(row)
            n = len(part.parts)
            words = sum(line.words for line in part.parts)
            head = [f"{n:,} {_word(plan.source, part.scope, n != 1)}", _n(words, "word")]
            if part.drafts:
                head.append(_n(part.drafts, "whole draft"))
            facts = QLabel(" · ".join(head))
            facts.setWordWrap(True)
            inner.addWidget(facts)
            plot = QLabel()
            plot.setWordWrap(True)
            plot.setStyleSheet(text_style("ink_faint"))
            inner.addWidget(plot)
            lines = QLabel("\n".join(part_lines(plan.source, part)))
            lines.setWordWrap(True)
            lines.setTextInteractionFlags(lines.textInteractionFlags())
            inner.addWidget(lines)
            for w in (facts, lines, kind):
                sw.mark(w)
            lay.addWidget(box)
            tick.toggled.connect(lambda _on: self.refresh())
            name.textChanged.connect(lambda _t: self.refresh())
            self.ticks.append(tick)
            self.names.append(name)
            self.plots.append(plot)
        self.people_line = QLabel(pa.people_and_world_line(plan))     # J.13
        self.people_line.setWordWrap(True)
        lay.addWidget(self.people_line)
        lay.addWidget(section_header("Not brought"))
        nb = QLabel("\n".join(f"· {line}" for line in pa.NOT_BROUGHT))
        nb.setWordWrap(True)
        nb.setStyleSheet(text_style("ink_faint"))
        lay.addWidget(nb)
        lay.addStretch(1)
        self.world_page: Optional[WorldPage] = None
        if plan.world is not None and plan.world.entries:            # J.13: People and world
            self.world_page = WorldPage(plan)
            self.pages.addWidget(self.world_page)
        outer.addWidget(self.pages)
        self.problem = QLabel()
        self.problem.setWordWrap(True)
        outer.addWidget(self.problem)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setToolTip("Cancel: nothing is added and nothing is changed")
        self.cancel_btn.clicked.connect(self.reject)
        self.cancel_btn.setAutoDefault(False)        # one coloured button: Add
        buttons.addWidget(self.cancel_btn)
        self.back_btn = QPushButton("Back")
        self.back_btn.setToolTip("Back: to what will be made")
        self.back_btn.clicked.connect(lambda: self.show_page(0))
        self.back_btn.setAutoDefault(False)
        buttons.addWidget(self.back_btn)
        self.add_btn = main_button("Add")
        self.add_btn.clicked.connect(self._main_clicked)
        self.add_btn.setAutoDefault(False)           # Enter in a name field adds nothing
        buttons.addWidget(self.add_btn)
        outer.addLayout(buttons)
        self.show_page(0)
        self.refresh()
        from src.ui.ui_kit import scroll_dialog
        self.area = scroll_dialog(self, 720, 640)

    def page(self) -> int:
        return self.pages.currentIndex()

    def show_page(self, index: int) -> None:
        """The first page (what will be made) or the second (People and
        world). Only the page showing sets the scrolled height."""
        index = index if self.world_page is not None else 0
        for i in range(self.pages.count()):
            self.pages.widget(i).setSizePolicy(
                QSizePolicy.Policy.Preferred,
                QSizePolicy.Policy.Preferred if i == index else QSizePolicy.Policy.Ignored)
        self.pages.setCurrentIndex(index)
        self.pages.adjustSize()
        last = index == self.pages.count() - 1
        self.back_btn.setVisible(index > 0)
        self.add_btn.setText("Add" if last else "Next")
        self.add_btn.setToolTip(
            "Add: copy what is ticked into this project" if last else
            "Next: choose the characters and world entries that come with it")
        area = getattr(self, "area", None)
        if area is not None:
            area.verticalScrollBar().setValue(0)

    def _main_clicked(self) -> None:
        if self.page() < self.pages.count() - 1:
            self.show_page(self.page() + 1)
        else:
            self.accept()

    def take(self) -> None:
        """The ticks and names into the plan."""
        for part, tick, name in zip(self.plan.parts, self.ticks, self.names):
            part.keep = tick.isChecked()
            part.name = name.text().strip()

    def refresh(self) -> None:
        self.take()
        self.about.setText(summary_line(self.plan))
        if getattr(self, "world_page", None) is not None:
            self.world_page.refresh()
        for part, label, name in zip(self.plan.parts, self.plots, self.names):
            label.setText(plot_line(self.plan, part) if part.keep else "Left out.")
            name.setEnabled(part.keep)
        why = pa.problem(self.plan)
        self.problem.setText(why)
        self.problem.setVisible(bool(why))
        self.add_btn.setEnabled(not why)


# ── People and world (J.13) ────────────────────────────────────────────

def group_title(plan: pa.Plan, group: str) -> str:
    """A group's heading in this project's words (People in a true story)."""
    if group != paw.CHARACTERS_GROUP:
        return group
    try:
        from src.ui import people_ui
        return people_ui.words(plan.target)["list"]
    except Exception:
        return group


def world_about(plan: pa.Plan) -> str:
    wp = plan.world
    n = len(wp.entries)
    out = f"Tick what comes with “{wp.source_name}” ({n:,} to choose from). "
    out += "Nothing of this project's is written over."
    clashes = len(wp.clashes())
    if clashes:
        out += (f" {clashes:,} {'has' if clashes == 1 else 'have'} a name this project already "
                "has: choose for each what happens.")
    return out


def fill_line(plan: pa.Plan, e: paw.Entry) -> str:
    if e.choice != paw.FILL:
        return ""
    fields = paw.fills_for(plan, e)
    if not fields:
        return "Nothing to fill: yours has something in every field it has."
    if e.kind in (paw.LEGACY, paw.CUSTOM):
        return f"Its text is added after yours, under “From {plan.world.source_name}”."
    return "Would fill: " + ", ".join(fields) + "."


def choice_box(e: paw.Entry) -> QComboBox:
    box = QComboBox()
    for key, words in e.choices():
        box.addItem(words, key)
        box.setItemData(box.count() - 1, paw.CHOICE_TIPS[key],
                        _tooltip_role())
    box.setCurrentIndex(max(0, box.findData(e.choice)))
    box.setToolTip(paw.CHOICE_TIPS.get(e.choice, ""))
    box.setAccessibleName(f"What happens to {e.name}")
    return box


def _tooltip_role():
    from PyQt6.QtCore import Qt
    return Qt.ItemDataRole.ToolTipRole


class WorldPage(QWidget):
    """The preview's second page: each character and world entry of the
    other project with a tick, and for a name this project has, both side
    by side and what happens."""

    def __init__(self, plan: pa.Plan):
        super().__init__()
        from src.ui import subproject_words as sw
        from src.ui.ui_kit import GAP, card, section_header, text_style
        self.plan = plan
        wp = plan.world
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(GAP)
        lay.addWidget(section_header("People and world"))
        self.about = QLabel(world_about(plan))
        self.about.setWordWrap(True)
        lay.addWidget(self.about)
        self.all_box: Optional[QComboBox] = None
        clashes = wp.clashes()
        if clashes:
            row = QHBoxLayout()
            label = QLabel(f"For all {len(clashes):,} with the same name:")
            label.setWordWrap(True)
            row.addWidget(label, 1)
            self.all_box = QComboBox()
            self.all_box.addItem("Choose…", "")
            for key, words in paw.CHOICES:
                self.all_box.addItem(words, key)
            self.all_box.setToolTip("Set every one with the same name at once; each can still "
                                    "be changed below")
            self.all_box.activated.connect(self._set_all)
            row.addWidget(self.all_box)
            lay.addLayout(row)
        self.secret = QLabel("A real person's secret stays behind: this project is not a true "
                             "story, so a model could read it here.")
        self.secret.setWordWrap(True)
        self.secret.setStyleSheet(text_style("ink_faint"))
        lay.addWidget(self.secret)
        if wp.sources_file or getattr(wp, "interviews_file", False):
            src_line = QLabel("The sources list is not brought: a person's linked source stays "
                              "behind." + (" So do the interviews brought in for its sources."
                                           if getattr(wp, "interviews_file", False) else ""))
            src_line.setWordWrap(True)
            src_line.setStyleSheet(text_style("ink_faint"))
            lay.addWidget(src_line)
        self.ticks: List[QCheckBox] = []
        self.boxes: Dict[int, QComboBox] = {}
        self.fill_labels: Dict[int, QLabel] = {}
        for group, entries in wp.groups():
            lay.addWidget(section_header(group_title(plan, group)))
            for e in entries:
                i = wp.entries.index(e)
                holder = card() if e.clash else QWidget()
                inner = holder.layout() if e.clash else QVBoxLayout(holder)
                if not e.clash:
                    inner.setContentsMargins(0, 0, 0, 0)
                    inner.setSpacing(2)
                row = QHBoxLayout()
                tick = QCheckBox()
                tick.setChecked(e.keep)
                tick.setToolTip("Ticked: it comes with the project. Untick to leave it out.")
                tick.setAccessibleName(f"Bring {e.name}")
                tick.toggled.connect(lambda on, e=e: self._ticked(e, on))
                row.addWidget(tick)
                name = QLabel(e.name)
                name.setWordWrap(True)
                row.addWidget(name, 1)
                inner.addLayout(row)
                if e.clash:
                    mine = QLabel(f"Yours: {e.mine_name} · {e.mine_line or 'No details yet'}")
                    theirs = QLabel(f"Theirs: {e.name} · {e.line}")
                    for w in (mine, theirs):
                        w.setWordWrap(True)
                        w.setStyleSheet(text_style("ink_faint"))
                        inner.addWidget(w)
                    box = choice_box(e)
                    box.currentIndexChanged.connect(
                        lambda _i, e=e, b=box: self._chose(e, b.currentData()))
                    inner.addWidget(box)
                    fill = QLabel()
                    fill.setWordWrap(True)
                    fill.setStyleSheet(text_style("ink_faint"))
                    inner.addWidget(fill)
                    self.boxes[i] = box
                    self.fill_labels[i] = fill
                else:
                    line = QLabel(e.line)
                    line.setWordWrap(True)
                    line.setStyleSheet(text_style("ink_faint"))
                    inner.addWidget(line)
                    sw.mark(line)
                sw.mark(name)
                lay.addWidget(holder)
                self.ticks.append(tick)
        self.refresh()

    def _ticked(self, e: paw.Entry, on: bool) -> None:
        e.keep = bool(on)
        self.refresh()

    def _chose(self, e: paw.Entry, choice: Any) -> None:
        if choice:
            e.choice = str(choice)
        self.refresh()

    def _set_all(self, _index: int = 0) -> None:
        choice = self.all_box.currentData() if self.all_box is not None else ""
        if not choice:
            return
        self.plan.world.set_all(choice)
        for i, box in self.boxes.items():
            e = self.plan.world.entries[i]
            box.blockSignals(True)
            box.setCurrentIndex(max(0, box.findData(e.choice)))
            box.blockSignals(False)
        self.refresh()

    def refresh(self) -> None:
        entries = self.plan.world.entries
        for i, box in self.boxes.items():
            e = entries[i]
            box.setEnabled(e.keep)
            box.setToolTip(paw.CHOICE_TIPS.get(e.choice, ""))
            label = self.fill_labels[i]
            text = fill_line(self.plan, e) if e.keep else "Left out."
            label.setText(text)
            label.setVisible(bool(text))
        self.secret.setVisible(paw.secret_stays(self.plan))


# ── Start ──────────────────────────────────────────────────────────────

def _window(me: Any) -> Any:
    try:
        win = me.window()
        return win if hasattr(win, "current_project") else None
    except Exception:
        return None


def start(me: Any, path: str = "") -> Optional[pa.Added]:
    """Pick, read, preview and add. Returns what was added (None when
    nothing was)."""
    project = getattr(me, "project", None) if me is not None else None
    if project is None:
        return None
    if not (getattr(project, "project_path", "") or ""):
        tell(me, UNSAVED)
        return None
    path = path or pick_file(me)
    if not path:
        return None
    try:
        source, scratch = pa.read(path, project)
    except pa.Refused as e:
        tell(me, str(e))
        return None
    try:
        before = pa.added_before(project, path)
        if before:
            name = (source.name or "").strip() or "That project"
            if not ask_again(me, f"{name} was added on {pa.record_line(before[-1])}. Add it "
                                 "again as new subprojects?"):
                return None
        plan = pa.plan(source, project, scratch)
        dlg = PreviewDialog(me, plan)
        if not run_dialog(dlg):
            return None
        dlg.take()
        return _add(me, plan)
    finally:
        pa.discard(scratch)


def gather_people_and_world(win: Any) -> None:
    """Characters and World as their screens hold them, into the project
    (J.13), so the add and its Undo see the writer's latest. The World
    screen does not show the older text sections; what the project holds
    of them is kept."""
    project = getattr(win, "current_project", None) if win is not None else None
    if project is None:
        return
    from src.ui import project_screens
    try:
        if project_screens.filled(win, project_screens.CHARACTERS):    # SP.12
            project.characters = win.characters_widget.get_data()
    except Exception as e:                       # noqa: BLE001 — a closed box: keep the project's
        print(f"[project add] characters: {e}")
    try:
        if project_screens.filled(win, project_screens.WORLD):
            wb = win.worldbuilding_widget.get_data()
            project.worldbuilding = paw.keep_unshown(wb, project.worldbuilding)
    except Exception as e:                       # noqa: BLE001
        print(f"[project add] world: {e}")


def reload_people_and_world(win: Any) -> None:
    """The Characters and World screens show the project's again."""
    project = getattr(win, "current_project", None) if win is not None else None
    if project is None:
        return
    for name, call in (("characters_widget", lambda w: w.load_data(project.characters)),
                       ("worldbuilding_widget", lambda w: w.load_data(project.worldbuilding)),
                       ("image_generator", lambda w: w.set_characters(project.characters)),
                       ("chat_widget", lambda w: w.set_characters(project.characters))):
        w = getattr(win, name, None)
        if w is None:
            continue
        try:
            call(w)
        except Exception as e:                   # noqa: BLE001
            print(f"[project add] {name}: {e}")
    win._rag_dirty = True


def _add(me: Any, plan: pa.Plan) -> Optional[pa.Added]:
    project = plan.target
    previous = project.active_subproject_id
    try:
        me._flush_current_chapter()
    except Exception as e:                       # noqa: BLE001
        print(f"[project add] flush: {e}")
    win = _window(me)
    gather_people_and_world(win)
    try:
        added = pa.apply(plan)
    except pa.AddFailed as e:
        tell(me, f"Nothing was added: {e}. The project is as it was.")
        return None
    if added.world is not None:
        reload_people_and_world(win)
    try:
        me.subprojects_changed.emit()
        me._refresh_subproject_tabs()
        me.switch_subproject(added.scopes[0])
        me._flush_current_chapter()
    except Exception as e:                       # noqa: BLE001 — added; the screens catch up
        print(f"[project add] after the add: {e}")
    for sid in added.scopes:                     # as it is now, opened
        added.prints[sid] = pa.fingerprint(project, sid)
    me._project_add_last = {"project": project, "added": added, "previous": previous}
    tree = getattr(me, "manuscript_tree", None)
    n = len(added.scopes)
    text = f"Added “{added.name}” as {n} subproject{'s' if n != 1 else ''}{paw.summary(added)}"
    if tree is not None:
        try:
            tree.rebuild()
            tree.announce(text, undo_fn=_undo_marked(me))
        except Exception as e:                   # noqa: BLE001
            print(f"[project add] status line: {e}")
    return added


# ── Undo ───────────────────────────────────────────────────────────────

def _last(me: Any) -> Optional[Dict[str, Any]]:
    last = getattr(me, "_project_add_last", None)
    if not last or last.get("project") is not getattr(me, "project", None):
        return None
    return last


def undo_available(me: Any) -> bool:
    return _last(me) is not None


def forget(me: Any) -> None:
    """The writer saved: the add is no longer offered for Undo."""
    if me is None or getattr(me, "_project_add_last", None) is None:
        return
    me._project_add_last = None
    tree = getattr(me, "manuscript_tree", None)
    fn = getattr(tree, "_undo_fn", None)
    if tree is not None and getattr(fn, "_project_add", False):
        tree._hide_notice()


def _undo_marked(me: Any):
    fn = lambda: run_undo(me)                    # noqa: E731
    fn._project_add = True
    return fn


def run_undo(me: Any) -> bool:
    """Take the last add away if nothing in it has changed since; say what
    happened on the status bar."""
    last = _last(me)
    if last is None:
        return False
    project, added = last["project"], last["added"]
    win = _window(me)
    try:
        me._flush_current_chapter()
    except Exception:                            # noqa: BLE001
        pass
    if win is not None:
        try:
            from src.ui import subproject_plot_ui
            subproject_plot_ui.read_back(win, only_if_changed=True)
        except Exception as e:                   # noqa: BLE001
            print(f"[project add] plot read back: {e}")
        if added.world is not None:
            gather_people_and_world(win)
    me._project_add_last = None
    tree = getattr(me, "manuscript_tree", None)
    changed = pa.changed_since(project, added)
    done = False
    if changed:
        said = (f"“{added.name}” was kept: it has changed since it was added "
                f"({'; '.join(changed)}).")
    else:
        if project.active_subproject_id in added.scopes:
            back = last.get("previous")
            me.switch_subproject(back if project.get_subproject(back) else None)
        done, said = pa.undo(project, added)
        if added.world is not None:
            reload_people_and_world(win)
        try:
            me.subprojects_changed.emit()
            me._refresh_subproject_tabs()
            me._refresh_draft_selector()
        except Exception as e:                   # noqa: BLE001
            print(f"[project add] after Undo: {e}")
    if tree is not None:
        try:
            tree.rebuild()
            tree.announce(said, undo=False)
        except Exception as e:                   # noqa: BLE001
            print(f"[project add] status line: {e}")
    return done
