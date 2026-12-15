"""Versions of a passage under the chat's reply, and the one the writer
picks changed in the open draft (A.44, 5 Dec).

* :func:`show`: the reply. For suggestions, what works and the issues;
  then each version with its coloured before and after (the changed
  sentences only) and the answers as links: one version, **Make the
  change · Leave it**; several, **Use 1 · Use 2 · Use 3 · None**; always
  **Open in Improve…**. Suggestions have **Try 1 · Try 2 · Try 3**,
  each of which shows that suggestion's rewrite to use or leave.
* :func:`make`: checks the passage is still where and what it was (its
  tracked cursor and its words), replaces it in one Undo step, and keeps
  each changed stretch as a pending change, highlighted by
  ``revise_marks`` and kept in ``<project>.revising.json`` in a session
  for the chapter and the open draft (``in_place``). With the AI draft
  open beside the main one and the passage in its pane, the change goes
  into the pane's own review.
* :func:`decide`: **Accept · Put back · Rewrite…**, under the reply and
  on a right-click on a highlight (:func:`menu_for`, the call line in
  ``write_menu.build``). Rewrite… is ``Review.rewrite``: one way to
  rewrite a change.

Undo after **Make the change** takes it back and its highlight goes;
Redo brings both back. Nothing is added to the Write screen.
"""

from __future__ import annotations

import html
from typing import Any, List, Optional

from src.ai import revise_changes as rc, revise_notes as rn, revise_session as rs

MOST_SHOWN = 4          # changed stretches shown per version


# ── The window's parts ────────────────────────────────────────────────

def _chat(mw: Any) -> Any:
    return getattr(mw, "chat_widget", None)


def _ce(mw: Any) -> Any:
    return getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)


def _alive(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is not None and not sip.isdeleted(obj)
    except Exception:                                       # noqa: BLE001
        return obj is not None


def _say(mw: Any, words: str) -> None:
    chat = _chat(mw)
    if words and chat is not None and _alive(chat):
        chat.add_message("Assistant", words)


def _append(mw: Any, block: str) -> None:
    chat = _chat(mw)
    if chat is None or not _alive(chat):
        return
    try:
        chat.chat_history.append(block)
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] {e}")


def _word(job: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(job.project, "chapter")
    except Exception:                                       # noqa: BLE001
        return "chapter"


# ── The reply ─────────────────────────────────────────────────────────

def changes_html(old: str, new: str) -> str:
    """The changed sentences of ``old`` → ``new``, struck and added."""
    from src.ui.next_fixes import before_after
    changes = rc.between(old, new)
    parts = [before_after(" ".join(c.old.split()), " ".join(c.new.split()))
             for c in changes[:MOST_SHOWN]]
    more = len(changes) - MOST_SHOWN
    if more > 0:
        parts.append(html.escape(f"…and {more} more change{'s' if more != 1 else ''}."))
    return "<br>".join(f"<p>{p}</p>" for p in parts) or "<p>(no change)</p>"


def _version_block(k: int, v: Any, job: Any, head: str) -> str:
    from src.ui.ui_kit import text_style
    soft = text_style("ink_soft", 11)
    title = f"<p><b>{html.escape(head)} {k + 1}</b>"
    if v.why:
        title += f" <span style='{soft}'>{html.escape(v.why)}</span>"
    title += "</p>"
    return f"<div>{title}{_reason_html(v, head)}{changes_html(job.ref.text, v.text)}</div>"


def _reason_html(v: Any, head: str) -> str:
    """9 Dec: why the model made the change, in its own words, so it is
    weighed and not taken blindly. Suggestions carry their own why."""
    if head == "Suggestion":
        return ""
    reason = getattr(v, "reason", "") or ""
    if reason:
        return f"<p><i>The model's reason:</i> {html.escape(reason)}</p>"
    return "<p><i>The model gave no reason for this one; weigh the changes below.</i></p>"


def show(mw: Any, job: Any, res: Any) -> None:
    """The work's result under the reply."""
    from src.ui import chat_confirm
    chat = _chat(mw)
    if chat is None or not _alive(chat):
        return
    if res.refused:
        _say(mw, res.refused + ("\n\n" + "\n".join(f"- {r}" for r in res.reading)
                                if res.reading else ""))
        return
    _capture("shown", job, res)
    from src.ui.left_out_words import left_out_line, lead_line
    left = left_out_line(res.left_out)
    left = f" {left}" if left else ""
    fitted = getattr(res, "fitted", "")                    # X.9: what the model was not given
    left += f" {fitted}" if fitted else ""
    stopped = " You stopped it; what was done is here." if res.stopped else ""
    if res.kind == "suggest":
        said = res.said
        lines = [f"Suggestions for {job.label} (the model's reading, a note, not a verdict)."
                 + stopped]
        if said is not None and said.works:
            lines.append("**What works**\n" + "\n".join(f"- {w}" for w in said.works[:4]))
        if said is not None and said.issues:
            lines.append("**The issues**\n" + "\n".join(f"- {w}" for w in said.issues[:5]))
        if not res.versions:
            lines.append("No rewrite came back to try." + (f" ({res.why})" if res.why else ""))
        _say(mw, "\n\n".join(lines))
        if not res.versions:
            return
        _append(mw, "".join(_version_block(k, v, job, "Suggestion")
                            for k, v in enumerate(res.versions)))
        options = [(f"Try {k + 1}", _try(mw, job, v, res, k))
                   for k, v in enumerate(res.versions)]
        options.append(("None", _none(job, res)))
        chat_confirm.choices(chat, "Try one in the text?", options, now=True)
        return
    if not res.versions:
        _say(mw, f"No version of {job.label} to offer: {res.why or 'none passed the checks'}."
             + left + stopped)
        return
    n = len(res.versions)
    _say(mw, lead_line(n, res.kind, job.label) + left + stopped)
    _append(mw, "".join(_version_block(k, v, job, "Version")
                        for k, v in enumerate(res.versions)))
    chat_confirm.choices(chat, "", _answers(mw, job, res.versions, res), now=True)


def _capture(what: str, job: Any, res: Any, used: Optional[int] = None) -> None:
    """A.46: what was shown and what the writer took, kept as training data
    while collection is on."""
    try:
        from src.ai import passage_capture as cap
        kw = dict(label=job.label, model=getattr(job, "model", ""),
                  tier=getattr(job, "tier", ""))
        if what == "shown":
            cap.shown(job.project, job.chapter, res, **kw)
        else:
            cap.picked(job.project, job.chapter, res, used, **kw)
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] capture: {e}")


