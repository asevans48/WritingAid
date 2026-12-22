"""Citations on screen (piece Z.13).

* **Insert ▾ ▸ 📎 Citation…** (a button on the ribbon's Insert page, so it
  is in Insert ▾ by itself), shown only in a paper (Academic writing). A
  small box: a field to find by, the references listed by their short
  ("Shaw, 2025") and title; Enter puts the mark at the cursor and links it
  to its reference with the link that exists today
  (``source_links_ui.link``). With words highlighted, the mark goes after
  them. The text change is one undo.
* **Right-click ▸ 🔗 Cite ▸ 📎 Citation…** does the same from the menu that
  is there.
* **The paper's style** beside Kind on Revise ▸ Prose Profile (an Academic
  project only): APA 7 · MLA 9 · Chicago author-date · IEEE, its tooltip
  what none of them covers (``citation_styles.NOT_COVERED``). Nothing is
  written until the writer chooses (``citations.choose``).

In the page a mark always reads author and year; the style is used when the
paper is exported or previewed (``citations.render``). Nothing here sends
anything to a model.
"""

from __future__ import annotations

from typing import Any, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel,
                             QLineEdit, QListWidget, QListWidgetItem, QToolButton, QVBoxLayout)

from src.data import citation_styles as cs
from src.data import citations

ACADEMIC = "academic"
BUTTON = "📎 Citation…"
TIP = ("Citation…: put a mark for one of your references at the cursor, as "
       "“(Shaw, 2025)”, linked to it. The paper's style writes it when you export.")
STYLE_LABEL = "Citation style"


def offered(project: Any) -> bool:
    """A paper's part is open (the kind's word for a source is Reference)."""
    if project is None:
        return False
    try:
        from src.models import project_kind as pk
        return pk.kind_of(project) == ACADEMIC
    except Exception:
        return False


def _project(ce: Any) -> Any:
    return getattr(ce, "project", None)


# ── The ribbon's Insert page ──────────────────────────────────────────

def add_to_insert(ce: Any, ribbon: Any) -> Optional[QToolButton]:
    """One call line in ``write_ribbon._build``: the button, hidden but in a
    paper (so Insert ▾ lists it only there)."""
    try:
        from src.ui import write_ribbon as wr
        from src.ui.ui_kit import plain
        btn = QToolButton()
        btn.setText(BUTTON)
        btn.setToolTip(TIP)
        btn.setAccessibleName("Citation")
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        plain(btn, 12, "3px 9px")
        btn.clicked.connect(lambda _=False: _safe(ask, ce))
        ribbon.add(wr.INSERT, btn)
        ce.citation_btn = btn

        def sync(_name: str = "") -> None:
            try:
                btn.setVisible(offered(_project(ce)))
            except Exception as e:               # never escape a slot
                print(f"[citations] {e}")
        ribbon.tab_shown.connect(sync)
        sync()
        return btn
    except Exception as e:                       # the ribbon is built either way
        print(f"[citations] not added: {e}")
        return None


def _safe(fn, *args):
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[citations] {e}")
        return None


# ── The box ────────────────────────────────────────────────────────────

class CitationBox(QDialog):
    """Find a reference; Enter takes the one chosen."""

    def __init__(self, parent: Any, refs: List[dict]):
        super().__init__(parent)
        self.setWindowTitle("Citation")
        self.refs = refs
        lay = QVBoxLayout(self)
        self.find = QLineEdit()
        self.find.setPlaceholderText("Find by author, year or title")
        lay.addWidget(self.find)
        self.list = QListWidget()
        lay.addWidget(self.list, 1)
        self.empty = QLabel("No references yet. Add one on Revise ▸ Attributions ▸ "
                            "References, or bring a .bib file in there (More ▾).")
        self.empty.setWordWrap(True)
        lay.addWidget(self.empty)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.ok = buttons.addButton("Cite", QDialogButtonBox.ButtonRole.AcceptRole)
        try:
            from src.ui.ui_kit import make_main
            make_main(self.ok)
        except Exception:
            pass
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.find.textChanged.connect(self._fill)
        self.find.returnPressed.connect(self._enter)
        self.list.itemDoubleClicked.connect(lambda _i: self.accept())
        self._fill()
        self.resize(460, 340)                    # fits 1024 × 600 and at 150% (683 × 400)

    def _fill(self, _text: str = "") -> None:
        from src.data import references as R
        shorts = R.short_all(self.refs)
        words = self.find.text().lower().split()
        self.list.clear()
        for r in self.refs:
            short = shorts.get(r["id"], "")
            line = f"{short} · {r.get('title') or r.get('name') or ''}"
            if all(w in line.lower() for w in words):
                item = QListWidgetItem(line)
                item.setData(Qt.ItemDataRole.UserRole, r["id"])
                self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)
        self.empty.setVisible(not self.refs)
        self.ok.setEnabled(self.list.count() > 0)

    def _enter(self) -> None:
        if self.list.count():
            self.accept()

    def chosen(self) -> str:
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else ""


