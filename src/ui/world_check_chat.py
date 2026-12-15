"""World check in the chat (piece W.1): the conversation side.

"check the story against the worldbuilding" (and the like, any chat mode)
runs ``src/ai/world_check``: first the findings that need no model, at
once; then, with the model chosen for Worldbuilding (else Every task), one
small request per record, one at a time, off the screen's thread, each
conflict posted as it comes, shown as the model's. Each discrepancy is a
card in the chat with:

* **Fix the record**: the model's proposed value, before and after on the
  diff washes; applied through the chat's own ``update_element`` only on
  this click; **Undo** puts the old value back.
* **Fix the text**: opens the passage in Write and offers the model's
  rewrite; **Use this wording** replaces the sentence in the open chapter
  (Edit ▸ Undo, Ctrl+Z, takes it back).
* **It's intended**: kept in ``<project>.world_check.json``; not raised
  again.
* **Talk it through**: the item, its record and its passage go into the
  chat as your next message, and the conversation carries on.

Nothing changes in the project except on one of those clicks.
"""

from __future__ import annotations

import html
import threading
from typing import Any, Dict, List, Optional

from src.ai import world_check as wc
from src.ui import theme

SCHEME = "wcheck:"
SUGGESTION = "Check the story against the worldbuilding"


def _c(token: str) -> str:
    return theme.color(token)


def _chat(mw: Any):
    return getattr(mw, "chat_widget", None)


def _state(mw: Any) -> Dict[str, Any]:
    st = getattr(mw, "_world_check", None)
    if st is None:
        st = {"findings": [], "undo": {}, "job": None}
        mw._world_check = st
    return st


def _chapters(mw: Any, scope: str) -> List[Any]:
    """The chapters to read: the open one (with its unsaved words), or the
    whole main manuscript (the open one's unsaved words in its place)."""
    project = getattr(mw, "current_project", None)
    me = getattr(mw, "manuscript_editor", None)
    ce = getattr(me, "current_chapter_editor", None)
    live_id = getattr(getattr(ce, "chapter", None), "id", None)
    live_text = ce.editor.toPlainText() if ce is not None else ""

    def live(ch):
        if getattr(ch, "id", None) == live_id:
            try:
                return ch.model_copy(update={"content": live_text})
            except Exception:
                return ch
        return ch
    if scope == "chapter":
        return [live(ce.chapter)] if ce is not None and getattr(ce, "chapter", None) else []
    try:
        ms = project.get_main_manuscript()
    except Exception:
        ms = getattr(project, "manuscript", None)
    return [live(c) for c in (getattr(ms, "chapters", None) or [])]


# ── Cards ────────────────────────────────────────────────────────────────

def _quote(text: str) -> str:
    return html.escape(text.strip()) if text else ""


def card_html(i: int, f: wc.Finding) -> str:
    edge = {3: "score-problem", 2: "score-needs-work"}.get(f.weight, "border")
    bits = [f"<b style='color:{_c('text')}'>{html.escape(f.what)}</b>"]
    if f.by_model:
        bits.append(f"<br><span style='color:{_c('text-soft')}; font-size:11px'>"
                    f"{html.escape(f.by_model)}'s note, one reader's view.</span>")
    if f.record:
        bits.append(f"<br><span style='color:{_c('text-soft')}'>Record:</span> "
                    f"<i>{_quote(f.record[:280])}</i>")
    if f.text:
        where = f" ({html.escape(f.chapter_title)})" if f.chapter_title else ""
        bits.append(f"<br><span style='color:{_c('text-soft')}'>Text{where}:</span> "
                    f"“{_quote(f.text[:280])}”")
    if f.record_fix and f.field:
        from src.ai.rewrite_quality import diff_html
        from src.ui import side_look
        old = _record_value(f) or ""
        bits.append(f"<br><span style='color:{_c('text-soft')}'>Record, as proposed "
                    f"({html.escape(f.field)}):</span> "
                    + diff_html(old, f.record_fix, *side_look.diff_styles()))
    links = []
    if f.record_fix and f.field and f.element_type and f.name:
        links.append(f"<a href='{SCHEME}record:{i}'>Fix the record</a>")
    if f.text:
        links.append(f"<a href='{SCHEME}text:{i}'>Fix the text</a>")
    links.append(f"<a href='{SCHEME}intended:{i}'>It's intended</a>")
    links.append(f"<a href='{SCHEME}talk:{i}'>Talk it through</a>")
    bits.append("<br>" + " · ".join(links))
    return (f"<table width='100%' cellspacing='0' cellpadding='10' style='margin: 6px 40px 6px 0;"
            f" border: 1px solid {_c(edge)};' bgcolor='{_c('card')}'><tr><td>"
            + "".join(bits) + "</td></tr></table>")


def _post_cards(mw: Any, findings: List[wc.Finding]) -> None:
    chat = _chat(mw)
    st = _state(mw)
    for f in findings:
        st["findings"].append(f)
        chat.chat_history.append(card_html(len(st["findings"]) - 1, f))


