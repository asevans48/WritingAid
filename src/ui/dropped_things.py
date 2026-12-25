"""A dropped draft and a dropped subproject in File ▸ Put Back Deleted… (LF.25):
their rows' words, and the putting back. The window and the question's box are
``src/ui/deleted_things.py``'s; what is kept, and the deed, are
``src/models/dropped_draft.py``'s and ``dropped_subproject.py``'s. No window here."""

from __future__ import annotations

from typing import Any, Callable, Tuple

from PyQt6.QtWidgets import QLabel

from src.models import deleted_store as store
from src.models import dropped_draft, dropped_subproject, folder_moves, own_files
from src.models import project_kind as pk
from src.ui import subproject_words as sw

A_DRAFT, A_SUBPROJECT, KEPT = "A dropped draft", "A dropped subproject", "Versions kept from a dropped draft"
WHOLE = "It comes back as it was: its chapters with their versions, their Planner and their annotations."
STAY = "The versions that went to the manuscript's chapters when it was dropped stay in them too."
FILES = "Its files are in the project's folder, in:\n{folder}"
NO_DRAFT = ("The app did not keep the draft itself then, so there is no draft to put back. These are the versions of "
            "its chapters that had no chapter to go to.")
NOT_KEPT = "It was dropped before the app kept a subproject whole, so its {drafts} {were} not kept."
NOT_BACK = "It was not put back. The project is as it was, and it is still in this list."
CAN = own_files.PUT_BACK + ", with its drafts, its plot and its Studio cards."


def _count(n: int, one: str) -> str:
    return f"{n:,} {one}{'' if n == 1 else 's'}"


def _say(project: Any, d: Any, text: str) -> str:
    """In the words of the manuscript it is, or was a draft of."""
    with pk.as_manuscript(project, d.scope):
        return sw.say(text, project)


def row_words(project: Any, d: Any, when: str) -> str:
    """What it is, then how much is in it and when it went."""
    from src.ui.deleted_things import from_where
    if d.what == store.SUBPROJECT:
        kind = pk.kind_of(project, d.scope)
        kind = sw.NOVELLA if kind == pk.NOVEL and d.kind == "novella" else pk.label(kind)
        parts = ["Subproject", kind] if not d.problem else ["Subproject"]
    elif d.what == store.VERSIONS:
        where = from_where(project, d)
        parts = [where[:1].upper() + where[1:], _say(project, d, "Versions of " + _count(d.chapters, "chapter"))]
    else:
        where = from_where(project, d)
        parts = ["Draft of " + (where if d.scope else where[:1].lower() + where[1:])]
    if not d.problem:
        if d.what != store.VERSIONS:
            parts.append(_say(project, d, _count(d.chapters, "chapter")))
        if d.what == store.SUBPROJECT and d.drafts:
            parts.append(_count(d.drafts, "draft"))
        parts.append(_count(d.words, "word"))
    head = d.title or {store.SUBPROJECT: A_SUBPROJECT, store.VERSIONS: KEPT}.get(d.what, A_DRAFT)
    return f"{head}\n{' · '.join([*parts, when])}"


def about(project: Any, d: Any) -> str:
    """Under the list, for the row chosen."""
    if d.what == store.VERSIONS:
        return _say(project, d, NO_DRAFT) + " " + FILES.format(folder=d.folder)
    if d.what == store.DRAFT:
        return _say(project, d, WHOLE + (" " + STAY if d.went_home else ""))
    drafts = _count(d.drafts, "draft")
    if d.record is None:
        return _say(project, d, WHOLE) + (
            " " + NOT_KEPT.format(drafts=drafts, were="was" if d.drafts == 1 else "were") if d.drafts else "")
    return _say(project, d, WHOLE + (f" Its {drafts} {'comes' if d.drafts == 1 else 'come'} with it." if d.drafts else ""))


def _ask(parent: Any, project: Any, d: Any, there: Any, name: str) -> str:
    """Something new is in its place: the question a chapter's asks."""
    from src.ui import deleted_things as dt
    one = "draft" if d.what == store.DRAFT else "subproject"
    if store.alike(there.name, d.title):
        text = f"The project has a {one} called “{there.name}” now."
    else:
        text = f"The project has “{there.name}” now, another copy of the {one} you are putting back."
    return dt.ask_box(parent, text, (
        f"{dt.REPLACE}: the {one} in the project now is dropped, and kept as this one was, so it can be put back "
        f"too. This one takes its place.\n\n{dt.KEEP_BOTH}: this one comes back as “{name}”, with the date it was "
        f"last changed.\n\n{dt.CANCEL}: nothing changes."))


