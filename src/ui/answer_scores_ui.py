"""Checks scored from your answers, on screen (piece M.2).

Call lines from the places a flag is answered or shown; the counting is in
``src/data/check_outcomes.py`` and what the figures decide in
``src/data/answer_scores.py``.

* **Fixes counted as right** beyond 4.3's (the card's fix, Fix all): the
  editor's hover card and right-click Replace with (``editor_fixed``), and
  an edit by hand on the words the next-fix card shows (``card_links``
  watches the document). Undo of a counted fix takes its count back
  (``after_fix``), however it was made.
* **The Critique:** each of the Hook report's measures and issues and each
  of a model's notes has **Right** · **Not right** (small links, no box);
  the answer is counted for the open manuscript's kind (and, for a model's
  note, that model) and the line says what you said.
* **The next-fix card:** a check on trial (Hard to say, Could be misheard)
  is offered in a script, quietly, on the card's status line, until the
  writer answers (Try it · No thanks; nothing is stored before); tried,
  its flags say "on trial" with the figure so far; at 20 answers it is
  offered as a full check (four in five right) or turns itself off (below,
  with Keep it on).
* **Revise ▸ Prose Profile ▸ Checks:** each check's figure, in words, under
  its tick box, once it has an answer in this kind.

No new buttons, sections or menu items: links in lines already there.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional, Tuple

from src.data import answer_scores as sc
from src.data import check_outcomes as co


def _alive(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is not None and not sip.isdeleted(obj)
    except Exception:
        return obj is not None


# ── Undo of a counted fix takes its count back ───────────────────────

_pending: Dict[int, List[Tuple[int, Any, str, str, int]]] = {}
_tokens = [0]
_docs: Dict[int, Any] = {}    # token -> its document, until Qt destroys it
_serial = [0]              # counted fixes so far: an edit that was one is not "by hand"


def after_fix(editor: Any, project: Any, check: str, n: int = 1,
              kind: Optional[str] = None) -> None:
    """A fix of ``check`` was just counted ``n`` times: if the writer
    undoes it, take the count back."""
    _serial[0] += 1
    if project is None or not check or n <= 0 or not _alive(editor):
        return
    try:
        doc = editor.document()
        token = doc.property("m2_undo_token")
        if not token:
            _tokens[0] += 1
            token = _tokens[0]
            doc.setProperty("m2_undo_token", token)
            _docs[token] = doc
            # Qt owns the document: sip cannot see it go, so a queued check
            # holding it would touch freed memory (a segfault in the suite,
            # 28 Nov). ``destroyed`` drops it first; checks look it up by token.
            doc.destroyed.connect(lambda *_a, t=token: _forget(t))
            doc.contentsChanged.connect(lambda t=token: _changed(t))
        items = _pending.setdefault(int(token), [])
        items.append((doc.availableUndoSteps(), project, check,
                      co.kind_now(project) if kind is None else kind, n))
        del items[:-20]
    except Exception as e:                       # never in the way of a fix
        print(f"[answer scores] could not watch the undo: {e}")


def _forget(token: int) -> None:
    _docs.pop(token, None)
    _pending.pop(token, None)


def _changed(token: int) -> None:
    from PyQt6.QtCore import QTimer
    QTimer.singleShot(0, lambda: _check_undo(token))   # after the undo stack moves


def _check_undo(token: int) -> None:
    try:                                        # a slot: nothing may escape (rule 7)
        _check_undo_now(token)
    except Exception as e:                       # noqa: BLE001
        print(f"[answer scores] undo check: {e}")


def _check_undo_now(token: int) -> None:
    items = _pending.get(token)
    doc = _docs.get(token)                       # gone once Qt destroyed it
    if not items or doc is None or not _alive(doc):
        return
    undo, redo = doc.availableUndoSteps(), doc.availableRedoSteps()
    if undo == 0 and redo == 0:                  # a new chapter in the document: not an undo
        _pending.pop(token, None)
        return
    keep = []
    for steps, project, check, kind, n in items:
        if undo < steps and redo > 0:
            co.record(project, check, co.ACCEPTED, -n, kind)
        else:
            keep.append((steps, project, check, kind, n))
    _pending[token] = keep


# ── Fixes made outside the card ──────────────────────────────────────

def editor_fixed(editor: Any, error: Any) -> None:
    """The editor's hover card or right-click Replace with: a fix made from
    the flag (4.3 counted only the card's and Fix all)."""
    project = getattr(editor, "_project", None)
    if project is None or error is None:
        return
    try:
        check = co.check_for_error(error)
    except Exception:
        return
    if check and co.record(project, check, co.ACCEPTED):
        after_fix(editor, project, check)


def fixed_everywhere(editor: Any, error: Any, n: int) -> None:
    """Fix all N like this was counted (4.3): watch its undo too."""
    try:
        after_fix(editor, getattr(editor, "_project", None), co.check_for_error(error), n)
    except Exception:
        pass


# ── The next-fix card ────────────────────────────────────────────────

def fixed_on_card(queue: Any, entry: Any) -> None:
    """The card's Accept was counted (4.3): not counted again as an edit by
    hand, and its undo watched."""
    if entry is None:
        return
    done = queue.__dict__.setdefault("_m2_done", set())
    done.add(entry.key)
    try:
        after_fix(queue.cc.ce.editor, getattr(queue.cc, "project", None), entry.check)
    except Exception:
        pass


def _watch(queue: Any, entry: Any) -> None:
    """Count an edit by hand on the flagged words the card shows."""
    queue._m2_shown = entry
    try:
        doc = queue.cc.ce.editor.document()
    except Exception:
        return
    if doc.property("m2_card_watch"):
        return
    doc.setProperty("m2_card_watch", True)
    from src.ui.kept import kept
    doc.contentsChange.connect(kept(
        queue.cc.ce.editor, lambda pos, removed, added: _edited(queue, pos, removed, added)))


def _edited(queue: Any, pos: int, removed: int, added: int) -> None:
    try:                                        # a slot: nothing may escape (rule 7)
        _edited_now(queue, pos, removed, added)
    except Exception as e:                       # noqa: BLE001
        print(f"[answer scores] edit check: {e}")


def _edited_now(queue: Any, pos: int, removed: int, added: int) -> None:
    entry = getattr(queue, "_m2_shown", None)
    try:
        if entry is None or queue.card.fix is None or entry not in queue.entries:
            return
    except Exception:                           # the card went with its window
        return
    s, e = entry.item.start, entry.item.end
    hit = (pos < e and pos + removed > s) if removed else (s < pos < e)
    if not hit or entry.key in queue.__dict__.setdefault("_m2_done", set()):
        return
    from PyQt6.QtCore import QTimer
    at = _serial[0]
    QTimer.singleShot(0, lambda: _by_hand(queue, entry, at))   # after a counted fix, if one


def _by_hand(queue: Any, entry: Any, at: int = -1) -> None:
    try:                                        # a slot: nothing may escape (rule 7)
        _by_hand_now(queue, entry, at)
    except Exception as e:                       # noqa: BLE001
        print(f"[answer scores] edit count: {e}")


def _by_hand_now(queue: Any, entry: Any, at: int = -1) -> None:
    done = queue.__dict__.setdefault("_m2_done", set())
    if entry.key in done or (at >= 0 and _serial[0] != at):   # Accept, Fix all, Replace with
        return
    done.add(entry.key)
    co.record(getattr(queue.cc, "project", None), entry.check, co.ACCEPTED)



def _ticked(queue: Any) -> Optional[set]:
    from src.ui import check_outcomes_ui
    return check_outcomes_ui._ticked(queue)


def _set_ticked(queue: Any, kind: str, on: bool) -> None:
    """The ✓ Checks ▾ tick box (remembered per project), as Switch it off
    uses it."""
    act = (getattr(queue.cc.ce, "_style_check_actions", None) or {}).get(kind)
    if act is not None:
        act.setChecked(on)


def _name(kind: str) -> str:
    return html.escape(co.label_of(sc.trial_check(kind)))


def card_links(queue: Any, entry: Any) -> str:
    """The card's status line: a trial's figure, its verdict at 20 answers,
    and the offer of a trial (once in a session)."""
    project = getattr(queue.cc, "project", None)
    if entry is not None:
        _watch(queue, entry)
    if project is None:
        return ""
    out = ""
    for kind in sc.TRIALS:
        due = sc.trial_due(project, kind)
        right, answered = sc.trial_counts(project, kind)
        if due == sc.OFF:                       # it turns itself off; the writer can keep it
            sc.set_state(project, kind, sc.OFF)
            _set_ticked(queue, kind, False)
            out += (f"<br>“{_name(kind)}” was right {right} of {answered} in your scripts, "
                    "below four in five, so it is off again. "
                    f"<a href='keep-on:{kind}'>Keep it on</a>")
        elif due == sc.FULL:                    # offered until the writer answers
            out += (f"<br>“{_name(kind)}” was right {right} of {answered} in your scripts: "
                    f"<a href='full-on:{kind}'>Keep it as a full check</a> · "
                    f"<a href='try-off:{kind}'>Switch it off</a>")
    if entry is not None and entry.check.startswith("style:") \
            and sc.trial_state(project, entry.check[6:]) == sc.ON:
        right, answered = sc.trial_counts(project, entry.check[6:])
        out += f" · on trial: right {right} of {answered} so far (20 answers decide)"
    ticked = _ticked(queue)
    for kind in sc.TRIALS:                      # one offer at a time, until answered
        if not sc.could_try(project, kind, ticked):
            continue
        try:
            from src.models import project_kind as pk
            unit = pk.word(project, "chapter")
        except Exception:
            unit = "script"
        out += (f"<br>Try “{_name(kind)}” on this {html.escape(unit)}? It runs as notes until "
                f"you have answered 20 of its flags. <a href='try-on:{kind}'>Try it</a> · "
                f"<a href='try-no:{kind}'>No thanks</a>")
        break
    return out


LINKS = ("try-on:", "try-no:", "try-off:", "full-on:", "keep-on:")


def on_link(queue: Any, href: str) -> str:
    """A trial's links on the card; the status line's message."""
    action, _, kind = href.partition(":")
    project = getattr(queue.cc, "project", None)
    if project is None or kind not in sc.TRIALS:
        return ""
    name = co.label_of(sc.trial_check(kind))
    if action == "try-on":
        sc.start(project, kind)
        _set_ticked(queue, kind, True)
        return (f"“{name}” is on as a trial: its flags are notes on this card until you have "
                "answered 20 of them. Get feedback on the chapter to see them.")
    if action == "try-no":
        sc.set_state(project, kind, sc.DECLINED)
        return f"“{name}” stays off. Tick it in Checks ▾ ▸ Style checks to try it later."
    if action == "full-on":
        sc.set_state(project, kind, sc.FULL)
        _set_ticked(queue, kind, True)
        return f"“{name}” is a full check now."
    if action == "try-off":
        sc.set_state(project, kind, sc.OFF)
        _set_ticked(queue, kind, False)
        return f"“{name}” is off. Tick it in Checks ▾ ▸ Style checks to bring it back."
    if action == "keep-on":
        sc.set_state(project, kind, sc.KEPT)
        _set_ticked(queue, kind, True)
        return f"“{name}” stays on, as you asked."
    return ""


# ── The Critique: Right · Not right ──────────────────────────────────

def scored_check(section: Any, text: str) -> str:
    """The check a report line is scored under ("" for an unscored line)."""
    from src.ai import hook_report
    model = str((getattr(section, "metrics", None) or {}).get("model", "") or "")
    for prefix, note in (("The model: no hook", "hook"),
                         ("The model: the ending doesn't keep", "kept"),
                         ("The model: may need a source", "claim")):
        if text.startswith(prefix):
            return sc.model_check(note, model) if model else ""
    from src.ai import emotion_report                        # C.3: the Emotion report
    if text.startswith(emotion_report.MODEL_PREFIX):
        return sc.model_check(emotion_report.NOTE, model) if model else ""
    if text.startswith(emotion_report.SCAN_PREFIX):
        return sc.model_check(emotion_report.NOTE, "scan")
    rt = getattr(section, "report_type", None)
    if str(getattr(rt, "value", rt)) != str(getattr(hook_report.KIND, "value", hook_report.KIND)):
        return ""
    flag = hook_report.flag_of(text)
    return f"hook:{flag}" if flag else ""


def _state(widget: Any) -> Dict[str, Any]:
    return widget.__dict__.setdefault("_m2", {"index": {}, "items": [], "said": {}})


def links(widget: Any, section: Any, text: str) -> str:
    """" Right · Not right" after a scored line (or what was said)."""
    try:
        check = scored_check(section, text)
    except Exception:
        return ""
    if not check:
        return ""
    from src.ui.ui_kit import PALETTE
    st = _state(widget)
    key = (check, getattr(section, "chapter_title", ""), text)
    said = st["said"].get(key)
    if said:
        return (f" <span style='color:{PALETTE['ink_soft']};font-size:11px'>"
                f"· you said {'right' if said == 'right' else 'not right'}</span>")
    if key not in st["index"]:
        st["index"][key] = len(st["items"])
        st["items"].append((key, getattr(section, "report_type", None)))
    i = st["index"][key]
    return (f" <span style='font-size:11px'><a href='score:{i}:right' title='Right: count it "
            f"as right for this check'>Right</a> · <a href='score:{i}:wrong' title='Not right: "
            f"count it as wrong for this check'>Not right</a></span>")


def on_critique_link(widget: Any, url: str) -> None:
    """``score:<i>:right|wrong`` from a report."""
    st = _state(widget)
    try:
        _s, i, said = url.split(":")
        key, report_type = st["items"][int(i)]
    except (ValueError, IndexError):
        return
    project = getattr(widget, "project", None)
    check = key[0]
    if project is None or key in st["said"]:
        return
    if not co.record(project, check, co.ACCEPTED if said == "right" else co.NOT_A_PROBLEM):
        return
    st["said"][key] = said
    line = sc.figure(project, check) or ""
    tab = (getattr(widget, "_report_tabs", None) or {}).get(report_type)
    if tab is None:
        return
    browser, sections, report, rating_bar = tab
    try:
        pos = browser.verticalScrollBar().value()
        browser.setHtml(widget._format_report_tab_html(report_type, sections, report))
        browser.verticalScrollBar().setValue(pos)
        rating_bar.set_status(f"Counted as {'right' if said == 'right' else 'not right'}: "
                              f"{sc.label(check)}, {line}.", ok=True)
    except Exception as e:                      # the window may have gone
        print(f"[answer scores] could not redraw the report: {e}")


# ── Revise ▸ Prose Profile ▸ Checks ──────────────────────────────────

def fill_figures(row: Any) -> None:
    """Each check's figure under its tick box, and the other scored checks
    below; nothing for a check (or a project) with no answers."""
    project = row.project
    for name, lab in getattr(row, "figures", {}).items():
        line = sc.figure(project, name) if project is not None else ""
        lab.setText(line)
        lab.setVisible(bool(line))
    others = sc.other_figures(project) if project is not None else []
    text = "<br>".join(f"{html.escape(n, False)}: {html.escape(f, False)}" for n, f in others)
    for lab in (getattr(row, "others_head", None), getattr(row, "others", None)):
        if lab is not None:
            lab.setVisible(bool(others))
    if getattr(row, "others", None) is not None:
        row.others.setText(text)
