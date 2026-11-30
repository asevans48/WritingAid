"""Say it aloud's card in Details (piece C.13), drawn inside C.1's card
(``tests_cards.card_html``): the same heading ("Say it aloud · … · Scan"),
date and Go to as every other test (T4).

* **What it read:** the spoken lines only (a Novel), the passage as it is
  heard (a script), or every paragraph (an article), with how many lines,
  words and how long they take aloud at the project's pace; a Novel's tick
  **☐ Read the narration too (for an audiobook)**, remembered for the
  session, reads the card again with the rest.
* **Each line that trips:** its speaker, the line with Go to, how long it
  takes to say; under it each finding in the check's own words, with Go to
  where it is part of the line, and **Right · Not right**, counted under the
  ear check's own name (the page's count, M.2).
* **The longest stretch without a breath** (the longest sentence), and **per
  speaker** how many of their lines trip.
* **🔊 Read it aloud:** the toolbar's Read Aloud on these words (it selects
  them first), and the line saying where the findings come from.

Links, not buttons. Nothing here changes the text, a tick or a mark.
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.ai import character_prompts as cp
from src.ai import say_aloud as sa

LINKS = frozenset({"aloudnarr", "aloudgo", "aloudread"})
SHOWN = 30                          # lines that trip, shown; the rest are counted


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _plural(n: int, word: str, many: str = "") -> str:
    return f"{n} {word if n == 1 else (many or word + 's')}"


def _read_line(res: Dict[str, Any]) -> str:
    tc = _tc()
    mode = res.get("reads")
    n, words = int(res.get("lines", 0) or 0), int(res.get("words", 0) or 0)
    if mode == sa.SPOKEN and not res.get("narration"):
        what = "Reads the spoken lines only"
    elif mode == sa.SPOKEN:
        what = "Reads the spoken lines and the narration, as an audiobook would"
    elif mode == sa.HEARD:
        what = "Reads the words as they are heard (cues, speaker labels and headings left out)"
    else:
        what = "Reads every paragraph, as it would be read aloud"
    line = tc._e(what)
    if words:
        unit = "line" if mode != sa.ALL else "paragraph"
        line += tc._e(f": {_plural(n, unit)}, {_plural(words, 'word')}, about "
                      f"{sa.fmt(int(res.get('seconds', 0) or 0))} aloud at "
                      f"{res.get('pace', 150)} words a minute.")
    else:
        line += "."
    if mode == sa.SPOKEN:
        box = "☑" if res.get("narration") else "☐"
        line += " " + tc._small_link(f"aloudnarr:{res['_id']}", f"{box} {sa.NARRATION_TICK}",
                                     "Read the narration as well as the spoken lines, for an "
                                     "audiobook; remembered for this session")
    return line


def _scored(panel: Any, res: Dict[str, Any], note: str, check: str) -> str:
    """Right · Not right, counted for the ear check itself (like fixing its
    mark on the page, or "Not a problem")."""
    tc = _tc()
    said = panel._tests_said.get((res["_id"], note))
    if said in ("right", "wrong"):
        return " " + tc._faint("· you said " + ("right" if said == "right" else "not right"))
    name = sa._label(check)
    return (" <span style='font-size:10px'>"
            + tc._small_link(f"score:{res['_id']}:{note}:right", "Right",
                             f"Right: counted for the check “{name}”, as fixing its mark on "
                             "the page is")
            + " · "
            + tc._small_link(f"score:{res['_id']}:{note}:wrong", "Not right",
                             f"Not right: counted for the check “{name}”, as “Not a problem” "
                             "on its mark is")
            + "</span>")


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    out = [_read_line(res)]
    items = res.get("items") or []
    for i, item in enumerate(items[:SHOWN]):
        who = item.get("speaker") or ""
        head = (f"<b>{tc._e(who)}</b>: " if who else "") + tc._go(res, f"{i}:q", item.get("line"))
        head += tc._faint(tc._e(f" · {_plural(int(item.get('words', 0) or 0), 'word')}, "
                                f"{sa.fmt(int(item.get('seconds', 0) or 0))} aloud"))
        out.append(head)
        for j, trip in enumerate(item.get("trips") or []):
            line = (f"&nbsp;&nbsp;<b>{tc._e(trip.get('words'))}</b>: "
                    f"{tc._e(trip.get('message'))}")
            if (trip.get("start"), trip.get("end")) != (item.get("start"), item.get("end")) \
                    and trip.get("quote"):
                line += " " + tc._faint("“" + tc._e(cp._clip(trip["quote"], 60)) + "”") + " " \
                    + tc._small_link(f"aloudgo:{res['_id']}:{i}:{j}", "Go to",
                                     "Select these words in the text")
            line += _scored(panel, res, f"{i}.{j}", trip.get("check", ""))
            out.append(line)
    if len(items) > SHOWN:
        out.append(tc._faint(f"{len(items) - SHOWN} more lines trip."))
    if not items and res.get("lines"):
        out.append("Nothing trips: every line can be said in one breath, and none is hard to "
                   "say or to follow by ear.")
    longest = res.get("longest")
    if longest and longest.get("words"):
        who = longest.get("speaker") or ""
        out.append("The longest stretch without a breath: "
                   + tc._e(f"{_plural(int(longest['words']), 'word')}, about "
                           f"{sa.fmt(int(longest.get('seconds', 0) or 0))}"
                           + (f" ({who})" if who else "") + " ")
                   + tc._faint("“" + tc._e(cp._clip(longest.get("quote"), 60)) + "”") + " "
                   + tc._small_link(f"aloudgo:{res['_id']}:longest", "Go to",
                                    "Select these words in the text"))
    speakers = res.get("speakers") or []
    if speakers and res.get("reads") != sa.ALL:
        bits = []
        for s in speakers:
            unit = ("paragraph" if s.get("name") == sa.NARRATION else "line")
            bits.append(f"{tc._e(s.get('name'))} {int(s.get('trip', 0))} of "
                        f"{tc._e(_plural(int(s.get('lines', 0)), unit))}")
        out.append("Lines that trip, per speaker: " + " · ".join(bits))
    out.append(tc._faint("Hear it: ") + tc._small_link(
        f"aloudread:{res['_id']}", "🔊 Read it aloud",
        "Read it aloud: the toolbar's Read Aloud, on these words (it selects them first)"))
    out.append(tc._faint(tc._e(
        "The checks for the ear, with no model: the same in every tier. They run here whether "
        "or not they are ticked in ✓ Checks ▾, and add no mark to the page. On the marked "
        f"scripts, {sa.figure()}.")))
    return out


def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    tc = _tc()
    ce = tc._ce(panel)
    if what == "aloudnarr":
        sa.set_narration(not res.get("narration"))
        if ce is not None:
            from src.ui import tests_tab
            tests_tab.retry(ce, res)
    elif what == "aloudgo":
        if len(parts) > 2 and parts[2] == "longest":
            span = res.get("longest") or {}
        else:
            try:
                span = res["items"][int(parts[2])]["trips"][int(parts[3])]
            except (ValueError, KeyError, IndexError, TypeError):
                return
        tc.go_to(panel, {"_id": res["_id"], "items": [span]}, "0:q")
    elif what == "aloudread" and ce is not None:
        read_aloud(panel, ce, res)


def read_aloud(panel: Any, ce: Any, res: Dict[str, Any]) -> bool:
    """Select the words the card read and start the toolbar's Read Aloud
    (``_tts_speak_chapter``: it reads the highlight, as Read Aloud does)."""
    from src.ai import character_tests as ct
    tc = _tc()
    text = ce.editor.toPlainText()
    a, b = res.get("start", -1), res.get("end", -1)
    if not (0 <= a < b <= len(text)) or not ct.is_current(res, text):
        panel._tests_said[(res["_id"], "status")] = "The text has changed since this was read."
        tc.draw(panel)
        return False
    from PyQt6.QtGui import QTextCursor
    from src.ai.passage_critique import py_to_qt_index
    cursor = QTextCursor(ce.editor.document())
    cursor.setPosition(py_to_qt_index(text, a))
    cursor.setPosition(py_to_qt_index(text, b), QTextCursor.MoveMode.KeepAnchor)
    ce.editor.setTextCursor(cursor)
    speak = getattr(ce, "_tts_speak_chapter", None)
    if callable(speak):
        speak()
        return True
    return False