def ask(ce: Any, cursor: Optional[QTextCursor] = None, pick=None) -> Optional[Any]:
    """Citation…: the box, then the mark at the cursor (after a highlight)."""
    project = _project(ce)
    if project is None or getattr(ce, "chapter", None) is None:
        return None
    refs = citations.references(project)
    cur = QTextCursor(cursor if cursor is not None else ce.editor.textCursor())
    if pick is None:
        box = CitationBox(ce, refs)
        ok = box.exec() == QDialog.DialogCode.Accepted
        sid = box.chosen() if ok else ""
        box.deleteLater()
    else:
        sid = pick(refs)
    if not sid:
        return None
    return insert(ce, sid, cur)


def insert(ce: Any, sid: str, cursor: Optional[QTextCursor] = None) -> Optional[Any]:
    """Put the mark for ``sid`` at the cursor (after a highlight) and link
    it. The text change is one undo; the link is the one that exists today."""
    from src.ui import source_links_ui
    project = _project(ce)
    refs = citations.references(project)
    ref = next((r for r in refs if r["id"] == sid), None)
    if ref is None:
        return None
    mark = citations.mark_for(ref, refs)
    editor = ce.editor
    cur = QTextCursor(cursor if cursor is not None else editor.textCursor())
    at = cur.selectionEnd() if cur.hasSelection() else cur.position()
    doc = editor.document()
    before = doc.characterAt(at - 1) if at > 0 else "\n"
    lead = "" if before in (" ", "\n", "\u2029", "(", "\t") else " "
    cur.beginEditBlock()
    cur.clearSelection()
    cur.setPosition(at)
    cur.insertText(lead + mark)
    cur.endEditBlock()
    start = at + len(lead)
    sel = QTextCursor(doc)
    sel.setPosition(start)
    sel.setPosition(start + len(mark), QTextCursor.MoveMode.KeepAnchor)
    link = source_links_ui.link(ce, sid, sel)
    after = QTextCursor(doc)
    after.setPosition(start + len(mark))
    editor.setTextCursor(after)
    return link


def add_to_menu(ce: Any, menu: Any, cursor: Optional[QTextCursor] = None) -> None:
    """One call line in ``source_links_ui.fill``: 📎 Citation… at the top of
    🔗 Cite ▸, in a paper only."""
    if not offered(_project(ce)):
        return
    act = menu.addAction(BUTTON)
    act.setToolTip(TIP)
    cur = QTextCursor(cursor if cursor is not None else ce.editor.textCursor())
    act.triggered.connect(lambda _=False, c=cur: _safe(ask, ce, c))
    menu.addSeparator()


# ── The style, on Prose Profile beside Kind ───────────────────────────

def style_tip() -> str:
    return ("The style a paper's citations and reference list are written in when it is "
            "exported or previewed. In the page a mark always reads author and year.\n"
            "None of the four covers: " + "; ".join(cs.NOT_COVERED) + ".")


def attach_style(row: Any) -> None:
    """One call line in ``KindRow.__init__``: the chooser, under Kind, for
    an Academic project only (hidden otherwise)."""
    line = QHBoxLayout()
    label = QLabel(STYLE_LABEL)
    label.setProperty("kind_words_skip", True)
    box = QComboBox()
    for key in cs.STYLES:
        box.addItem(cs.NAMES[key], key)
    box.setToolTip(style_tip())
    box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
    line.addWidget(label)
    line.addWidget(box)
    line.addStretch(1)
    lay = row.layout()
    at = lay.indexOf(row.about)
    lay.insertLayout(at if at >= 0 else lay.count(), line)
    row.style_label, row.style_box = label, box
    box.currentIndexChanged.connect(lambda _i, r=row: _safe(_style_chosen, r))
    load_style(row)


def _academic(project: Any) -> bool:
    if project is None:
        return False
    try:
        from src.models import project_kind as pk
        kinds = set(pk.manuscript_kinds(project).values()) | {pk.kind_of(project, pk.PROJECT),
                                                               pk.kind_of(project)}
        return ACADEMIC in kinds
    except Exception:
        return False


def load_style(row: Any) -> None:
    box = getattr(row, "style_box", None)
    if box is None:
        return
    project = getattr(row, "project", None)
    on = _academic(project)
    box.setVisible(on)
    row.style_label.setVisible(on)
    box.blockSignals(True)
    box.setCurrentIndex(max(0, box.findData(citations.chosen(project))))
    box.blockSignals(False)


def _style_chosen(row: Any) -> None:
    project = getattr(row, "project", None)
    if project is None or getattr(row, "_filling", False) or not _academic(project):
        return
    citations.choose(project, row.style_box.currentData())


__all__ = ["BUTTON", "offered", "add_to_insert", "CitationBox", "ask", "insert", "add_to_menu",
           "attach_style", "load_style"]
