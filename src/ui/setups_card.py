"""Setups and payoffs' card in Details (piece C.18), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and Go to as
every other test (T4).

* **With a model** (prompt 20): **Sets up** (each with Go to, its kind, what
  a reader will expect, and where it returns, as the app found it: "returns
  in chapter 9", or "not returned to in what has been read", a question with
  Right · Not right · Meant); **Pays off** (each with the earlier setup it
  answers, and Open for that chapter).
* **From the book check**: the setups and payoffs the chapter's digest
  recorded in these words, when it is current, with no new call, and **Ask
  <model> about these lines**.
* **Without a model**: the scan's named things: **Only here** (a note with
  Right · Not right · Meant, counted under "scan"), **Returns here** ("first
  in chapter 2", Open), **Comes back later** ("again in chapter 9", Open); a
  part below two in five is not shown (T6); what a model adds (T5).
* **A series**: the promises made here (G.18's phrases), with where they
  are returned to, and the earlier promises these words return to.
* **The link**: **Open Setups never paid off** (the Critique, the whole
  manuscript's row).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.ai import character_tests as ct
from src.ai import prompts_setups as ps
from src.ai import setups_payoffs as sp

LINKS = frozenset({"setupsgo", "setupsbook", "setupsask", "setupsopen"})
OPEN_REPORT = "Open Setups never paid off"
HEADS = {"only": "Only here", "returns": "Returns here", "later": "Comes back later"}
HEAD_TIPS = {"only": "named in no other {word}", "returns": "first met in an earlier {word}",
             "later": "mentioned again in a later {word}"}


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _project_chapter(panel: Any):
    ce = _tc()._ce(panel)
    if ce is None:
        return None, None
    return getattr(ce, "project", None), getattr(ce, "chapter", None)


def _items(res: Dict[str, Any], field: str):
    return [(i, it) for i, it in enumerate(res.get("items") or []) if it.get("field") == field]


def _meant(panel: Any, res: Dict[str, Any], note: str) -> str:
    """Right · Not right · Meant (left open on purpose)."""
    tc = _tc()
    links = tc._scored(panel, res, note)
    if panel._tests_said.get((res["_id"], note)) in ("right", "wrong", "meant"):
        return links
    return links.replace("</span>", " · " + tc._small_link(
        f"score:{res['_id']}:{note}:meant", "Meant", "Meant: left open on purpose") + "</span>",
        1)


def _open(res: Dict[str, Any], i: int, which: str, label: str) -> str:
    return _tc()._small_link(f"setupsgo:{res['_id']}:{i}:{which}", "Open",
                             f"Open {label} and select the words there")


def book_of(panel: Any, res: Dict[str, Any], text: str) -> Optional[Dict[str, Any]]:
    """The book check's reading of these words: the run's own, or (a kept
    reading) read again, kept in memory with the card."""
    if "_book" in res:
        return res["_book"]
    project, chapter = _project_chapter(panel)
    words = _words(panel, res)
    book = None
    if chapter is not None and words and text:
        from src.ai import character_prompts as cp
        _earlier, later = sp.parts(project, chapter)
        book = sp.from_digest(project, cp.Passage(words, res.get("start", 0) or 0), chapter,
                              text, later)
    res["_book"] = book
    return book


def _words(panel: Any, res: Dict[str, Any]) -> str:
    from src.ui import cold_card
    return cold_card.words_of(panel, res)


# ── The parts ──────────────────────────────────────────────────────────

def _ahead_line(panel: Any, res: Dict[str, Any], i: int, ahead: Dict[str, Any], note: str,
                project: Any, scored: bool = True) -> str:
    tc = _tc()
    e, faint = tc._e, tc._faint
    said = sp.ahead_words(ahead, project)
    if ahead.get("in"):
        return (f" → {e(said)} " + _open(res, i, "ahead", ahead["in"]))
    if sp.open_question(ahead):
        line = f" → {e(said)}: " + e("is it paid off later, or left open on purpose?")
        if scored:
            line += faint(" (a question)") + _meant(panel, res, note)
        return line
    return " → " + faint(e(said))


def _model_lines(panel: Any, res: Dict[str, Any], project: Any, word: str) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out: List[str] = []
    setups = _items(res, "setup")
    if setups:
        out.append("<b>Sets up</b>:")
    elif res.get("setup_none"):
        out.append("<b>Sets up</b>: " + e("nothing new, the model says."))
    for i, it in setups:
        kind = (it.get("type") or "").lower()
        out.append(f"&nbsp;&nbsp;Paragraph {it.get('para')}: " + tc._go(res, f"{i}:q",
                                                                       it.get("quote", ""))
                   + (f" — {e(kind)}" if kind else "")
                   + (f": {e(it['expect'])}" if it.get("expect") else "")
                   + _ahead_line(panel, res, i, it.get("ahead") or {}, f"s{i}", project))
    payoffs = _items(res, "payoff")
    if payoffs:
        out.append("<b>Pays off</b>:")
    for i, it in payoffs:
        er = it.get("earlier") or {}
        how = "partly" if it.get("how") == ps.PARTLY else "fully"
        out.append(f"&nbsp;&nbsp;Paragraph {it.get('para')}: " + tc._go(res, f"{i}:q",
                                                                       it.get("quote", ""))
                   + f" — {e(how)}: " + e(er.get("what", ""))
                   + faint(e(f" ({er.get('label', '')})"))
                   + (" " + _open(res, i, "earlier", er.get("label") or f"that {word}")
                      if er.get("id") and er.get("quote") else ""))
    given = res.get("given", 0)
    if not payoffs:
        if given:
            out.append("<b>Pays off</b>: " + e(f"none of the {given} earlier setup"
                                               f"{'s' if given != 1 else ''} the book check "
                                               "recorded, the model says."))
        else:
            out.append(faint(e(f"No earlier setups to pay off: the book check records them when "
                               f"it reads each {word} with a model (Revise ▸ Critique).")))
    elif given:
        out.append(faint(e(f"Asked against {given} earlier setup{'s' if given != 1 else ''} the "
                           "book check recorded and has not seen paid off.")))
    if res.get("bad_number"):
        n = res["bad_number"]
        out.append(faint(e(f"{n} payoff{'s' if n != 1 else ''} named a setup not in the list "
                           "(dropped).")))
    if res.get("compact"):
        out.append(faint(e(f"Up to {ps.SETUPS_MAX_COMPACT} setups and {ps.EARLIER_MAX_COMPACT} "
                           "earlier ones (the short prompt for an on-device model).")))
    return out


def _scan_lines(panel: Any, res: Dict[str, Any], project: Any, word: str) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out: List[str] = []
    if res.get("scan_on"):
        any_item = False
        for part in ps.PARTS:
            if not ps.part_meets(part):
                out.append(faint(e(f"Not shown: things {ps.PART_WORDS[part]} (below two in five "
                                   "on the marked samples).")))
                continue
            got = _items(res, part)
            if not got:
                continue
            any_item = True
            out.append(f"<b>{e(HEADS[part])}</b> "
                       + faint(e(f"({HEAD_TIPS[part].format(word=word)}; a scan):")))
            for i, it in got:
                line = "&nbsp;&nbsp;" + tc._go(res, f"{i}:q", it.get("label") or it.get("quote"))
                if part == "only":
                    line += faint(e(" — only here")) + _meant(panel, res, f"o{i}")
                else:
                    if it.get("first"):
                        line += (f" — first in {e(it['first'])} "
                                 + _open(res, i, "first", it["first"]))
                    if it.get("again"):
                        line += (f" — again in {e(it['again'])} "
                                 + _open(res, i, "again", it["again"]))
                out.append(line)
        if not any_item:
            out.append(e("No name or thing here that the scan follows (a name, or a thing named "
                         "twice or more)."))
    else:
        out.append(faint(e("The scan is not shown (below two in five on the marked "
                           "samples).")))
    out.append(faint(e(sp.SCAN_CANNOT)))
    if res.get("by") == ct.SCAN:
        out.append(faint(e(ct.SCAN_LINE + " It finds names and things, not questions or "
                           f"threats ({res.get('figure') or ps.scan_figure()}).")))
    return out


def _book_lines(panel: Any, res: Dict[str, Any], book: Dict[str, Any], project: Any,
                head: bool = True) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out: List[str] = []
    if head:
        out.append("<b>The book check recorded here</b>"
                   + (faint(e(f" ({book['short']})")) if book.get("short") else "") + ":")
    for j, s in enumerate(book.get("setups") or []):
        line = (f"&nbsp;&nbsp;Sets up: {e(s.get('what', ''))} “{e(s.get('quote', '')[:90])}” "
                + tc._small_link(f"setupsbook:{res['_id']}:s{j}", "Go to",
                                 "Select these words in the text"))
        ahead = s.get("ahead") or {}
        if ahead.get("in"):
            line += f" → {e(sp.ahead_words(ahead, project))} " + tc._small_link(
                f"setupsgo:{res['_id']}:s{j}:book", "Open", f"Open {ahead['in']}")
        else:
            line += " → " + faint(e(sp.ahead_words(ahead, project)))
        out.append(line)
    for j, s in enumerate(book.get("payoffs") or []):
        out.append(f"&nbsp;&nbsp;Pays off: {e(s.get('what', ''))} “{e(s.get('quote', '')[:90])}” "
                   + tc._small_link(f"setupsbook:{res['_id']}:p{j}", "Go to",
                                    "Select these words in the text"))
    return out


def _promise_lines(panel: Any, res: Dict[str, Any], project: Any) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out: List[str] = []
    back = _items(res, "back")
    here = _items(res, "promise")
    if not (back or here):
        return out
    out.append("<b>Promises</b> " + faint(e("(the plain phrases: “more on that later”, “next "
                                            "week”…)")) + ":")
    for i, it in back:
        out.append(f"&nbsp;&nbsp;Returns to a promise from {e(it.get('label', ''))}: "
                   f"“{e(it.get('quote', '')[:90])}” " + _open(res, i, "back", it.get("label", "")))
    for i, it in here:
        out.append("&nbsp;&nbsp;Promised here: " + tc._go(res, f"{i}:q", it.get("quote", ""))
                   + _ahead_line(panel, res, i, it.get("ahead") or {}, f"p{i}", project,
                                 scored=False))
    return out


def lines(panel: Any, res: Dict[str, Any], text: str = "") -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    project, chapter = _project_chapter(panel)
    scope = sp.scope_of(project, chapter) if chapter is not None else None
    word = sp.chapter_word(project, scope)
    out: List[str] = []
    book = book_of(panel, res, text)
    if res.get("from_book"):
        out.append(faint(e(f"From the book check: its outline of this {word} as it is now, with "
                           "no new reading.")))
        if book:
            out += _book_lines(panel, res, book, project, head=False)
        chosen = ct.choice()
        name = (chosen.short or chosen.name) if chosen is not None else "the model"
        out.append(tc._small_link(f"setupsask:{res['_id']}", f"Ask {name} about these lines",
                                  "Read these lines with the model (prompt 20), with the "
                                  "earlier setups the book check recorded"))
    elif res.get("by") == ct.MODEL:
        out += _model_lines(panel, res, project, word)
        if book:
            out += _book_lines(panel, res, book, project)
    else:
        out += _scan_lines(panel, res, project, word)
        if book:
            out += _book_lines(panel, res, book, project)
    out += _promise_lines(panel, res, project)
    out.append(faint(e("Each setup not returned to is a question: a thread can be left open on "
                       "purpose.")))
    out.append(tc._small_link(f"setupsopen:{res['_id']}", OPEN_REPORT,
                              "The Critique's Setups never paid off: the book check's reading "
                              f"of the whole {_whole(project, scope)}, setup by setup"))
    return out


# ── The links ──────────────────────────────────────────────────────────

def _target(res: Dict[str, Any], parts: List[str]):
    """(chapter id, words to select) for an Open link."""
    which = parts[3] if len(parts) > 3 else ""
    key = parts[2] if len(parts) > 2 else ""
    if which == "book":
        book = res.get("_book") or {}
        try:
            s = (book.get("setups") or [])[int(key[1:])]
        except (ValueError, IndexError):
            return None
        ahead = s.get("ahead") or {}
        return ahead.get("id"), ahead.get("quote", "")
    try:
        it = (res.get("items") or [])[int(key)]
    except (ValueError, IndexError):
        return None
    if which == "ahead":
        ahead = it.get("ahead") or {}
        return ahead.get("id"), ahead.get("quote", "")
    if which == "earlier":
        er = it.get("earlier") or {}
        return er.get("id"), er.get("quote", "")
    if which == "first":
        return it.get("first_id"), it.get("word", "")
    if which == "again":
        return it.get("again_id"), it.get("word", "")
    if which == "back":
        return it.get("id"), it.get("quote", "")
    return None


def open_elsewhere(panel: Any, res: Dict[str, Any], parts: List[str]) -> bool:
    """Open another chapter in Write and select the words there (C.14's way);
    a sentence on the card when it cannot. Nothing in the text changes."""
    from src.ui import facts_card
    tc = _tc()
    ce = tc._ce(panel)
    got = _target(res, parts)
    if ce is None or not got or not got[0]:
        return False
    cid, words = got
    opened = facts_card.open_chapter(ce, cid)
    if opened is not None and (not words or facts_card.select_words(opened, words)):
        return True
    project = getattr(ce, "project", None)
    panel._tests_said[(res["_id"], "status")] = (
        f"Open that {sp.chapter_word(project)} in Write to see it"
        + (f": “{words[:60]}”." if words else "."))
    if tc._alive(panel):
        tc.draw(panel)
    return False


def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    tc = _tc()
    ce = tc._ce(panel)
    if ce is None:
        return
    if what == "setupsgo":
        open_elsewhere(panel, res, parts)
    elif what == "setupsbook":
        book = res.get("_book") or {}
        key = parts[2] if len(parts) > 2 else ""
        try:
            item = (book.get("setups" if key[:1] == "s" else "payoffs") or [])[int(key[1:])]
        except (ValueError, IndexError):
            return
        tc.go_to(panel, dict(res, items=[item]), "0:q")
    elif what == "setupsask":
        request = dict(res.get("_request") or {}, fresh=True)
        if not request.get("passage"):
            tc.say(ce, "Highlight the words again and press Setups and payoffs.")
            return
        from src.ui import tests_tab
        tests_tab._rerun(ce, request)
    elif what == "setupsopen":
        said = open_report(ce)
        if said:
            panel._tests_said[(res["_id"], "status")] = said
            tc.draw(panel)


def _whole(project: Any, scope: Any = None) -> str:
    from src.ai import senses
    return senses.manuscript_word(project, scope)


def open_report(ce: Any) -> str:
    """Show the Critique's Setups never paid off (the whole manuscript's row).
    A sentence when it cannot."""
    try:
        from src.ai.readiness import BOOK_ROW
        from src.ui.analysis_menu import main_window_of
        mw = main_window_of(ce)
        grader = getattr(mw, "grader_widget", None) if mw is not None else None
        if grader is None:
            return ("Setups never paid off is in Revise ▸ Critique: select the whole "
                    f"{_whole(getattr(ce, 'project', None))}'s row.")
        from src.ui import screen_groups
        screen_groups.show(mw, grader)
        card = getattr(grader, "scorecard", None)
        if card is not None and getattr(card, "report", None) is not None \
                and card._row_of(BOOK_ROW) >= 0:
            card._select_chapter(BOOK_ROW, ["loose_threads"])
            return ""
        return "Setups never paid off appears in the Critique once readiness has been checked."
    except Exception as e:
        print(f"[setups] {e}")
        return "Setups never paid off is in Revise ▸ Critique."
