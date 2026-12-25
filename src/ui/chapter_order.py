"""Chapters moved, added and deleted on the Write screen, and their folders
with them (LF.11). The folders are ``src/models/folder_moves.py``'s: all of
them move, or none. When the disk refuses, the list goes back to the order the
disk has and the writer is told; ``manuscript_editor.py`` has call lines only.

LF.17: a deleted chapter's folder is kept in the project's ``_deleted`` folder,
and one that cannot be moved there is not deleted (:func:`delete`); LF.24: with
all that the project file had of it (``src/models/deleted_store.py``), and
``src/ui/deleted_things.py`` puts it back. Each of the
three stands only when the save after it worked (:func:`stands`): the project
file says whose each folder is, so folders moved and a file that was not
written would show the chapters' words under each other's titles.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMessageBox

from src.models import deleted_store, folder_moves, own_files

MOVED = "The chapters were not moved. They are in the order they were in."
ADDED = "The chapter was not added. The others are as they were."
NOT_DELETED = "The manuscript is as it was: what you asked to delete is still in it."
DELETED = ("The chapter was deleted, but the folders of the chapters after it could not be "
           "renamed for their new numbers. They keep their old names, which does no harm: the "
           "app tries again the next time you move a chapter or open the project.")
KEPT = "Nothing was deleted: every chapter has its words, its versions and its saved copies."
KEPT_ELSE = "Nothing else was deleted: every other chapter has its words, its versions and its saved copies."
NOT_BACK = ("Some folders had moved already and could not be put back, so they have other names "
            "for now. If the project is on an outside drive, check that it is still connected, "
            "then save.")
UNSAVED = ("The project could not be saved with the change, so the change was undone and the folders "
           "were put back.")
STANDS = ("The project could not be saved after the change, and the folders could not be put back "
          "either, so the change stands in the window but not in the project file. No words "
          "are lost: every folder is still in the project. Do not close the app yet: check that the drive is connected and has room, then "
          "save.")


def folders_follow(me: Any, before: Optional[List[Any]] = None) -> bool:
    """The chapters numbered in their order and their folders renamed for it.
    When the disk refuses: False, nothing moved, the chapters in the order
    ``before`` (None: a chapter was deleted, and there is no going back), and
    the reason kept for :func:`tell`."""
    me._folders_refused = None
    chapters = me.manuscript.chapters
    if own_files.renumbered(me.project, chapters):         # LF.8e: a saved draft's, in memory only
        return True
    # Folderless chapters must get THIS manuscript's root before they
    # are numbered, or a novella chapter could claim a main folder.
    me.manuscript.adopt_chapters()
    home = _home(me)
    if home is None:                                       # never saved: numbers only
        for i, chapter in enumerate(chapters, 1):
            chapter.number = i
        return True
    try:
        folder_moves.renumber(chapters, home, _others(me))
    except folder_moves.Refused as e:
        me._folders_refused = e
        if before is not None:
            chapters[:] = before
        return False
    return True


def _home(me: Any) -> Optional[Path]:
    """The project's folder, None when it was never saved."""
    path, folder = getattr(me.project, "project_path", None), getattr(me.project, "project_dir", None)
    return Path(path).parent if path else Path(folder) if folder else None


# ── The save after a move (LF.17) ──────────────────────────────────────

def not_saved(mw: Any, why: Any) -> None:
    """The window's call line: its save failed (it says so in its foot)."""
    mw.manuscript_editor._save_failed = str(why) or type(why).__name__


def save(me: Any) -> Any:
    """The window saves (``MainWindow._auto_save_project``): why it could not, None when it did."""
    me._save_failed = None
    me.chapter_switched.emit()
    why, me._save_failed = me._save_failed, None
    return why


def stands(me: Any, before: folder_moves.Places, new: Any = None) -> bool:
    """The window saves, and the move just made stands if it could. When it could
    not, the folders and the chapters go back to ``before``: False, with the
    reason kept for :func:`tell`. If the disk will not have that either, the move
    stands and the writer is told not to close yet. ``new``: a chapter just
    inserted, which has nothing to write yet."""
    place = new.folder_path if new is not None else None
    if new is not None:
        new.folder_path = None                             # no folder is made for it by a save that fails
    why = save(me)
    home, now = _home(me), list(me.manuscript.chapters)
    moved = before.moved() and home is not None
    if new is not None and why is None:
        new.folder_path = place
    if why is None or not moved:
        return True                                        # saved; or there is nothing to put back
    # It may have failed after the file itself was written: the file is what counts.
    held = folder_moves.in_the_file(me.project.project_path)
    if held is not None and all(held.get(c.id) == (c.folder_path or "") for c in now) \
            and not any(c.id in held for c in before.order if not any(c is x for x in now)):
        return True
    try:
        if held is None:                                   # nothing is renamed by guess
            raise folder_moves.Refused(why, back=False)
        before.put_back(home, _others(me))
    except folder_moves.Refused:
        me._folders_refused = folder_moves.Refused(why, back=False, unsaved=True)
        return True
    me.manuscript.chapters = list(before.order)
    me._folders_refused = folder_moves.Refused(why, unsaved=True)
    return False


def _others(me: Any) -> List[str]:
    """The folders of the project's other manuscripts."""
    try:
        scopes = me.project.iter_manuscripts()
    except AttributeError:
        return []
    return [c.folder_path for _s, ms in scopes if ms is not me.manuscript
            for c in ms.chapters if c.folder_path]


