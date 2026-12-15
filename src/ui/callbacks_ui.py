"""Said before, in the Companion's Details (piece G.18).

Where you left off (the section Details opens on) ends with one line,
**Said before ▸**, on a part that has earlier parts (any kind; a Novel's
only in a later book of a series, beside G.16's From the earlier books).
Clicking it shows, from ``src/ai/callbacks.py`` (no model):

* the earlier parts that mention the same people, places or topics, each
  with its part, its publish date and the sentence: **Open** opens that
  part in Write on the sentence, **Insert a callback** puts a bracketed
  reminder ("[callback: Episode 3, the lighthouse]") at the cursor for the
  writer to word, through the editor's one way to change a chapter
  (``_replace_span``, one undo step; nothing is replaced);
* the promises made earlier that no part since has returned to (the plain
  phrases), and with the writer's model **Ask the model** for the
  promises it finds, each the model's note with Right · Not right (M.2).

Clicking the line again folds it. No new section, button or setting: the
line is a link in a section that is already there. Nothing is stored but
the writer's Right · Not right (M.2's counts). The model's reading is kept
while the app runs.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel

from src.ui.ui_kit import PALETTE, text_style

LINK = "said-before"
TOOL = "Insert a callback"
_OPEN = {"open": False}           # folded or open, while the app runs
_MODEL: Dict[Tuple[str, str], Dict[str, Any]] = {}   # the model's reading, while the app runs
_SAID: Dict[Tuple[str, str, int], str] = {}          # Right · Not right said, while the app runs


def _e(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _faint(text: str) -> str:
    return f"<span style='color:{PALETTE['ink_faint']}'>{text}</span>"


def _alive(widget: Any) -> bool:
    if widget is None:
        return False
    try:
        from PyQt6 import sip
        return not sip.isdeleted(widget)
    except Exception:
        return True


from src.ui.ui_kit import FitLabel as _FitLabel     # noqa: E402 (shared in G.19)


def install(panel: Any, layout: Any) -> Optional[QLabel]:
    """The call line in ``CompanionPanel`` (the Where you left off section)."""
    try:
        label = _FitLabel("")
        label.setObjectName("saidBefore")
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                      | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        label.setStyleSheet(text_style("ink_soft", 10))
        label.hide()
        label.linkActivated.connect(lambda href, p=panel: on_link(p, href))
        layout.addWidget(label)
        panel.said_before_label = label
        panel._said = None
        panel._said_shown = None
        panel._said_status = ""
        panel._said_busy = False
        return label
    except Exception as e:
        print(f"[callbacks] no line in the Companion: {e}")
        return None


def show(panel: Any, project: Any, chapter: Any, ce: Any = None) -> None:
    """The call line in ``CompanionController.refresh_left_off``: the line
    for this part (hidden when it has no earlier parts)."""
    label = getattr(panel, "said_before_label", None)
    if label is None:
        return
    try:
        from src.ai import callbacks
        from src.ai import series_carry
        scope = series_carry.scope_of(project, chapter) if project is not None and \
            chapter is not None else None
        on = project is not None and callbacks.offered(project, scope, chapter)
        held = getattr(panel, "_said", None) or {}
        if not on or held.get("chapter_id") != getattr(chapter, "id", None):
            panel._said_status = ""
        panel._said = ({"project": project, "scope": scope, "chapter": chapter,
                        "chapter_id": chapter.id, "ce": ce} if on else None)
        draw(panel)
    except Exception as e:
        print(f"[callbacks] {e}")
        label.hide()


def _words(project: Any, scope: Optional[str], plural: bool = True) -> str:
    from src.models import project_kind as pk
    with pk.as_manuscript(project, scope):
        return pk.word(project, "chapter", plural)


def _text_now(held: Dict[str, Any]) -> str:
    ce = held.get("ce")
    if _alive(ce):
        try:
            if getattr(getattr(ce, "chapter", None), "id", None) == held["chapter_id"]:
                return ce.editor.toPlainText()
        except Exception:
            pass
    return getattr(held.get("chapter"), "content", "") or ""


def _key(held: Dict[str, Any]) -> Tuple[str, str]:
    return (str(getattr(held["project"], "project_path", "") or id(held["project"])),
            held["chapter_id"])


def draw(panel: Any) -> None:
    label = panel.said_before_label
    held = getattr(panel, "_said", None)
    if not held:
        label.setText("")
        label.hide()
        panel._said_shown = None
        return
    project, scope = held["project"], held["scope"]
    parts = _words(project, scope)
    if not _OPEN["open"]:
        label.setText(f"<a href='{LINK}'>Said before ▸</a>")
        label.setToolTip(f"Said before: what the earlier {parts} said about the people, "
                         "places and topics in this one, and the promises not yet returned "
                         "to (no model). Insert a callback puts a reminder at the cursor.")
        label.show()
        return
    from src.ai import callbacks
    text = _text_now(held)
    said = callbacks.said_before(project, scope, held["chapter"], text)
    panel._said_shown = said
    label.setText(html_for(panel, held, said))
    label.show()
    _relayout(label)


def _relayout(label: Any) -> None:
    try:
        from src.ui.ui_kit import relayout
        relayout(label)
    except Exception:
        pass


def _model_state(held: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    return _MODEL.get(_key(held))


def html_for(panel: Any, held: Dict[str, Any], said: Any) -> str:
    from src.data import answer_scores
    from src.ai import callbacks
    project, scope = held["project"], held["scope"]
    parts = _words(project, scope)
    count = []
    if said.mentions:
        n = len(said.mentioned_parts())
        count.append(f"{n} earlier {_words(project, scope, n != 1)}")
    if said.promises:
        count.append(f"{len(said.promises)} open promise{'s' if len(said.promises) != 1 else ''}")
    out = [f"<a href='{LINK}'>Said before ▾</a>"
           + (f" {_faint('— ' + _e(' · '.join(count)))}" if count else "")]
    out.append(f"<div>{_faint(f'What the earlier {_e(parts)} said about the people, places '
                              'and topics in this one (no model).')}</div>")
    if not said.mentions:
        out.append(f"<div>{_faint(f'No earlier {_e(parts)} mention the people, places or '
                                  'topics in this one yet.')}</div>")
    for i, m in enumerate(said.mentions):
        head = f"<b>{_e(m.part.label)}</b>"
        if m.part.when_text:
            head += f" · {_e(m.part.when_text)}"
        head += f" · {_e(m.subject)}"
        out.append(f"<div style='margin-top:4px'>{head}<br>“{_e(m.sentence[:200])}”<br>"
                   f"<a href='open:{i}'>Open</a> · <a href='insert:{i}'>Insert a callback</a>"
                   "</div>")
    out.append("<div style='margin-top:6px'><b>Promises not yet returned to</b></div>")
    state = _model_state(held)
    if state and state.get("promises") is not None:
        model = state.get("model", "")
        promises = state["promises"]
        line = answer_scores.model_line(project, callbacks.NOTE, model) if model else ""
        out.append(f"<div>{_faint(_e(line or f'Read by the model ({model}).'))}</div>")
        if not promises:
            out.append(f"<div>{_faint('The model found no promise left open.')}</div>")
        issue = bool(model) and answer_scores.model_is_issue(project, callbacks.NOTE, model)
        for i, p in enumerate(promises):
            said_key = (_key(held)[0], _key(held)[1], i)
            who = f"{'⚠ ' if issue else ''}The model ({_e(model)})" + ("" if issue else
                                                                     ", a note")
            row = (f"<div style='margin-top:4px'>{who}: <b>{_e(p.part.label)}</b>"
                   + (f" — {_e(p.about)}" if p.about else "")
                   + f"<br>“{_e(p.sentence[:200])}”<br><a href='popen:{i}'>Open</a>")
            if said_key in _SAID:
                row += " · " + _faint(f"you said {'right' if _SAID[said_key] == 'right' else 'not right'}")
            else:
                row += (f" · <a href='score:{i}:right'>Right</a> · "
                        f"<a href='score:{i}:wrong'>Not right</a>")
            out.append(row + "</div>")
        out.append(f"<div>{_faint('The plain phrases:')}</div>")
    phrases = ", ".join(f"“{x}”" for x in callbacks.PROMISE_PHRASES[:3])
    if said.promises:
        out.append(f"<div>{_faint(f'A scan for phrases such as {_e(phrases)}: open until a '
                                  f'later {_e(_words(project, scope, False))} says what it '
                                  'was about.')}</div>")
        for i, p in enumerate(said.promises):
            out.append(f"<div style='margin-top:4px'><b>{_e(p.part.label)}</b>"
                       + (f" · {_e(p.part.when_text)}" if p.part.when_text else "")
                       + (f" — {_e(p.about)}" if p.about else "")
                       + f"<br>“{_e(p.sentence[:200])}”<br><a href='sopen:{i}'>Open</a>"
                       " · not returned to yet</div>")
    else:
        out.append(f"<div>{_faint(f'None found (a scan for phrases such as {_e(phrases)}).')}"
                   "</div>")
    if said.returned:
        n = len(said.returned)
        back = f"{n} earlier promise{'s' if n != 1 else ''} returned to since."
        out.append(f"<div>{_faint(_e(back))}</div>")
    if getattr(panel, "_said_busy", False):
        out.append(f"<div>{_faint('Asking the model…')}</div>")
    elif _ai_available() and any(p.series for p in said.parts):
        out.append("<div><a href='ask'>Ask the model for the promises left open</a></div>")
    status = getattr(panel, "_said_status", "")
    if status:
        out.append(f"<div>{_faint(_e(status))}</div>")
    return "".join(out)


def _ai_available() -> bool:
    try:
        from src.ui.scorecard_model_run import ai_available
        return ai_available()
    except Exception:
        return False


def on_link(panel: Any, href: str) -> None:
    try:
        if href == LINK:
            _OPEN["open"] = not _OPEN["open"]
            draw(panel)
        elif href.startswith("open:"):
            open_mention(panel, int(href[5:]))
        elif href.startswith("insert:"):
            insert(panel, int(href[7:]))
        elif href.startswith("sopen:"):
            open_promise(panel, int(href[6:]), model=False)
        elif href.startswith("popen:"):
            open_promise(panel, int(href[6:]), model=True)
        elif href == "ask":
            ask(panel)
        elif href.startswith("score:"):
            _, i, said = href.split(":")
            score(panel, int(i), said)
    except Exception as e:                       # never escape a Qt slot
        print(f"[callbacks] {e}")


def _tell(panel: Any, status: str) -> None:
    if _alive(panel):
        panel._said_status = status
        draw(panel)


# ── Open a part ─────────────────────────────────────────────────────────

def _manuscript_editor(ce: Any) -> Any:
    w = ce
    while w is not None:
        if hasattr(w, "manuscript_tree") and hasattr(w, "open_chapter"):
            return w
        try:
            w = w.parent()
        except Exception:
            return None
    return None


def open_part(panel: Any, part: Any, sentence: str = "") -> bool:
    """Open ``part`` in Write (switching manuscripts) on ``sentence``."""
    held = getattr(panel, "_said", None) or {}
    ce = held.get("ce")
    me = _manuscript_editor(ce) if _alive(ce) else None
    tree = getattr(me, "manuscript_tree", None)
    if tree is None or not tree.open_chapter(part.scope, part.chapter_id):
        _tell(panel, f"{part.label} could not be opened here: open it from Write's list.")
        return False
    # The panel may have gone with the chapter it was on: only the new one is used.
    new = getattr(me, "current_chapter_editor", None)
    if sentence and _alive(new) and getattr(getattr(new, "chapter", None), "id", None) == \
            part.chapter_id:
        try:
            from PyQt6.QtGui import QTextCursor
            from src.ai.passage_critique import py_to_qt_index
            text = new.editor.toPlainText()
            at = text.find(sentence)
            if at >= 0:
                cur = QTextCursor(new.editor.document())
                cur.setPosition(py_to_qt_index(text, at))
                cur.setPosition(py_to_qt_index(text, at + len(sentence)),
                                QTextCursor.MoveMode.KeepAnchor)
                new.editor.setTextCursor(cur)
                new.editor.ensureCursorVisible()
        except Exception as e:
            print(f"[callbacks] could not select the sentence: {e}")
    return True


def open_mention(panel: Any, index: int) -> bool:
    said = getattr(panel, "_said_shown", None)
    if said is None or not 0 <= index < len(said.mentions):
        return False
    m = said.mentions[index]
    return open_part(panel, m.part, m.sentence)


def open_promise(panel: Any, index: int, model: bool = False) -> bool:
    held = getattr(panel, "_said", None)
    if not held:
        return False
    if model:
        promises = (_model_state(held) or {}).get("promises") or []
    else:
        said = getattr(panel, "_said_shown", None)
        promises = said.promises if said is not None else []
    if not 0 <= index < len(promises):
        return False
    p = promises[index]
    return open_part(panel, p.part, p.sentence)


# ── Insert a callback ───────────────────────────────────────────────────

def insert(panel: Any, index: int) -> bool:
    """The reminder at the cursor (after a selection, never over it),
    through the editor's ``_replace_span``: one undo step."""
    from src.ai import callbacks
    from src.ai.passage_critique import qt_to_py_index
    said = getattr(panel, "_said_shown", None)
    held = getattr(panel, "_said", None) or {}
    ce = held.get("ce")
    if said is None or not 0 <= index < len(said.mentions):
        return False
    if not _alive(ce) or getattr(getattr(ce, "chapter", None), "id", None) != held.get(
            "chapter_id"):
        _tell(panel, "Open the part in Write to insert a callback.")
        return False
    mark = callbacks.callback_mark(said.mentions[index])
    text = ce.editor.toPlainText()
    cursor = ce.editor.textCursor()
    at = qt_to_py_index(text, max(cursor.position(), cursor.anchor()))
    start, end, replacement = callbacks.insertion(text, at, mark)
    if not ce._replace_span(text, start, end, replacement, TOOL):
        return False
    _tell(panel, f"Inserted {mark}: word it in your own way (Ctrl+Z takes it out).")
    return True