def _say(mw: Any, text: str, message: str = "") -> None:
    chat = _chat(mw)
    chat.add_message("Assistant", text)
    try:
        mw._record_chat_turn(message, text)
    except Exception:
        pass


# ── Running ──────────────────────────────────────────────────────────────

def run_chat(mw: Any, intent: Dict[str, str], message: str) -> bool:
    chat = _chat(mw)
    project = getattr(mw, "current_project", None)
    if chat is None:
        return False
    if project is None:
        _say(mw, "Open a project first, and I'll check its story against its worldbuilding.",
             message)
        return True
    scope = intent.get("scope", "chapter")
    chapters = _chapters(mw, scope)
    if not chapters:
        _say(mw, "Open a chapter in Write (or ask me to check the whole manuscript), and "
                 "I'll check it against your worldbuilding.", message)
        return True
    from src.models import project_kind as pk
    marks = set(wc.load_marks(project))
    found = [f for f in wc.scan(project, chapters, whole=scope == "manuscript")
             if f.key not in marks]
    found.sort(key=lambda f: -f.weight)
    what = pk.say(project, "this chapter" if scope == "chapter" else "the whole manuscript")
    st = _state(mw)
    st["findings"] = []
    head = (f"**World check of {what}.** " + (
        f"Without a model: {len(found)} thing{'s' if len(found) != 1 else ''} to look at."
        if found else "Without a model: nothing found."))
    llm = _model()
    if llm is None:
        head += (" With a model chosen for Worldbuilding (Settings ▸ Task Routing, or Every "
                 "task), I would also read each character and world record beside the "
                 "passages that name them.")
    _say(mw, pk.say(project, head), message)
    _post_cards(mw, found)
    if llm is not None:
        _start_model(mw, project, chapters, llm)
    return True


def _model():
    try:
        from src.ai import task_model
        return task_model.chosen("worldbuilding")
    except Exception as e:
        print(f"[world check] model: {e}")
        return None


def _start_model(mw: Any, project: Any, chapters: List[Any], llm: Any) -> None:
    st = _state(mw)
    if st.get("job") is not None:
        _say(mw, "A world check is still reading; I'll add to it as it goes.")
        return
    items = wc.model_items(project, chapters)
    if not items:
        return
    from src.ai import task_model
    name = task_model.short(llm) or "The model"
    marks = set(wc.load_marks(project))
    job = {"done": 0, "total": len(items), "found": [], "stop": False, "posted": 0}
    st["job"] = job
    _say(mw, f"{name} is reading {len(items)} record{'s' if len(items) != 1 else ''} beside "
             "the passages that name them, one at a time. Conflicts appear below as they come.")

    def work():
        for item in items:
            if job["stop"]:
                break
            try:
                f, read = wc.ask(llm, item, name)                 # X.3: sized; unread said
                if not read:
                    job["unread"] = job.get("unread", 0) + 1
                if f is not None and f.key not in marks:
                    job["found"].append(f)
            except Exception as e:
                job.setdefault("errors", []).append(str(e))
            job["done"] += 1
        job["finished"] = True
    threading.Thread(target=work, daemon=True).start()
    from PyQt6.QtCore import QTimer
    timer = QTimer(mw)

    def tick():
        try:
            from PyQt6 import sip
            if sip.isdeleted(mw):
                timer.stop()
                return
        except Exception:
            pass
        new = job["found"][job["posted"]:]
        if new:
            job["posted"] += len(new)
            _post_cards(mw, new)
        if job.get("finished"):
            timer.stop()
            st["job"] = None
            n = len(job["found"])
            errs = job.get("errors") or []
            end = (f"{name} read {job['done']} of {job['total']}: "
                   f"{n} conflict{'s' if n != 1 else ''}" + (", shown above." if n else "."))
            if errs:
                end += f" {len(errs)} request(s) did not answer."
            unread = job.get("unread", 0)
            if unread:
                end += (f" {unread} answer{'s' if unread != 1 else ''} could not be read, so "
                        f"{'those records were' if unread != 1 else 'that record was'} not "
                        "checked (not taken as agreeing).")
            _say(mw, end)
    timer.timeout.connect(tick)
    timer.start(300)


# ── The links ────────────────────────────────────────────────────────────

def _record_value(f: wc.Finding) -> Optional[str]:
    return f.extra.get("old") if "old" in f.extra else None


def _element(project: Any, f: wc.Finding):
    from src.ai.chat_actions import element_lists, _find_by_title
    lists = element_lists(project)
    cands = lists.get(f.element_type) or [e for items in lists.values() for e in items]
    return _find_by_title(cands, f.name, "name")


