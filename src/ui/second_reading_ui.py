"""**Ask another model ▾** on a Tests card (piece L.4).

A model's card in the Companion's Reports view ends with the link **Ask
another model ▾** when a second model is set up (a downloaded model, a
task's server, an online model with a key, or the one in Settings, without
the one that made the card). It lists them; choosing one runs the same test
on the same words with that model, at that model's own prompt size (L.3)
and fitted to its own context (L.7). The Tests tab's model is not changed
(Change… does that).

The two readings then share one card: the larger model's first (L5), the
other under **Also read by ‹model› ▾**, each headed with its own model and
what it read. A line where they differ ends "· differs: ‹other› says …";
a note both made ends "· two models say" (L7). Right · Not right on a
shared note counts once for each model, under each name (M.2); agreement
alone counts nothing.

An on-device second model waits for the first to be let go (M.1) and the
running card says so; a server or online model needs no wait. A second
model that fails leaves the first card as it was, with one sentence (T3).
An online model is asked only by this click, on these words (L6). With no
second model set up the link is absent; with no model at all nothing
changes (T1). Links, not buttons: no count rises (rule 13).
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import second_reading as sr

ONE_AT_A_TIME = "One test at a time: wait for this one, or Cancel it."
TEXT_CHANGED = ("The text has changed since this was read: run the test again, then ask "
                "another model.")
RUN_AGAIN = "Run the test again, then ask another model."


def _e(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


# ── The link and its menu ──────────────────────────────────────────────

def group_of(res: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The reading and the others shown with it."""
    return [res] + list(res.get("_also") or [])


def link(res: Dict[str, Any]) -> str:
    """The card's last row, or "" when no second model is set up, or this
    is not a model's reading (T1)."""
    if res.get("by") != ct.MODEL or res.get("notice") or res.get("_under") or "_id" not in res:
        return ""
    try:
        if not sr.others(group_of(res)):
            return ""
    except Exception as e:
        print(f"[second reading] {e}")
        return ""
    return (f"<a href='another:{res['_id']}' title='{_e(sr.ASK_ANOTHER)}: the same test on "
            f"the same words with a second model, shown beside this one'>"
            f"{_e(sr.ASK_ANOTHER)}</a>")


def menu_for(panel: Any, res: Dict[str, Any]):
    """The menu of other models (built, not shown)."""
    from PyQt6.QtWidgets import QMenu
    menu = QMenu(panel)
    menu.setObjectName("askAnotherMenu")
    menu.setToolTipsVisible(True)
    heads = {"settings": "", "device": "Downloaded", "server": "Task servers",
             "online": "Online"}
    last = None
    for other in sr.others(group_of(res)):
        if other.where != last and heads.get(other.where):
            menu.addSection(heads[other.where])
        last = other.where
        act = menu.addAction(other.display)
        act.setToolTip(f"{other.display}: {other.tip}" if other.tip else other.display)
        act.triggered.connect(lambda _=False, o=other, p=panel, r=res: _chosen(p, r, o))
    return menu


def _chosen(panel: Any, res: Dict[str, Any], other: Any) -> None:
    try:
        from src.ui import tests_cards
        ce = tests_cards._ce(panel)
        if ce is not None:
            ask(ce, res, other)
    except Exception as e:                        # never escape a slot
        print(f"[second reading] {e}")


def offer(panel: Any, res: Dict[str, Any]) -> None:
    """The link was clicked: the menu, at the pointer."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QCursor
    menu = menu_for(panel, res)
    if menu.isEmpty():
        menu.deleteLater()
        return
    menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
    menu.popup(QCursor.pos())


# ── Asking ─────────────────────────────────────────────────────────────

def request_for(ce: Any, res: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], str]:
    """(the same test on the same words, or None and why not)."""
    from src.ui import tests_tab
    text = ce.editor.toPlainText()
    if not ct.is_current(res, text):
        return None, TEXT_CHANGED
    request = res.get("_request")
    kind = res.get("kind")
    if request:
        request = {k: v for k, v in request.items() if k != "second"}
    else:                                           # a kept reading, opened again
        a, b = res.get("start", -1), res.get("end", -1)
        if kind == ct.TEST or a is None or b is None or a < 0 or b <= a:
            return None, RUN_AGAIN
        title = getattr(getattr(ce, "chapter", None), "title", "") or ""
        request = {"kind": kind, "character": None, "emotion": "", "situation": "",
                   "passage": cp.Passage(text[a:b], a, bool(res.get("at_cursor")), title)}
    if kind in tests_tab.SCENE_KINDS:
        request["text"] = text
    return request, ""


def ask(ce: Any, res: Dict[str, Any], other: Any) -> bool:
    """The same test on the same words with ``other`` (an ``Other`` or a
    ``Choice``). The Tests tab's model is not changed."""
    from src.ui import tests_cards, tests_tab
    row = getattr(ce, "tests_row", None)
    if row is not None and row.task is not None:
        tests_cards.say(ce, ONE_AT_A_TIME)
        return False
    request, why = request_for(ce, res)
    if request is None:
        _on_card(ce, res, why)
        return False
    choice = getattr(other, "choice", other)
    choice = ct.Choice(choice.name, choice.spec, sr.SECOND)
    device = sr.on_device(choice.spec)
    if device:                                      # M.1: one on-device model at a time
        ct.let_go_of_other_model()
    request["second"] = {"of": res, "beside": sr.short(res), "on_device": device}
    tests_tab._start(ce, row, choice, request)
    return True


