"""The revision's tags in a chat reply, asked first (A.35, 4 Dec).

``take`` is the call line in ``reply_changes.apply``: it reads the four
tags that change something (``revise_tools.TAGS``) in every forgiving
form the registry allows, takes them out of the reply, and for each:

* ``start_revision``: **Start · Not now** under the reply (A.34's offer);
* ``propose_change``: checked at once; one that fails is listed with the
  reason; one that passes is asked under the reply and lands in the AI
  draft only on **Make the change**. At most three in a reply;
* ``make_main_draft`` and ``delete_old_draft``: asked under the reply;
  done through the open review when the chapter is open beside its AI
  draft, so the editor follows.

Write mode's replies are never acted on (the tags are not offered
there; any written anyway are taken out and said).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from src.ai import revise_tools as rt


def _host(mw: Any) -> Any:
    from src.ui import revise_chat
    return revise_chat.WindowHost(mw)


def _ce(mw: Any) -> Any:
    return getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)


def _asks(mw: Any) -> bool:
    from src.ui import chat_confirm
    return chat_confirm.can_ask(getattr(mw, "chat_widget", None))


def _offer(mw: Any, lead: str, words: str, on_yes, yes: str) -> None:
    from src.ui import chat_confirm
    chat_confirm.offer(mw.chat_widget, lead, [words], on_yes,
                       lambda: f"Left as it was: {words}.", yes=yes, no="Leave it")


def _review_on(mw: Any, chapter: Any) -> Any:
    ce = _ce(mw)
    if ce is None or getattr(ce, "chapter", None) is not chapter:
        return None
    return getattr(ce, "_revise_review", None)


def _always(*_a: Any) -> bool:
    return True


def _land(mw: Any, chapter: Any, p: rt.Proposal) -> str:
    host = _host(mw)
    rev = _review_on(mw, chapter)
    if rev is not None:
        rev.save()                                  # the pane's words first
    out = rt.land(host.project, chapter, p, host.project_dir())
    if rev is not None:
        from src.ui import revise_review
        s, n = rt.ai_draft(host.project, chapter)
        if s is not None and n:
            revise_review.closing(_ce(mw))
            revise_review.open_review(_ce(mw), s, n)
    return out


def _land_here(mw: Any, chapter: Any, p: rt.Proposal, label: str) -> str:
    """A.45: with no AI draft under review, the change goes into the open
    draft through A.44 (one Undo step, highlighted until decided)."""
    from PyQt6.QtGui import QTextCursor
    from src.ai import passage_ref as pr, passage_work as pw
    from src.ai.passage_critique import py_to_qt_index
    from src.ui import passage_changes, passage_chat
    ce = _ce(mw)
    if ce is None or getattr(ce, "chapter", None) is not chapter:
        return f"Open {label} to make this change; nothing was changed."
    if rt.ai_draft(getattr(mw, "current_project", None), chapter)[1]:
        return _land(mw, chapter, p)                 # an AI draft came meanwhile: there
    project = getattr(mw, "current_project", None)
    text = ce.editor.toPlainText()
    p = rt.check(project, chapter, text, rt.Proposal(p.data))     # against the words there now
    if not p.ok:
        return f"Not changed: {p.why}."
    cur = QTextCursor(ce.editor.document())
    cur.setPosition(py_to_qt_index(text, p.start))
    cur.setPosition(py_to_qt_index(text, p.end), QTextCursor.MoveMode.KeepAnchor)
    ref = pr.at(text, p.start, p.end, "quote")
    q = " ".join(p.quote.split())
    ref.label = f"“{q if len(q) <= 40 else q[:37] + '…'}”"
    job = passage_chat.Job(ce=ce, editor=ce.editor, cursor=cur, chapter=chapter, project=project,
                           ref=ref, label=ref.label, kind=pw.REVISE,
                           words=p.note or p.words())
    worker = getattr(mw, "_chat_worker", None)               # A.46: kept with its request
    asked = str(getattr(worker, "message", "") or "")
    job.request = ((f"The writer: {asked}\n\n" if asked else "") +
                   f"=== THE PASSAGE ===\n{text[p.start:p.end]}\n\n"
                   f"=== THE CHANGE PROPOSED ===\n{p.words()}")
    llm = getattr(worker, "llm", None)
    job.model = str(getattr(llm, "model_name", "") or "")
    words, ids = passage_changes.make(mw, job, pw.Version(text=p.new))
    if ids:
        passage_changes._offer_decide(mw, job, ids)
    return words


def _make_main(mw: Any, chapter: Any) -> str:
    host = _host(mw)
    s, n = rt.ai_draft(host.project, chapter)
    rev = _review_on(mw, chapter)
    if rev is None and n and getattr(_ce(mw), "chapter", None) is chapter:
        from src.ui import revise_review
        rev = revise_review.open_review(_ce(mw), s, n)
    if rev is not None:
        rev.ask = _always                            # already asked under the reply
        if not rev.make_main():
            return "The AI draft could not be made main; nothing was changed."
        left = len(rev.open_changes())
        return (f"The AI draft is now the main draft; the old one is kept as version "
                f"#{rev.old_main}." + (f" {left} change{'s are' if left != 1 else ' is'} still "
                                        "highlighted." if left else ""))
    return rt.make_main(host.project, chapter, host.project_dir())


def _delete_old(mw: Any, chapter: Any) -> str:
    host = _host(mw)
    out = rt.delete_old(host.project, chapter, host.project_dir())
    ce = _ce(mw)
    rev = _review_on(mw, chapter)
    if rev is not None:
        rev.old_main = 0
    if ce is not None and getattr(ce, "chapter", None) is chapter:
        try:
            ce.content_changed.emit()
        except Exception:                                   # noqa: BLE001
            pass
    return out


def take(mw: Any, text: str) -> Tuple[str, List[str]]:
    """(the reply without the tags, the words for each under the reply)."""
    calls, broken = rt.calls(text)
    if not calls and not broken:
        return text, []
    text = rt.strip(text)
    notes: List[str] = [f"A <{b.tool}> tag could not be read ({b.why}), so it was not run."
                        for b in broken]
    if getattr(mw, "_pending_mode", "") == "writer":
        return text, notes + ["The revision's tools are not used in Write mode; nothing was "
                              "changed."]
    project = getattr(mw, "current_project", None)
    if project is None:
        return text, notes + ["No project is open; nothing was changed."]
    host = _host(mw)
    proposed = 0
    for tag, data in calls:
        try:
            notes.append(_one(mw, host, tag, data or {}, proposed))
            proposed += tag == "propose_change"
        except Exception as e:                              # noqa: BLE001
            print(f"[revise tools] {tag}: {e}")
            notes.append(f"Couldn't {tag.replace('_', ' ')}: {e}")
    return text, [n for n in notes if n]


def _one(mw: Any, host: Any, tag: str, data: Dict[str, Any], proposed: int) -> str:
    project = host.project
    chapter = rt.chapter_for(project, data.get("chapter") or data.get("ref"), host.open_chapter)
    if chapter is None:
        return f"{tag.replace('_', ' ').capitalize()}: I could not find that {host.word()}."
    label = f"{host.word()} {getattr(chapter, 'number', '')}".strip()
    if tag == "start_revision":
        from src.ui import revise_chat
        ids = _note_ids(project, chapter, data.get("notes"))
        revise_chat.offer(mw, host, chapter, ids)
        return f"Offered: revise {label} from its critique (Start · Not now, below)."
    if tag == "propose_change":
        p = rt.Proposal(data)
        if proposed >= rt.MOST_PROPOSED:
            return f"Not offered: {p.words()} (at most {rt.MOST_PROPOSED} changes in a reply)."
        s, n = rt.ai_draft(project, chapter)
        ce = _ce(mw)
        if not n and ce is not None and getattr(ce, "chapter", None) is chapter:
            # A.45: no AI draft under review and the chapter open: into the open draft.
            # (Not open: a new AI draft, as A.35 did; the main draft untouched.)
            rt.check(project, chapter, ce.editor.toPlainText(), p)
            if not p.ok:
                return f"Not offered: {p.words()}: {p.why}."
            if not _asks(mw):
                return f"Not changed: {p.words()} (there is no chat to ask in)."
            _offer(mw, f"The chat proposes, in {label} (highlighted until you accept it; Undo "
                       "takes it back):", p.words() + ("; " + "; ".join(p.notes)
                                                       if p.notes else ""),
                   lambda: _land_here(mw, chapter, p, label), "Make the change")
            return (f"{p.words()[0].upper()}{p.words()[1:]}: waiting for your answer under "
                    "this reply.")
        from src.ai import revise_draft
        target = (revise_draft.text_of(chapter, n, host.project_dir()) if n else None)
        rt.check(project, chapter, target if target is not None else
                 getattr(chapter, "content", "") or "", p)
        if not p.ok:
            return f"Not offered: {p.words()}: {p.why}."
        if not _asks(mw):
            return f"Not changed: {p.words()} (there is no chat to ask in)."
        _offer(mw, f"The chat proposes, in {label}'s AI draft (the main draft is left as it "
                   "is):", p.words() + ("; " + "; ".join(p.notes) if p.notes else ""),
               lambda: _land(mw, chapter, p), "Make the change")
        return f"{p.words()[0].upper()}{p.words()[1:]}: waiting for your answer under this reply."
    if tag == "make_main_draft":
        words, n = rt.main_words(project, chapter)
        if not n:
            return words
        if not _asks(mw):
            return "Not changed: there is no chat to ask in."
        _offer(mw, "The chat wants to:", words, lambda: _make_main(mw, chapter),
               "Make it the main draft")
        return f"Make the AI draft of {label} main: waiting for your answer under this reply."
    if tag == "delete_old_draft":
        words, n = rt.delete_words(project, chapter)
        if not n:
            return words
        if not _asks(mw):
            return "Not deleted: there is no chat to ask in."
        _offer(mw, "The chat wants to:", words, lambda: _delete_old(mw, chapter), "Delete")
        return f"Delete version #{n} of {label}: waiting for your answer under this reply."
    return ""


def _note_ids(project: Any, chapter: Any, numbers: Any) -> Optional[List[str]]:
    """Note numbers as ``revision_notes`` gave them, as the notes' ids."""
    if not numbers:
        return None
    if not isinstance(numbers, (list, tuple)):
        numbers = [numbers]
    from src.ai import revise_notes as rn
    notes = rn.order(rt.notes_for(project, chapter)[0])
    out = []
    for x in numbers:
        try:
            k = int(str(x).strip())
        except ValueError:
            continue
        if 1 <= k <= len(notes):
            out.append(notes[k - 1].id)
    return out or None