# ── The model ───────────────────────────────────────────────────────────

def ask(panel: Any) -> bool:
    """The model's open promises (the critique model, rule 2), on a worker
    thread. A failure keeps the plain list and says why in one sentence."""
    from src.ai import callbacks
    held = getattr(panel, "_said", None)
    said = getattr(panel, "_said_shown", None)
    if not held or said is None or getattr(panel, "_said_busy", False):
        return False
    project, key = held["project"], _key(held)
    now = callbacks.heard(project, held["scope"], _text_now(held))

    def work():
        from src.ai import task_llm
        from src.models import project_kind as pk
        from src.data import answer_scores
        llm = task_llm.build_critique_llm()
        with pk.as_manuscript(project, held["scope"]):
            found = callbacks.ask_model(llm, project, said, now)
        return {"model": answer_scores.model_name(llm) or "model", "promises": found}

    def done(result, error):
        if not _alive(panel):
            return
        panel._said_busy = False
        if error or result is None:
            panel._said_status = (f"The model couldn't answer ({error or 'no reply'}); the "
                                  "scan's list is unchanged.")
        else:
            _MODEL[key] = {"model": result["model"], "promises": result["promises"]}
            for k in [k for k in _SAID if k[:2] == key]:
                _SAID.pop(k, None)
            panel._said_status = getattr(result["promises"], "read", "") or ""   # X.10
        held_now = getattr(panel, "_said", None)
        if held_now and _key(held_now) == key:
            draw(panel)

    panel._said_busy = True
    draw(panel)
    from src.ui.background import run_background
    panel._said_task = run_background(work, done, owner=panel, label="said before")
    return True


def score(panel: Any, index: int, said: str) -> bool:
    """Right · Not right on the model's note (M.2: ``model:promise|<model>``)."""
    from src.ai import callbacks
    from src.data import answer_scores
    from src.data import check_outcomes as co
    held = getattr(panel, "_said", None)
    if not held:
        return False
    state = _model_state(held) or {}
    promises, model = state.get("promises") or [], state.get("model") or ""
    key = (_key(held)[0], _key(held)[1], index)
    if not model or not 0 <= index < len(promises) or key in _SAID:
        return False
    project = held["project"]
    ok = co.record(project, answer_scores.model_check(callbacks.NOTE, model),
                   co.ACCEPTED if said == "right" else co.NOT_A_PROBLEM,
                   kind=co.kind_now(project, held["scope"]))
    if ok:
        _SAID[key] = said
        draw(panel)
    return ok