def _none(job: Any, res: Any):
    def go() -> str:
        _capture("picked", job, res, None)
        return "Left as it was: nothing was changed."
    return go


def _answers(mw: Any, job: Any, versions: List[Any], res: Any = None,
             index: Optional[int] = None) -> List[tuple]:
    """``index``: the one version's place among those shown (a suggestion
    tried), for what is kept."""
    if len(versions) == 1:
        k = 0 if index is None else index
        opts = [("Make the change", _use(mw, job, versions[0], res, k)),
                ("Leave it", _none(job, res))]
    else:
        opts = [(f"Use {k + 1}", _use(mw, job, v, res, k)) for k, v in enumerate(versions)]
        opts.append(("None", _none(job, res)))
    opts.append(("Open in Improve…", lambda: open_in_improve(mw, job)))
    return opts


def _use(mw: Any, job: Any, version: Any, res: Any = None, k: int = 0):
    def go() -> str:
        words, ids = make(mw, job, version)
        if ids:
            _capture("picked", job, res, k)
            _offer_decide(mw, job, ids)
        return words
    return go


def _try(mw: Any, job: Any, version: Any, res: Any = None, k: int = 0):
    def go() -> str:
        from src.ui import chat_confirm
        _append(mw, _version_block(0, version, job, "Suggestion").replace(
            "<b>Suggestion 1</b>", "<b>The suggestion</b>"))
        chat = _chat(mw)
        if chat is not None and _alive(chat):
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, lambda: chat_confirm.choices(
                chat, "", _answers(mw, job, [version], res, k), now=True)
                if _alive(chat) else None)
        return ""
    return go


def _offer_decide(mw: Any, job: Any, ids: List[str]) -> None:
    from src.ui import chat_confirm
    chat = _chat(mw)
    if chat is None or not _alive(chat):
        return
    chat_confirm.choices(chat, "", [
        ("Accept", lambda: decide(mw, job.editor, ids, "accept")),
        ("Put back", lambda: decide(mw, job.editor, ids, "put_back")),
        ("Rewrite…", lambda: decide(mw, job.editor, ids, "rewrite"))])


# ── Into the open draft ───────────────────────────────────────────────

