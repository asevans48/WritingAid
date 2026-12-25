"""Under a general chat reply: a cut said, prose offered (piece A.38, 4 Dec).

The writer met a chapter written into a chat reply, cut off mid-sentence
("The phone on the desk rang. I jumped") and never put in the chapter.

:func:`under` is a call line in ``_on_chat_response``, after the reply is
shown, outside Write mode (which has its own insertion):

* a reply cut at the model's limit (``model_room.cut``: the server's
  ``finish_reason`` first) gets one line, "This reply was cut off at the
  model's limit.", and **Go on**, which asks the model to carry on from
  where it stopped;
* a reply that reads as a passage of the story (three paragraphs or more
  of prose, no list, not ending in a question) gets one quiet link, **Put
  it in chapter N…**, which asks where: **At the cursor · At the end · In
  place of the chapter**. The chapter's text before is kept as a
  revision by ``writer_insert`` (Ctrl+Z takes it back). Nothing is put in
  without that link.
"""

from __future__ import annotations

import re
from typing import Any, List

GO_ON = "Go on from exactly where you stopped. Do not repeat anything already written."


def prose_of(text: str) -> str:
    """The run of story paragraphs in a reply, or "" when it is not one."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]
    run: List[str] = []
    best: List[str] = []
    for p in paras:
        listy = re.match(r"^\s*(?:[-*•#>]|\d+[.)]\s)", p) or "<" in p[:2]
        if not listy and len(p.split()) >= 12:
            run.append(p)
            if len(run) > len(best):
                best = list(run)
        else:
            run = []
    if len(best) < 3 or sum(len(p.split()) for p in best) < 100:
        return ""
    if best[-1].rstrip().endswith("?") and len(best[-1].split()) < 30:
        return ""
    return "\n\n".join(best)


def _word(mw: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(getattr(mw, "current_project", None), "chapter")
    except Exception:
        return "chapter"


def _editor(mw: Any) -> Any:
    return getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)


def _put(mw: Any, text: str, how: str, gen: str = "") -> str:
    ce = _editor(mw)
    chapter = getattr(ce, "chapter", None)
    if ce is None or chapter is None:
        return f"No {_word(mw)} is open, so nothing was put in."
    from src.ui import writer_insert
    from src.models.own_files import NotKept
    try:
        writer_insert.insert(mw, ce, text, how)
    except NotKept as e:                                    # LF.8d
        return str(e)
    from src.ui import reply_feedback; reply_feedback.signal(mw, "put_in", gen)   # T.1b, by name only
    where = {"insert_at_cursor": "at the cursor", "append_to_chapter": "at the end",
             "replace_chapter": "in place of its text"}[how]
    return (f"Put in {getattr(chapter, 'title', '') or 'the ' + _word(mw)}, {where}. The text "
            "before is kept as a revision; Ctrl+Z also takes it back.")


def under(mw: Any, text: str, message: str = "") -> None:
    try:
        if getattr(mw, "_pending_mode", "") == "writer":
            return
        from src.ui import chat_confirm
        chat = getattr(mw, "chat_widget", None)
        if not chat_confirm.can_ask(chat):
            return
        from src.ai import model_room
        worker = getattr(mw, "_chat_worker", None)
        finish = str(getattr(worker, "last_finish", "") or "")
        body = text or ""
        cut = model_room.cut(body, finish) if finish else (
            model_room.looks_cut(body) and bool(prose_of(body + ".")))
        gen = str(getattr(worker, "generation_id", "") or "")   # T.1b: the reply's episode
        if cut:
            mode = getattr(mw, "_pending_mode", "") or "general"
            chat_confirm.choices(chat, "This reply was cut off at the model's limit.",
                                 [("Go on", lambda: _go_on(mw, mode, gen))])
        prose = prose_of(body if not cut else model_room.last_whole(body)[0] or body)
        ce = _editor(mw)
        chapter = getattr(ce, "chapter", None)
        if prose and chapter is not None:
            label = f"{_word(mw)} {getattr(chapter, 'number', '')}".strip()

            def where() -> str:
                chat_confirm.choices(chat, f"Where in {label}?", [
                    ("At the cursor", lambda: _put(mw, prose, "insert_at_cursor", gen)),
                    ("At the end", lambda: _put(mw, prose, "append_to_chapter", gen)),
                    ("In place of the text", lambda: _put(mw, prose, "replace_chapter", gen))])
                return ""
            chat_confirm.choices(chat, "", [(f"Put it in {label}…", where)])
    except Exception as e:                                  # noqa: BLE001
        print(f"[reply room] {e}")


def _go_on(mw: Any, mode: str, gen: str = "") -> str:
    from src.ui import reply_feedback; reply_feedback.signal(mw, "go_on", gen)   # T.1b, by name only
    try:
        mw._handle_chat_message(GO_ON, mode)
    except Exception as e:                                  # noqa: BLE001
        print(f"[reply room] go on: {e}")
    return ""