def on_link(chat: Any, href: str) -> bool:
    if not href.startswith(SCHEME):
        return False
    mw = chat.window()
    st = _state(mw)
    try:
        _scheme, what, idx = href.split(":", 2)
        f = st["findings"][int(idx)]
    except (ValueError, IndexError):
        return True
    project = getattr(mw, "current_project", None)
    if what == "record":
        _fix_record(mw, project, f, int(idx))
    elif what == "undo":
        _undo_record(mw, project, f)
    elif what == "text":
        _fix_text(mw, f, int(idx))
    elif what == "usetext":
        _use_text(mw, f)
    elif what == "intended":
        if project is not None and wc.mark_intended(project, f.key):
            _say(mw, f"Kept as intended: {f.what} I won't raise it again.")
        else:
            _say(mw, "That could not be kept (the project has not been saved yet, or its "
                     "world check file could not be read).")
    elif what == "talk":
        bits = [f"Let's sort this out: {f.what}"]
        if f.record:
            bits.append(f"The record says: {f.record[:300]}")
        if f.text:
            bits.append(f"The text says: “{f.text[:300]}”")
        bits.append("What should change, the record or the text?")
        chat.input_field.setText(" ".join(bits))
        chat._send_message()
    return True


def _fix_record(mw: Any, project: Any, f: wc.Finding, i: int) -> None:
    el = _element(project, f) if project is not None else None
    if el is None or not f.field or not hasattr(el, f.field):
        _say(mw, f"I could not find {f.name}'s {f.field or 'record'} to change; nothing was "
                 "changed.")
        return
    old = getattr(el, f.field, "")
    f.extra["old"] = old if isinstance(old, str) else str(old)
    notes, _ = mw._apply_chat_actions([("update_element", {
        "element_type": f.element_type, "name": f.name, "set": {f.field: f.record_fix}})])
    _say(mw, " ".join(notes) or "Changed.")
    _chat(mw).chat_history.append(
        f"<p><a href='{SCHEME}undo:{i}'>Undo: put {html.escape(f.name)}'s "
        f"{html.escape(f.field)} back</a></p>")


def _undo_record(mw: Any, project: Any, f: wc.Finding) -> None:
    if "old" not in f.extra:
        return
    notes, _ = mw._apply_chat_actions([("update_element", {
        "element_type": f.element_type, "name": f.name, "set": {f.field: f.extra["old"]}})])
    f.extra.pop("old", None)
    _say(mw, "Put back. " + " ".join(notes))


def _fix_text(mw: Any, f: wc.Finding, i: int) -> None:
    if f.chapter_id and f.text:
        try:
            mw._navigate_to_passage(f.chapter_id, f.text)
        except Exception as e:
            print(f"[world check] go to: {e}")
    if f.text_fix:
        from src.ai.rewrite_quality import diff_html
        from src.ui import side_look
        _chat(mw).chat_history.append(
            f"<p><span style='color:{_c('text-soft')}'>{html.escape(f.by_model or 'Suggested')}"
            f" wording:</span> " + diff_html(f.text, f.text_fix, *side_look.diff_styles())
            + f"<br><a href='{SCHEME}usetext:{i}'>Use this wording</a> (Ctrl+Z in Write takes "
              "it back)</p>")
    else:
        _say(mw, "The passage is open in Write. Change it there, or click Talk it through "
                 "and we'll work out the wording.")


def _use_text(mw: Any, f: wc.Finding) -> None:
    from src.ai.text_links import locate
    me = getattr(mw, "manuscript_editor", None)
    ce = getattr(me, "current_chapter_editor", None)
    if ce is None or not f.text_fix:
        _say(mw, "Open the chapter in Write first (Fix the text opens it).")
        return
    editor = ce.editor
    span = locate(editor.toPlainText(), f.text)
    if span is None:
        _say(mw, "I could not find that sentence in the open chapter any more; nothing was "
                 "changed.")
        return
    cur = editor.textCursor()
    cur.beginEditBlock()                              # one undo step
    cur.setPosition(span[0])
    cur.setPosition(span[1], cur.MoveMode.KeepAnchor)
    cur.insertText(f.text_fix)
    cur.endEditBlock()
    editor.setTextCursor(cur)
    _say(mw, "Changed in the chapter. Ctrl+Z in Write puts the old sentence back.")


# ── The suggestion in Worldbuilding mode ────────────────────────────────

def install_suggestion(chat: Any, layout: Any) -> None:
    """A link under Worldbuilding mode's description: click it and the
    request is sent, as if typed. Shown in that mode only."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel
    link = QLabel(f"<a href='suggest' style='color:{_c('link-ink')}'>{SUGGESTION}</a>")
    link.setTextFormat(Qt.TextFormat.RichText)
    link.setToolTip("Check the open chapter's story and characters against your worldbuilding: "
                    "first without a model, then with the model chosen for Worldbuilding.")

    def go(_href):
        chat.input_field.setText(SUGGESTION.lower())
        chat._send_message()
    link.linkActivated.connect(go)
    layout.addWidget(link)
    chat.world_check_suggestion = link
    mode_changed(chat)


def mode_changed(chat: Any) -> None:
    link = getattr(chat, "world_check_suggestion", None)
    if link is None:
        return
    mode = getattr(getattr(chat, "_current_mode", None), "value", "")
    link.setVisible(mode == "worldbuilding")