def _open_here(mw: Any, job: Any) -> Optional[str]:
    """Why the change cannot go in now, or None."""
    ce = _ce(mw)
    w = _word(job)
    if ce is None or not _alive(ce) or ce is not job.ce or \
            getattr(ce, "chapter", None) is not job.chapter:
        return f"That {w} is no longer open; nothing was changed."
    if not _alive(job.editor) or job.editor not in (ce.editor, _pane(ce)):
        return f"That draft of the {w} is no longer open; nothing was changed."
    return None


def _pane(ce: Any) -> Any:
    rev = getattr(ce, "_revise_review", None)
    return getattr(rev, "pane", None) if rev is not None else None


def _in_place(project: Any, chapter: Any) -> Optional[rs.Session]:
    """The chapter's session for the open draft: one already there (a
    revision made main, or earlier changes here), else a new in-place one."""
    st = rs.store_for(project)
    if st is None:
        return None
    n = int(getattr(chapter, "active_revision_number", 1) or 1)
    s = rs.for_draft(project, chapter.id, n)
    if s is None:
        s = rs.Session(chapter_id=chapter.id, stage="review", drafts={"revised": n},
                       in_place=True)
        st.sessions.append(s)
    return s


def make(mw: Any, job: Any, version: Any) -> tuple:
    """(the words for the chat, the ids of the changes made)."""
    from PyQt6.QtGui import QTextCursor
    from src.ai.passage_critique import py_to_qt_index
    why = _open_here(mw, job)
    if why:
        return why, []
    ce, editor = job.ce, job.editor
    text = editor.toPlainText()
    span = job.span()
    if span is None or text[span[0]:span[1]] != job.ref.text:
        return "That passage has changed since; ask again.", []
    s, e = span
    in_pane = editor is not ce.editor
    from src.ui import revise_review
    rev = getattr(ce, "_revise_review", None) if in_pane else None
    if rev is not None:
        rev.save()
    else:
        revise_review.settle(ce)                     # the open changes' places, first
    if in_pane:
        cur = QTextCursor(editor.document())
        cur.setPosition(py_to_qt_index(text, s))
        cur.setPosition(py_to_qt_index(text, e), QTextCursor.MoveMode.KeepAnchor)
        busy = getattr(rev, "marks", None)
        if busy is not None:
            busy._busy = True
        try:
            cur.beginEditBlock()
            cur.insertText(version.text)
            cur.endEditBlock()
        finally:
            if busy is not None:
                busy._busy = False
    else:
        try:
            ok = ce._replace_span(text, s, e, version.text, "Chat")
        except Exception as ex:                             # noqa: BLE001
            print(f"[passage] replace: {ex}")
            ok = False
        if not ok:
            return "The change could not be made; nothing was changed.", []
    now = editor.toPlainText()
    new_end = len(now) - (len(text) - e)
    new_passage = now[s:new_end]
    note = rn.from_writer(job.words or "")
    note.source = "chat"
    changes = rc.between(job.ref.text, new_passage)
    for ch in changes:
        ch.at += s
        ch.notes = [note.id]
        rc.track(ch, now)
    ids = [c.id for c in changes]
    kept = _keep(ce, job, rev, note, changes, version)
    job.made = getattr(job, "made", []) + ids
    n = len(changes)
    where = "the AI draft beside your main one" if in_pane else f"the {_word(job)}"
    words = (f"Changed {job.label} in {where}: {n} stretch{'es' if n != 1 else ''} "
             "highlighted. Accept, put back or rewrite below, or right-click a highlight. "
             "Undo (Ctrl+Z) takes it back.")
    if not kept:
        words = (f"Changed {job.label}. Save the project to keep its highlights; Undo "
                 "(Ctrl+Z) takes it back.")
    try:
        from src.ui import passage_hand
        passage_hand.repaint(mw)
    except Exception:                                       # noqa: BLE001
        pass
    return words, ids if kept else []


def _keep_request(s: Any, job: Any, version: Any, changes: List[rc.Change]) -> None:
    """A.46: each change's request, so its decision is kept as training data."""
    try:
        from src.ai import passage_capture as cap
        cap.keep_request(s, [c.id for c in changes],
                         getattr(version, "request", "") or getattr(job, "request", ""),
                         job.project, work=job.kind, model=getattr(job, "model", ""),
                         tier=getattr(job, "tier", ""))
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] capture: {e}")