def tell(me: Any, what: str) -> None:
    """Why the folders did not move, when they did not."""
    refused, me._folders_refused = getattr(me, "_folders_refused", None), None
    if refused is None:
        return
    if what != DELETED and not refused.back and not refused.unsaved:
        me.chapter_switched.emit()                         # the project file: where each folder is now
    if QApplication.instance() is None:
        return
    from src.models.project_kind import say
    if refused.unsaved:
        parts = [what, UNSAVED, KEPT] if refused.back else [STANDS]
    else:
        parts = [what, KEPT_ELSE if what == DELETED else KEPT] + ([] if refused.back else [NOT_BACK])
    QMessageBox.warning(me, say(me.project, "Chapter Folders"),
                        say(me.project, "\n\n".join(parts)) + f"\n\nThe {'save' if refused.unsaved else 'disk'} said: {refused.why}")


def step(me: Any, by: int) -> None:
    """↑ and ↓: the chapter chosen in the list goes one place up or down."""
    row = me.chapter_list.currentRow()
    if row < 0 or not 0 <= row + by < me.chapter_list.count():
        return
    ids = [c.id for c in me.manuscript.chapters]
    ids[row], ids[row + by] = ids[row + by], ids[row]
    arrange(me, ids, ids[row + by])


def arrange(me: Any, ids: List[str], chosen: str) -> bool:
    """The chapters in the order of ``ids``, in one move, with ``chosen``
    selected in the list. False when the disk refused: all is as it was."""
    if me.current_chapter_editor:                          # what is typed, before reordering
        me.current_chapter_editor.save_to_model()
    chapters = me.manuscript.chapters
    before, was = list(chapters), folder_moves.Places(chapters)
    chapters.sort(key=lambda c: ids.index(c.id))
    went = me._relocate_chapter_folders(before)
    _list_again(me, chosen)
    if went:                                               # saved at once: the file and the folders agree
        me.content_changed.emit()
        went = stands(me, was)
        if not went:
            _list_again(me, chosen)
    tell(me, MOVED)
    return went


def _list_again(me: Any, chosen: Any) -> None:
    """The list made again from the chapters, ``chosen`` selected; no chapter opens."""
    me.chapter_list.blockSignals(True)
    me._rebuild_chapter_list()
    for r in range(me.chapter_list.count()):
        if me.chapter_list.item(r).data(Qt.ItemDataRole.UserRole) == chosen:
            me.chapter_list.setCurrentRow(r)
    me.chapter_list.blockSignals(False)


# ── Deleting (LF.17) ───────────────────────────────────────────────────

def question(me: Any, chapter: Any) -> str:
    """What is asked before ``chapter`` goes: what is true of a saved draft's
    (LF.8e), or of the manuscript's own, whose folder is kept."""
    from src.models.project_kind import say
    of_a_draft = own_files.delete_question(me.project, me.manuscript.chapters, chapter)
    if of_a_draft:
        return of_a_draft
    return say(me.project, "Are you sure you want to delete Chapter {number}: '{title}'?\n\n"
               + own_files.goes_to([chapter], _home(me))).replace("{number}", str(chapter.number)).replace("{title}", chapter.title)


def delete(me: Any, ids: Any) -> int:
    """The chapters of ``ids`` leave the manuscript, their folders go to the
    project's ``_deleted`` folder, and the ones after them are renumbered.
    How many went: 0 when a folder could not be moved there, or the project
    could not be saved without them; then all is as it was and the writer is told."""
    ids = set(ids or ())
    going = [c for c in me.manuscript.chapters if c.id in ids]
    if not going:
        return 0
    editor, shown = me.current_chapter_editor, me._current_chapter_id
    if editor is not None and hasattr(editor, "save_to_model"):
        try:
            editor.save_to_model()                         # what is typed, before the list is made again
        except Exception as e:                             # noqa: BLE001 - as before: the delete goes on
            print(f"[delete] the open chapter was not read: {e}")
    was = folder_moves.Places(me.manuscript.chapters)
    me._folders_refused = None
    home = _home(me)
    drafted, kept = own_files.let_go(me.project, going), None          # a saved draft's have no folder
    if home is not None:
        try:                                               # LF.24: whole, so that it can be put back
            held = [c.folder_path for c in me.manuscript.chapters if c.id not in ids and c.folder_path]
            kept = deleted_store.keep(me.project, me.manuscript.chapters, going, home, held + _others(me),
                                      scope=getattr(me.project, "active_subproject_id", None),
                                      draft=getattr(me, "_active_draft", None) if drafted else None)
        except folder_moves.Refused as e:
            me._folders_refused = e
            tell(me, NOT_DELETED)
            return 0
    for chapter in going:
        me.memory_manager.cache.remove(chapter.id)
    me.manuscript.chapters = [c for c in me.manuscript.chapters if c.id not in ids]
    me._relocate_chapter_folders()                         # refused: they keep their folders' names
    if shown in ids:                                       # its page goes with it
        me.chapter_list.blockSignals(True)
        me._clear_editor()
        me._current_chapter_id = me.current_chapter_editor = None
        me.chapter_list.blockSignals(False)
        _list_again(me, None)
    else:
        _list_again(me, shown)
    me.content_changed.emit()
    if not stands(me, was):
        if kept is not None:
            kept.undo()
        _list_again(me, None)
        for r, chapter in enumerate(me.manuscript.chapters):
            if chapter.id == shown:                        # and comes back with it
                me.chapter_list.setCurrentRow(r)
        tell(me, NOT_DELETED)
        return 0
    from src.ui import adapted_from_ui
    for chapter in going:
        adapted_from_ui.forget_deleted(getattr(me, "project", None), chapter.id)   # G.2: its links go
    tell(me, DELETED)
    return len(going)


_write_typed = deleted_store.write_typed
