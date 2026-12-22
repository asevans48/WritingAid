"""A reference's details on its page, and bringing references in and out
(piece Z.12).

* **▸ Details** on a source's page (Revise ▸ Attributions ▸ Sources, a
  paper's References): one shut section, shown only for a reference's kind
  (Article, Book, Book section, Report, Thesis, Web page), open by itself on
  a new reference. Authors and editors are typed one to a line, "Family,
  Given". Each detail is kept as it is typed (``references.set_details``);
  emptied, it is taken out of the file. While the source's name is empty,
  one is offered from its authors, year and title.
* More ▾ ▸ **Bring in references…** (a ``.bib`` or ``.ris`` file, which
  Zotero, EndNote and Mendeley write): a box lists what will be added, what
  is already here, and what could not be read, each with its line; **Add**
  adds the first list only, so a file brought in twice adds nothing.
* More ▾ ▸ **Write the references to a file…** (``.bib``): every reference,
  with what its file held that the app has no field for.

Call lines only in ``sources_view``. No model; nothing here reads the
notes or how to reach a source.
"""

from __future__ import annotations

from typing import Any, List, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QLabel,
                             QLineEdit, QPlainTextEdit, QVBoxLayout, QWidget)

from src.data import bib_files
from src.data import references as refs
from src.data import sources_store as store

TITLE = "Details"
BRING_IN = "Bring in references…"
WRITE_OUT = "Write the references to a file…"
FILTER_IN = "References (*.bib *.ris);;BibTeX (*.bib);;RIS (*.ris)"
WAIT_MS = 700


def _cite(project: Any, text: str) -> str:
    try:
        from src.ui import source_words
        return source_words.say(project, text)
    except Exception:
        return text


# ── ▸ Details on a source's page ───────────────────────────────────────

def attach(page: Any) -> None:
    """One call line in ``SourcePage.__init__``, after the form."""
    from src.ui.ui_kit import CollapsibleSection
    sec = CollapsibleSection(TITLE, "reference_details")
    sec.set_open(False)
    form = QFormLayout()
    form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
    edits = {}
    for key, label, hint in refs.SHOWN:
        if key in refs.PEOPLE:
            e = QPlainTextEdit()
            e.setPlaceholderText(hint)
            line = e.fontMetrics().lineSpacing()
            e.setMinimumHeight(line * 2 + 14)
            e.setMaximumHeight(line * 4 + 14)
        else:
            e = QLineEdit()
            e.setPlaceholderText(hint)
        edits[key] = e
        form.addRow(label, e)
    host = QWidget()
    host.setLayout(form)
    sec.body_layout.addWidget(host)
    lay = page.layout()
    at = lay.indexOf(page.private)
    lay.insertWidget(at if at >= 0 else lay.count(), sec)
    page.details_section, page.detail_edits = sec, edits
    page._details_loading = False
    timer = QTimer(page)
    timer.setSingleShot(True)
    timer.setInterval(WAIT_MS)
    page._people_timer = timer
    pending: List[str] = []
    page._people_pending = pending

    def save_people() -> None:
        for k in list(pending):
            _save(page, k)
        pending.clear()
    timer.timeout.connect(save_people)
    for key, e in edits.items():
        if key in refs.PEOPLE:
            def typed(k=key) -> None:
                if not page._details_loading:
                    if k not in pending:
                        pending.append(k)
                    timer.start()
            e.textChanged.connect(typed)
        else:
            e.editingFinished.connect(lambda k=key: _save(page, k))
    page.kind_combo.currentIndexChanged.connect(lambda _i: _show(page))


def flush(page: Any) -> None:
    """The authors or editors typed and not yet kept (the page is leaving)."""
    timer = getattr(page, "_people_timer", None)
    if timer is not None and timer.isActive():
        timer.stop()
        timer.timeout.emit()


def _value(page: Any, key: str) -> Any:
    e = page.detail_edits[key]
    if key in refs.PEOPLE:
        return refs.people(e.toPlainText())
    return e.text().strip()


def _save(page: Any, key: str) -> None:
    project, sid = getattr(page, "project", None), getattr(page, "sid", "")
    if page._details_loading or project is None or not sid or store.read_only(project):
        return
    try:
        if refs.set_details(project, sid, **{key: _value(page, key)}):
            _offer_name(page)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[references] not saved: {e}")


def _offer_name(page: Any) -> None:
    """While the name is empty, one from the authors, year and title; and
    while it is still the one offered here, it follows what is typed next
    (the year first gave "2025"; the authors then make it "Shaw 2025"). A
    name the writer typed is never changed."""
    now = page.name_edit.text().strip()
    if now and now != getattr(page, "_offered_name", None):
        return
    s = store.get(page.project, page.sid) or {}
    name = refs.offered_name(refs.details(s))
    if name and name != now:
        page.name_edit.setText(name)
        page._offered_name = name
        page.name_edit.editingFinished.emit()


def _show(page: Any) -> None:
    sec = getattr(page, "details_section", None)
    if sec is None:
        return
    kind = page.kind_combo.currentData() or "person"
    s = store.get(page.project, page.sid) if getattr(page, "project", None) is not None else None
    has = bool(refs.details(s)) if s else False
    sec.setVisible(kind in store.REFERENCE_TYPES or has)
    if kind in store.REFERENCE_TYPES and not has and not page.name_edit.text().strip():
        sec.set_open(True)                       # a new reference: open by itself