def _keep(ce: Any, job: Any, rev: Any, note: rn.Note, changes: List[rc.Change],
          version: Any = None) -> bool:
    """The new changes kept in their session and drawn."""
    from src.ui import revise_review
    if rev is not None and rev.marks is not None:            # the AI draft's pane
        rev.session.set_notes(rev.session.note_list() + [note])
        _keep_request(rev.session, job, version, changes)
        for ch in changes:
            rev.changes.append(ch)
            rev.marks.place(ch)
        rev.marks.paint()
        rev.save()
        rev.show(rev.index)
        return True
    s = _in_place(job.project, job.chapter)
    if s is None:
        return False
    s.set_notes(s.note_list() + [note])
    _keep_request(s, job, version, changes)
    s.set_changes(s.change_list() + changes)
    s.stage = "review"
    st = rs.store_for(job.project)
    if st is not None:
        st.save()
    revise_review.attach_editor(ce)
    _watch(ce)
    return getattr(ce, "_revise_marks", None) is not None


# ── Undo after a change ───────────────────────────────────────────────

def _watch(ce: Any) -> None:
    """Undo of **Make the change** takes its highlight away too (once per
    editor)."""
    if getattr(ce, "_passage_watch", False):
        return
    ce._passage_watch = True
    try:
        ce.editor.textChanged.connect(lambda: _undone(ce))
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] {e}")


def _undone(ce: Any) -> None:
    try:
        m = getattr(ce, "_revise_marks", None)
        if not m or not _alive(ce.editor):
            return
        marks = m[0]
        if marks._busy:
            return
        from src.ai.passage_critique import qt_to_py_index
        text = ce.editor.toPlainText()
        gone = False
        for ch in marks.changes:
            c = marks.cursors.get(ch.id)
            if c is None or not ch.open or not ch.new or c.hasSelection():
                continue
            at = qt_to_py_index(text, c.position())
            # Undo put the writer's words back where the change was: the
            # cursor is left at their start or (moved along) at their end
            if ch.old and text[at - len(ch.old):at] == ch.old:
                at -= len(ch.old)
            if ch.old and text[at:at + len(ch.old)] == ch.old:
                ch.state, ch.at = "put_back", at        # the writer's words are back
                marks.drop(ch)
                gone = True
        if gone:
            from src.ui import revise_review
            revise_review.settle(ce)
    except Exception as e:                                  # noqa: BLE001 never raise in a slot
        print(f"[passage] undo: {e}")


# ── Deciding a change ─────────────────────────────────────────────────

def main_review(ce: Any) -> Any:
    """A ``Review`` over the chapter's own editor and its open changes, so
    Accept, Put back and Rewrite… are the AI draft's own."""
    m = getattr(ce, "_revise_marks", None)
    if not m:
        return None
    marks, s = m
    from src.ui import revise_review
    rev = revise_review.Review(ce, s, rs.store_for(getattr(ce, "project", None)),
                               int(getattr(ce.chapter, "active_revision_number", 1) or 1))
    rev.pane, rev.marks, rev.changes = ce.editor, marks, marks.changes
    return rev


def _review(ce: Any, editor: Any) -> Any:
    rev = getattr(ce, "_revise_review", None)
    if rev is not None and getattr(rev, "pane", None) is editor and editor is not ce.editor:
        return rev
    return main_review(ce)


def put_back_these(rev: Any, changes: List[rc.Change]) -> int:
    """``changes`` put back in one Undo step, from the end backwards."""
    from PyQt6.QtGui import QTextCursor
    from src.ai.passage_critique import qt_to_py_index
    spans = sorted(((rev.marks.cursors[c.id].selectionStart(), rev.marks.cursors[c.id]
                     .selectionEnd(), c) for c in changes if c.id in rev.marks.cursors),
                   key=lambda x: x[0])
    if not spans:
        return 0
    rev.marks._busy = True
    try:
        edit = QTextCursor(rev.pane.document())
        edit.beginEditBlock()
        for qs, qe, ch in reversed(spans):
            edit.setPosition(qs)
            edit.setPosition(qe, QTextCursor.MoveMode.KeepAnchor)
            edit.insertText(ch.old)
        edit.endEditBlock()
    finally:
        rev.marks._busy = False
    text = rev.pane.toPlainText()
    shift = 0
    for qs, qe, ch in spans:
        ch.state = "put_back"
        ch.at = qt_to_py_index(text, qs + shift)
        rev._settle(ch, "put_back")
        shift += len(ch.old.encode("utf-16-le")) // 2 - (qe - qs)
        rev.marks.drop(ch)
    rev.marks.settle()
    rev.save()
    return len(spans)