def why(name: str, error: Any = None, timed_out: bool = False, unbuilt: bool = False) -> str:
    """T3's one sentence for a second reading that was not made."""
    said = ct.why_failed(name, error, timed_out=timed_out, unbuilt=unbuilt)
    said = said.replace(": here is what the app can show without it.", ".")
    said = said.replace(" Here is what the app can show without it.", "").strip()
    return f"{said.rstrip('.')}, so there is no second reading."


def landed(ce: Any, chosen: Any, request: Dict[str, Any], res: Any, error: str,
           unbuilt: bool = False) -> None:
    """The second model's answer (on the GUI thread)."""
    from src.ui import tests_cards, tests_tab
    if error or not isinstance(res, dict) or res.get("by") != ct.MODEL:
        if not error and isinstance(res, dict):
            sentence = (f"{ct.short_name(chosen.name) or 'The model'} gave no reading of "
                        "these words, so there is no second reading.")
        else:
            sentence = why(chosen.name, tests_tab._Error(error or ""), unbuilt=unbuilt)
        failed(ce, request, sentence)
        return
    res["_request"] = {k: v for k, v in request.items() if k != "second"}
    res["_spec"] = chosen.spec
    ct.store(ce.project, res)
    from src.ui import test_result_card
    test_result_card._SHOWN["also"].add(sr.group_key(res))   # shown open the first time
    tests_cards.add(ce, res)


def failed(ce: Any, request: Dict[str, Any], sentence: str) -> None:
    first = (request.get("second") or {}).get("of")
    _on_card(ce, first, sentence)


def _on_card(ce: Any, res: Optional[Dict[str, Any]], sentence: str) -> None:
    """One sentence at the foot of the reading's card (else the status)."""
    from src.ui import tests_cards
    panel = tests_cards._panel(ce)
    if panel is None or not hasattr(panel, "_tests"):
        return
    if res is not None and "_id" in res and any(r is res for r in panel._tests):
        panel._tests_said[(res["_id"], "status")] = sentence
        tests_cards.draw(panel)
        tests_cards.reveal(ce)
    else:
        tests_cards.say(ce, sentence)


# ── The marks on a card's lines ────────────────────────────────────────

def mark_html(mark: Any) -> str:
    from src.ui.seen import word_ink
    colour = word_ink("warning_ink") if mark.state == sr.DIFFERS else word_ink("ink_faint")
    return f" <span style='color:{colour}'>· {_e(mark.words)}</span>"


def insert_mark(line: str, piece: str) -> str:
    """``piece`` after the line's words, before its actions (so the row
    still puts Go to · Right · Not right at its end)."""
    from src.ui import test_result_card as trc
    for rx in (trc._ACTS_SPAN, trc._SAID, trc._END_LINKS):
        m = rx.search(line)
        if m:
            return line[:m.start()] + piece + line[m.start():]
    return line + piece


def mark_lines(res: Dict[str, Any], lines: List[str]) -> List[str]:
    """Each note's mark on the first line that holds it (a line both
    differs and agrees on says differs)."""
    marks = res.get("_marks") or []
    if not marks:
        return lines
    from src.ui.test_result_card import plain
    plains = [plain(l).lower() for l in lines]
    chosen: Dict[int, Any] = {}
    for note, mark in marks:
        f = (note.finder or "").lower()
        if not f:
            continue
        at = next((i for i, p in enumerate(plains)
                   if (p.startswith(f) if note.starts else f in p)), None)
        if at is None:
            continue
        now = chosen.get(at)
        if now is None or (now.state == sr.SAME and mark.state == sr.DIFFERS):
            chosen[at] = mark
    out = list(lines)
    for i, mark in chosen.items():
        out[i] = insert_mark(out[i], mark_html(mark))
    return out


def also_words(res: Dict[str, Any]) -> str:
    """"Also read by Gemma 4": the other reading's own heading (L4)."""
    return f"{sr.ALSO_READ} {sr.short(res)}"


def also_detail(res: Dict[str, Any]) -> str:
    """What it read, when it read less (L.7), and when."""
    from src.ui.test_result_card import when
    return " · ".join(b for b in (res.get("read") or "", when(res)) if b)