def load(page: Any) -> None:
    """One call line in ``SourcePage.load``: the details of the source shown."""
    if getattr(page, "details_section", None) is None:
        return
    flush(page)
    page._offered_name = None                    # another source: nothing offered on it yet
    s = store.get(page.project, page.sid) or {}
    d = refs.details(s)
    page._details_loading = True
    try:
        for key, e in page.detail_edits.items():
            if key in refs.PEOPLE:
                e.setPlainText(refs.people_text(d.get(key)))
            else:
                e.setText(str(d.get(key) or ""))
                e.setCursorPosition(0)
            e.setEnabled(not store.read_only(page.project))
    finally:
        page._details_loading = False
    if d or s.get("type") not in store.REFERENCE_TYPES or s.get("name"):
        page.details_section.set_open(False)     # shut, as the page starts
    _show(page)


# ── More ▾: in and out ────────────────────────────────────────────────

def add_entries(menu: Any, tab: Any) -> None:
    """One call line in ``SourcesPart``: the two entries of More ▾."""
    a = menu.addAction(BRING_IN)
    a.setToolTip("From a .bib or .ris file (Zotero, EndNote and Mendeley write both). "
                 "You see what will be added first; a reference already here is not "
                 "added again.")
    a.triggered.connect(lambda: _safe(bring_in, tab))
    w = menu.addAction(WRITE_OUT)
    w.setToolTip("Every reference as a .bib file, for Zotero or a journal's template. "
                 "How to reach a source, your notes and sources off the record are "
                 "not in it.")
    w.triggered.connect(lambda: _safe(write_out, tab))
    tab._write_refs_act = w
    menu.aboutToShow.connect(lambda: w.setEnabled(bool(_references(tab))))


def _safe(fn, *args):
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[references] {e}")
        return None


def _project(tab: Any) -> Any:
    get = getattr(tab, "_project", None)
    return get() if callable(get) else getattr(tab, "project", None)


def _references(tab: Any) -> List[dict]:
    project = _project(tab)
    if project is None:
        return []
    return [s for s in store.sources(project) if refs.is_reference(s)]


class BringInBox(QDialog):
    """What a file holds: to be added, already here, could not be read."""

    def __init__(self, parent: Any, project: Any, plan: bib_files.Plan, name: str):
        super().__init__(parent)
        self.setWindowTitle(_cite(project, "Bring in references"))
        lay = QVBoxLayout(self)
        head = QLabel(f"From “{name}”:")
        head.setWordWrap(True)
        lay.addWidget(head)
        self.text = QLabel(bib_files.plan_text(plan))
        self.text.setWordWrap(True)
        self.text.setTextFormat(Qt.TextFormat.PlainText)
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        from src.ui.ui_kit import scrollable
        lay.addWidget(scrollable(self.text), 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.add = buttons.addButton(f"Add {len(plan.to_add)}" if plan.to_add else "Add",
                                     QDialogButtonBox.ButtonRole.AcceptRole)
        self.add.setEnabled(bool(plan.to_add))
        try:
            from src.ui.ui_kit import make_main
            make_main(self.add)
        except Exception:
            pass
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.resize(500, 360)                    # fits 1024 × 600 and at 150% (683 × 400)


def bring_in(tab: Any, path: str = "", ask=None) -> int:
    """More ▾ ▸ Bring in references…: read, show the box, add the first
    list. Returns how many were added."""
    project = _project(tab)
    if project is None or store.read_only(project):
        return 0
    if not path:
        path, _ = QFileDialog.getOpenFileName(tab, BRING_IN, "", FILTER_IN)
    if not path:
        return 0
    plan = bib_files.plan_file(project, path)
    from pathlib import Path
    if ask is None:
        box = BringInBox(tab, project, plan, Path(path).name)
        ok = box.exec() == QDialog.DialogCode.Accepted
        box.deleteLater()
    else:
        ok = ask(plan)
    if not ok or not plan.to_add:
        return 0
    ids = refs.add_many(project, plan.to_add)
    refresh = getattr(tab, "refresh_sources", None)
    if ids and callable(refresh):
        refresh(keep=ids[0])
    return len(ids)


def write_out(tab: Any, path: str = "") -> bool:
    """More ▾ ▸ Write the references to a file… (``.bib``)."""
    project = _project(tab)
    rows = _references(tab)
    if project is None or not rows:
        return False
    asked = not path
    if not path:
        import re
        name = re.sub(r"[^\w -]+", "", getattr(project, "name", "") or "References").strip() \
            or "References"
        path, _ = QFileDialog.getSaveFileName(tab, WRITE_OUT, f"{name} references.bib",
                                              "BibTeX (*.bib)")
    if not path:
        return False
    from src.data import safe_store
    try:
        safe_store.write_text(path, bib_files.write_bib(rows))
        left = len(rows) - len(bib_files.written_out(rows))
        if left and asked:
            _say_left_out(tab, left)
        return True
    except Exception as e:
        print(f"[references] not written: {e}")
        return False


def left_out_words(n: int) -> str:
    """What the writer is told after writing the file: the count left out."""
    return (f"{n} reference{'s' if n != 1 else ''} marked off the record "
            f"{'were' if n != 1 else 'was'} left out of the file.")


def _say_left_out(tab: Any, n: int) -> None:
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from PyQt6 import sip
    if QApplication.instance() is None or tab is None or sip.isdeleted(tab):
        return
    QMessageBox.information(tab, WRITE_OUT.rstrip("…"), left_out_words(n))


__all__ = ["attach", "load", "flush", "add_entries", "bring_in", "write_out", "BringInBox",
           "left_out_words"]