def decide(mw: Any, editor: Any, ids: List[str], how: str, *, window_factory=None) -> str:
    """Accept, put back or rewrite the changes ``ids`` in ``editor``."""
    ce = _ce(mw)
    if ce is None or not _alive(ce) or not _alive(editor) or \
            editor not in (ce.editor, _pane(ce)):
        return "That draft is no longer open; nothing was changed."
    return decide_in(ce, editor, ids, how, window_factory=window_factory)


def decide_in(ce: Any, editor: Any, ids: List[str], how: str, *, window_factory=None) -> str:
    rev = _review(ce, editor)
    if rev is None or rev.marks is None:
        return "Those changes are decided already."
    changes = [c for c in rev.changes if c.id in ids and c.open and c.id in rev.marks.cursors]
    if not changes:
        return "Those changes are decided already, or their words have gone."
    n = len(changes)
    s = "s" if n != 1 else ""
    if how == "accept":
        for c in changes:
            rev.accept(c)
        return f"Accepted: the new words stay and the highlight{s} went."
    if how == "put_back":
        put_back_these(rev, changes)
        try:
            rev.show(rev._next_open(rev.index))
        except Exception:                                   # noqa: BLE001
            pass
        return "Put back: your words are there again (Undo brings the change back)."
    if how == "rewrite":
        ok = rev.rewrite(changes[0], window_factory=window_factory)
        if not ok:
            return "Left as it was: the Improve window was closed without a change."
        rest = n - 1
        return "Rewritten in the Improve window and accepted." + (
            f" {rest} other stretch{'es' if rest != 1 else ''} of it stay highlighted."
            if rest else "")
    return ""


def menu_for(ce: Any, menu: Any, position: Any) -> Optional[rc.Change]:
    """The call line in ``write_menu.build``: on a highlighted change in the
    chapter's own editor, Accept, Put back and Rewrite… first. Nothing is
    added anywhere else."""
    try:
        m = getattr(ce, "_revise_marks", None)
        if not m:
            return None
        pos = ce.editor.cursorForPosition(position).position()
        ch = m[0].at(pos)
        if ch is None or not ch.open:
            return None
        first = menu.actions()[0] if menu.actions() else None
        acts = []
        for words, how, tip in (
                ("Accept", "accept", "Accept: keep the new words; the highlight goes."),
                ("Put back", "put_back", "Put back: your words return in place of this "
                                         "change (Undo brings it back)."),
                ("Rewrite…", "rewrite", "Rewrite: open Improve on this change, with what "
                                        "was asked as the focus.")):
            act = menu.addAction(words)
            act.setToolTip(tip)
            act.triggered.connect(lambda _=False, h=how, i=ch.id: _from_menu(ce, i, h))
            acts.append(act)
        sep = menu.addSeparator()
        if first is not None:
            for a in acts + [sep]:
                menu.removeAction(a)
            menu.insertActions(first, acts + [sep])
        menu.setToolTipsVisible(True)
        return ch
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] menu: {e}")
        return None


def _from_menu(ce: Any, cid: str, how: str) -> None:
    try:
        decide_in(ce, ce.editor, [cid], how)
    except Exception as e:                                  # noqa: BLE001 never raise in a slot
        print(f"[passage] {how}: {e}")


# ── Open in Improve ───────────────────────────────────────────────────

def open_in_improve(mw: Any, job: Any, *, window_factory=None) -> str:
    why = _open_here(mw, job)
    if why:
        return why
    text = job.editor.toPlainText()
    span = job.span()
    if span is None or text[span[0]:span[1]] != job.ref.text:
        return "That passage has changed since; ask again."
    from src.ui import improve
    tab = "suggestions" if job.kind == "suggest" else "rephrase"
    host = job.ce if job.editor is job.ce.editor else _PaneOf(job.ce)
    try:
        ok = improve.open(host, tab, text, span[0], span[1], focus=job.words or "",
                          window_factory=window_factory, chapter=job.chapter)
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] improve: {e}")
        return "The Improve window could not open."
    return "Changed in the Improve window." if ok else ""


class _PaneOf:
    def __init__(self, ce: Any):
        from src.ui import revise_review
        self._h = revise_review._PaneHost(ce._revise_review)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._h, name)
