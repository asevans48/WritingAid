"""A paper's starting set (piece Z.11b).

A paper is a subproject and its sections are its parts. When the writer
makes a new subproject of the kind Academic writing, the box offers one
more chooser, **Start with:** No sections · Research paper · Literature
review · Essay (``part_forms.SETS``). Choosing one makes the empty
sections, named for their forms and with their forms set (Z.1's
``part_forms.set_form``), the way ＋ a part adds one today: a ``Chapter``
at the end of the manuscript's list. Undo of the new subproject (the
list's own, D.14) takes its sections with it.

For a project's main paper, its right-click in the list gains **Start
from a set of sections ▸**: the same sets, added after any sections that
are there, and it asks first when there are some.

Nothing here for any other kind: the chooser is hidden and the entry is
not made. What is stored is what Z.1 stores (a form for each section, in
``<project>.kind.json``), and only when a set is chosen.
"""

from __future__ import annotations

import uuid
from typing import Any, List, Optional, Tuple

from src.data import part_forms
from src.models import project_kind as pk

START_WITH = "Start with:"
MENU = "Start from a set of sections"
ACADEMIC = part_forms.ACADEMIC


def _words(project: Any, plural: bool = True) -> str:
    """The writer's word for a paper's part ("sections", or "chapters" for
    a thesis whose writer renamed it)."""
    try:
        one, many = pk.words_for(project, "chapter", ACADEMIC)
    except Exception:
        one, many = "Section", "Sections"
    w = many if plural else one
    return w[:1].lower() + w[1:] if not w.split(" ", 1)[0].isupper() else w


def choices(project: Any) -> List[Tuple[Optional[str], str, str]]:
    """(key, label, about) for the chooser: No sections first, then each set."""
    out: List[Tuple[Optional[str], str, str]] = [
        (None, f"No {_words(project)}", "An empty paper; add its parts yourself.")]
    for s in part_forms.SETS.values():
        out.append((s.key, s.label, s.about))
    return out


def menu_label(project: Any) -> str:
    return f"Start from a set of {_words(project)}"


def titles(key: str) -> List[Tuple[str, str]]:
    """(title, form key) for each section a set makes, in order."""
    s = part_forms.SETS.get(key)
    if s is None:
        return []
    out = []
    for fk in s.forms:
        form = part_forms.FORMS.get(fk)
        if form is not None:
            out.append((form.label, fk))
    return out


def make(project: Any, manuscript: Any, key: str) -> List[Any]:
    """Add a set's sections to ``manuscript`` (after any there) and set
    their forms. Returns the new parts; [] for an unknown set. The forms
    are written only for a saved project (Z.1's file beside it)."""
    made = []
    if project is None or manuscript is None:
        return made
    from src.models.project import Chapter
    for title, _fk in titles(key):
        n = len(manuscript.chapters) + 1
        ch = Chapter(id=str(uuid.uuid4()), number=n, title=title,
                     folder_root=getattr(manuscript, "folder_root", None))
        manuscript.chapters.append(ch)
        made.append(ch)
    for ch, (_t, fk) in zip(made, titles(key)):
        try:
            part_forms.set_form(project, ch.id, fk)
        except Exception as e:                   # a part is never lost for its form
            print(f"[paper sets] form not set: {e}")
    return made


# ── The new-subproject box ───────────────────────────────────────────

def add_chooser(box: Any) -> None:
    """One call line in ``NameAndKind``: **Start with:** under the kind,
    shown only while the kind chosen is Academic writing."""
    from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QWidget
    project = getattr(box, "_project", None)
    host = QWidget(box)
    row = QHBoxLayout(host)
    row.setContentsMargins(0, 0, 0, 0)
    row.addWidget(QLabel(START_WITH))
    combo = QComboBox()
    for key, label, about in choices(project):
        combo.addItem(label, key)
        combo.setItemData(combo.count() - 1, about, 3)     # Qt.ItemDataRole.ToolTipRole
    combo.setToolTip("Makes the paper's empty sections, each with its form set. "
                     "Nothing else is added.")
    row.addWidget(combo, 1)
    box.set_combo = combo
    box.set_row = host
    lay = box.layout()
    at = lay.indexOf(box.unsaved_note)
    lay.insertWidget(at if at >= 0 else 1, host)

    def follow(_i: int = 0) -> None:
        try:
            host.setVisible(box.kind() == ACADEMIC)
        except Exception as e:                   # never escape a slot
            print(f"[paper sets] {e}")
    box.kind_combo.currentIndexChanged.connect(follow)
    follow()


