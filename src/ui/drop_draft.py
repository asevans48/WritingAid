"""Draft ▾ ▸ Manuscript ▸ Drop this draft… and File ▸ Drafts ▸ Manage Drafts…:
what is asked, and what is done (LF.18, LF.23). Where each chapter's versions go
is ``src/models/draft_versions.py``'s to say; the window shows it before anything
is done. A draft is dropped only when the project could be saved without it.

Both ways in call :func:`ask_and_drop`: the question, and the pages the draft is
open on (:func:`leave`). :func:`_drop` is the deed: the drop, the save, and the
draft put back if that fails. The whole draft is kept, and File ▸ Put Back
Deleted… has it (LF.25). :func:`pick` is Manage Drafts' list. ``manuscript_editor.py`` and ``main_window.py`` have a call line only."""

from __future__ import annotations

from typing import Any, Callable, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFrame, QInputDialog,
                             QLabel, QMessageBox, QScrollArea, QVBoxLayout)

from src.models import draft_versions, folder_moves, own_files
from src.models.project_kind import say
from src.ui.kind_words import kid

GO = ("Each chapter's versions go to the chapter it was copied from, after the versions that "
      "are there. Nothing is written over.")
THE_REST = ("The versions of the others go to the chapter each was copied from, after the versions that "
            "are there. Nothing is written over.")
HOMELESS = ("These have no chapter to go to: each was added in the draft, or the app cannot find the "
            "one chapter it was copied from. Their versions are kept with the draft, as files in the “"
            + folder_moves.DELETED_DIR + "” folder inside the project's folder, and erased with it.")
NOWHERE = ("These have no chapter to go to, and the project has no folder yet to keep their versions "
           "in. Save the project first, or untick the box.")
WITH_IT = "Every chapter's words and versions go with the draft."
CAN = f"{own_files.PUT_BACK}, with its order, its Planner and its annotations."
CANNOT = ("The project has not been saved yet, so the draft cannot be brought back: its order, its Planner and its "
          "annotations go with it.")
SAFE = "The manuscript's own chapters and their versions stay as they are."
NOT_DROPPED = "The draft was not dropped: it is in the project, with everything in it."