def _start(me: Any, d: Any, parent: Any, model: Any) -> Tuple[Any, str]:
    """What is in its place, and the answer ("" when nothing is; None: no)."""
    from src.ui import deleted_things as dt
    if me.current_chapter_editor is not None:              # what is typed, before anything changes
        me.current_chapter_editor.save_to_model()
    me._sync_active_draft_out()
    there = model.in_the_way(me.project, d)
    if there is None:
        return None, ""
    answer = _ask(parent, me.project, d, there, model.dated(me.project, d))
    return there, {dt.REPLACE: store.REPLACE, dt.KEEP_BOTH: store.KEEP_BOTH}.get(answer)


def _save(me: Any) -> Callable[[], Any]:
    def save() -> Any:
        from src.ui import chapter_order
        me.content_changed.emit()
        return chapter_order.save(me)
    return save


def _refused(parent: Any, project: Any, d: Any, e: Any) -> None:
    from src.ui import chapter_order
    from src.ui import deleted_things as dt
    what = (dt.NOT_SAVED if e.unsaved else NOT_BACK) if e.back else chapter_order.STANDS if e.unsaved else dt.PART_WAY
    dt.tell(parent, _say(project, d, what) + f"\n\nThe {'save' if e.unsaved else 'disk'} said: {e.why}")


def put_draft_back(me: Any, d: Any, parent: Any) -> str:
    """``d`` is in the project's drafts again: what to say; "" when it is not."""
    from src.ui import drop_draft
    project = me.project
    there, answer = _start(me, d, parent, dropped_draft)
    if answer is None:
        return ""
    settle = None
    if answer == store.REPLACE:                            # the pages it is open on
        settle = drop_draft.leave(me, me.window(), there)
    try:
        new = dropped_draft.put_back(project, d, _save(me), answer)
    except folder_moves.Refused as e:
        if settle:
            settle(False)
        _refused(parent, project, d, e)
        return ""
    if settle:
        settle(True, new)
    me._refresh_draft_selector()
    where = f"“{new.name}” is back in the drafts"
    if new.subproject_id:
        where += f" of “{project.scope_label(new.subproject_id)}”"
    return where + _say(project, d, f", with its {_count(len(new.chapters), 'chapter')}.")


def put_subproject_back(me: Any, d: Any, parent: Any) -> str:
    """``d`` is a subproject of the project again: what to say; "" when it is not."""
    project = me.project
    there, answer = _start(me, d, parent, dropped_subproject)
    if answer is None:
        return ""
    open_ = answer == store.REPLACE and project.active_subproject_id == there.id
    if open_:                                              # left as when it is dropped
        me.switch_subproject(None)
    new = refused = None
    try:
        new = dropped_subproject.put_back(project, d, _save(me), answer)
    except folder_moves.Refused as e:
        refused = e
    if answer == store.REPLACE and new is not None:
        me._last_chapter_by_scope.pop(there.id, None)
    me._refresh_subproject_tabs()
    me._refresh_draft_selector()
    if new is not None or not refused.back:
        me.subprojects_changed.emit()
    if open_:
        me.switch_subproject(new.id if new is not None else there.id)
    if refused is not None:
        _refused(parent, project, d, refused)
        return ""
    drafts = len(project.drafts_for_scope(new.id))
    return f"“{new.name}” is back in the project, with its " + _say(
        project, d, _count(len(new.manuscript.chapters), "chapter")) + (
            f" and its {_count(drafts, 'draft')}." if drafts else ".")


def wrapped(text: str) -> QLabel:
    """The words of that window, in lines: in one line they were wider than a small screen."""
    label = QLabel(text)
    label.setWordWrap(True)
    label.setMinimumWidth(480)
    return label


def drop_words(project: Any) -> str:
    """What becomes of a subproject's files: the window that asks before it is dropped."""
    if not getattr(project, "project_path", None):
        return own_files.NEVER_SAVED
    return ("Its files are moved to the “subprojects/" + folder_moves.DELETED_DIR + "” folder inside the project's "
            "folder. " + CAN)