def chosen(box: Any) -> Optional[str]:
    """The set chosen in the box, or None (No sections, or another kind)."""
    combo = getattr(box, "set_combo", None)
    if combo is None or box.kind() != ACADEMIC:
        return None
    return combo.currentData()


def after_new(me: Any, sp: Any, key: Optional[str]) -> List[Any]:
    """The new subproject ``sp`` was made with ``key`` chosen: its sections."""
    if not key or sp is None:
        return []
    project = getattr(me, "project", None)
    if pk.kind_of(project, sp.id) != ACADEMIC:
        return []
    made = make(project, sp.manuscript, key)
    if made:
        _status(me, f"{len(made)} {_words(project, len(made) != 1)} made, each with its form.")
    return made


# ── A main paper's right-click ───────────────────────────────────────

def add_to_manuscript_menu(tree: Any, menu: Any, scope: Optional[str], actions: dict) -> None:
    """One call line in ``ManuscriptTree._manuscript_menu``: Start from a
    set of sections ▸, for a project's main paper only."""
    me = getattr(tree, "me", None)
    project = getattr(me, "project", None)
    if scope is not None or project is None:
        return
    try:
        if pk.kind_of(project, None) != ACADEMIC:
            return
    except Exception:
        return
    sub = menu.addMenu(menu_label(project))
    sub.setToolTipsVisible(True)
    for key, label, about in choices(project)[1:]:
        a = sub.addAction(label)
        a.setToolTip(about)
        a.triggered.connect(lambda _=False, k=key: _safe(start_main, me, k))


def _safe(fn, *args):
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[paper sets] {e}")
        return None


def ask_first(me: Any, n: int) -> bool:
    """True to go on: the main paper has ``n`` sections already."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None:
        return False
    project = getattr(me, "project", None)
    word = _words(project, n != 1)
    answer = QMessageBox.question(
        me, menu_label(project),
        f"The main paper has {n} {word}. The set's {_words(project)} are added after "
        f"them; yours stay as they are. Add them?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No)
    return answer == QMessageBox.StandardButton.Yes


def start_main(me: Any, key: str, ask=None) -> List[Any]:
    """Add a set to the main paper, after any sections there (asked first)."""
    project = getattr(me, "project", None)
    if project is None:
        return []
    open_main = getattr(project, "active_subproject_id", None) is None
    ms = getattr(me, "manuscript", None) if open_main else None
    ms = ms or project.get_main_manuscript()
    if ms.chapters and not (ask or ask_first)(me, len(ms.chapters)):
        return []
    if open_main:
        flush = getattr(me, "_flush_current_chapter", None)
        if flush is not None:
            flush()
    made = make(project, ms, key)
    if not made:
        return []
    if open_main and hasattr(me, "_rebuild_chapter_list"):
        me._rebuild_chapter_list()
    tree = getattr(me, "manuscript_tree", None)
    if tree is not None:
        tree.rebuild()
    sig = getattr(me, "content_changed", None)
    if sig is not None:
        sig.emit()
    _status(me, f"{len(made)} {_words(project, len(made) != 1)} added to the main paper, "
                "each with its form.")
    return made


def _status(me: Any, text: str) -> None:
    try:
        w = me.window()
        bar = w.statusBar() if hasattr(w, "statusBar") else None
        if bar is not None:
            bar.showMessage(text, 6000)
    except Exception:
        pass


__all__ = ["START_WITH", "choices", "titles", "make", "add_chooser", "chosen", "after_new",
           "add_to_manuscript_menu", "start_main", "menu_label"]