class DropDraftDialog(QDialog):
    """Asks before a draft goes, and says where its versions go."""

    def __init__(self, project: Any, draft: Any, parent: Any = None):
        super().__init__(parent)
        self._project, self._homes = project, draft_versions.homes(project, draft)
        self._scope, self._folder = draft.subproject_id, draft_versions.project_dir(project)
        self.setWindowTitle("Drop Draft")
        self.setMinimumWidth(480)
        box = QVBoxLayout(self)
        head = self._label()
        head.setText(f"Drop the draft “{draft.name}”?")
        font = head.font()
        font.setBold(True)
        head.setFont(font)
        box.addWidget(head)
        n, revs = len(draft.chapters), sum(len(c.revisions) for c in draft.chapters)
        what = self._label()
        what.setText(say(project, f"It has {n} {'chapter' if n == 1 else 'chapters'}, with {revs} "
                         f"version{'' if revs == 1 else 's'} in all. {CAN if self._folder else CANNOT}"))
        box.addWidget(what)
        self.keep_box = QCheckBox(say(project, "Keep the versions of its chapters"))
        self.keep_box.setChecked(True)
        self.keep_box.setToolTip(say(project, "Each version kept says in its note which draft it came from. "
                                     "The words of a chapter as they are now are kept too."))
        box.addWidget(self.keep_box)
        self.where = self._label()
        self._area = QScrollArea()
        self._area.setWidgetResizable(True)
        self._area.setFrameShape(QFrame.Shape.NoFrame)
        self._area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._area.setMinimumHeight(180)
        self.where.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._area.setWidget(self.where)
        box.addWidget(self._area, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self._ok = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self._ok.setText("Drop Draft")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        box.addWidget(buttons)
        self.keep_box.toggled.connect(self._show)
        self._show()

    def _label(self) -> QLabel:
        label = QLabel()
        label.setTextFormat(Qt.TextFormat.PlainText)       # a title is shown as it was typed
        label.setWordWrap(True)
        return label

    def _show(self, *_: Any) -> None:
        homeless = [h for h in self._homes if h.to is None]
        self._ok.setEnabled(not (self.keep_box.isChecked() and homeless and self._folder is None))
        self.where.setText(self.words())

    def words(self) -> str:
        """Where the versions go, as the box stands."""
        if not self.keep_box.isChecked():
            return say(self._project, WITH_IT + " " + SAFE)
        going = [h for h in self._homes if h.to is not None]
        homeless = [h for h in self._homes if h.to is None]
        parts: List[str] = []
        if homeless:                                       # first: the list below it may be long
            parts.append(say(self._project, HOMELESS if self._folder else NOWHERE)
                         + "\n\n" + "\n".join(self._named("Chapter", h.chapter) for h in homeless))
        if going:
            parts.append(say(self._project, THE_REST if homeless else GO) + "\n\n" + "\n".join(self._line(h) for h in going))
        return "\n\n".join(parts) or say(self._project, "Its chapters have no words and no versions to keep.")

    def _named(self, word: str, chapter: Any) -> str:
        return f"{say(self._project, word)} {chapter.number} “{chapter.title}”"

    def _line(self, h: Any) -> str:
        line = f"{self._named('Chapter', h.chapter)} → {self._named('chapter', h.to)}"
        return line if h.scope == self._scope else f"{line} in “{self._project.scope_label(h.scope)}”"


def ask_and_drop(me: Any, draft: Any, window: Any = None) -> bool:
    """``draft`` is asked about and dropped. ``me`` is the Write screen: open
    there, the draft takes what is typed first and the page goes back to the
    manuscript; not open, the page is left as it is. ``window``: the main window,
    when it asks. False when the writer said no, or it could not be: then the
    draft is there, and open if it was."""
    asker = window or me
    project = window.current_project if window else me.project
    open_ = me._active_draft is draft
    if open_:                                              # what is typed, and the order on the screen
        if me.current_chapter_editor:
            me.current_chapter_editor.save_to_model()
        me._sync_active_draft_out()
    dlg = DropDraftDialog(project, draft, asker)
    try:
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return False
        keep = dlg.keep_box.isChecked()
    finally:
        dlg.deleteLater()
    settle = leave(me, asker, draft)
    done, why = _drop(project, draft, keep)
    settle(not why)
    if why:
        QMessageBox.warning(asker, "Drop Draft", f"{NOT_DROPPED}\n\nThe disk said: {why}")
        return False
    QMessageBox.information(asker, "Draft Dropped", _after(project, draft, done, keep))
    return True


def leave(me: Any, asker: Any, draft: Any) -> Callable[..., None]:
    """The pages ``draft`` is open on let go of it, with what is typed in it.
    Call what is returned with whether it went, and the draft that took its place."""
    pages, open_ = _beside(me, asker, draft), me._active_draft is draft
    if open_:
        me.switch_to_main_manuscript()                     # the page points at the draft
    typed = [page for page in pages if page.is_dirty()]
    for page in typed:
        page._flush_editor_to_chapter()

    def settle(went: bool, instead: Any = None) -> None:
        if went:
            for page in pages:
                page.refresh_drafts()                      # to the manuscript
        else:
            for page in typed:
                page._set_dirty(True)                      # still not saved
        me._refresh_draft_selector()
        if open_ and (instead is not None or not went):
            me.switch_to_draft(instead if went else draft)
    return settle


def _drop(project: Any, draft: Any, keep: bool) -> Tuple[Any, str]:
    """The draft dropped and the project saved: what was done, and "". Or why
    it could not be, with the draft in the project as it was."""
    done = None
    try:
        done = draft_versions.drop(project, draft, keep)
        if project.project_path:
            project.save_project(project.project_path)
    except Exception as e:                                 # noqa: BLE001 - Refused, or whatever stopped the save
        if done is not None:
            done.back()
        return None, str(e) or type(e).__name__
    return done, ""


def _beside(me: Any, asker: Any, draft: Any) -> List[Any]:
    """The pages ``draft`` is shown on beside Write's own: Split View, and
    windows of their own. One with words typed in the very chapter that is open
    on Write is left out: its words would go over those."""
    from PyQt6 import sip
    pages = [getattr(me, "_split_draft_panel", None)]
    for holder in {id(h): h for h in (me, asker)}.values():
        pages += [w.panel for w in getattr(holder, "_draft_windows", None) or [] if not sip.isdeleted(w)]
    on_write = getattr(me.current_chapter_editor, "chapter", None)
    return [p for p in pages if p is not None and p._current_source is draft
            and not (p.is_dirty() and p._current_chapter is on_write)]


def _after(project: Any, draft: Any, done: Any, keep: bool) -> str:
    parts = []
    going = sum(h.to is not None for h in done.homes)
    if going:
        parts.append("The versions of 1 chapter went to the chapter it came from." if going == 1 else
                     f"The versions of {going} chapters went to the chapters they came from.")
    kept = len(done.homes) - going
    if kept:
        parts.append(f"The versions of {kept} chapter{'' if kept == 1 else 's'} are kept inside the "
                     "project's folder, in:\n{folder}")
    if not keep:
        parts.append("Its chapters went with it, versions and all.")
    if done.folder:
        parts.append(own_files.PUT_BACK)
    return "\n\n".join([f"“{draft.name}” was dropped."]
                       + [say(project, p).replace("{folder}", done.folder) for p in parts])


# ── Manage Drafts' list ────────────────────────────────────────────────

def list_words(project: Any) -> List[str]:
    """A row for each draft: its name, its chapters, the subproject it is of, and
    the moment it was made where two would be alike (LF.23 (a))."""
    from src.models import project_kind as pk
    from src.ui.deleted_things import clock
    out = []
    for d in project.drafts:
        with pk.as_manuscript(project, d.subproject_id):
            n = len(d.chapters)
            count = say(project, f"{n} chapter{'' if n == 1 else 's'}")
        out.append(f"{d.name} ({count})" + (
            f", of “{project.scope_label(d.subproject_id)}”" if d.subproject_id else ""))
    out = [f"{t}, made {clock(d.created_at)}" if out.count(t) > 1 else t for t, d in zip(out, project.drafts)]
    return [f"{t} ({out[:i].count(t) + 1})" if t in out[:i] else t for i, t in enumerate(out)]


def pick(window: Any, project: Any) -> Optional[Any]:
    """The draft whose row the writer chose, by its place in the list; None: no."""
    box = QInputDialog(window)
    box.setWindowTitle("Manage Drafts")
    box.setLabelText("Select a draft to delete (rename via Open Draft window):")
    box.setComboBoxEditable(False)
    box.setComboBoxItems([*list_words(project), "(cancel)"])
    try:
        rows = kid(box, QComboBox)
        if box.exec() != QDialog.DialogCode.Accepted or not 0 <= rows.currentIndex() < len(project.drafts):
            return None
        return project.drafts[rows.currentIndex()]
    finally:
        box.deleteLater()
