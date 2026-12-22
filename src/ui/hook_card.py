"""Hook and opening's card in Details (piece C.15), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and Go to as
every other test (T4).

* **The first sentence**, with Go to, in every tier.
* **With a model** (prompt 17): **Hook** (the words, with Go to, and its
  kind: a question, a threat, a voice, an image, an action), **Promises**,
  **Pull** (1 to 5, the Reader's pull scale), **Waiting** (where a reader
  waits, and why), **Ending** (only when the words end the chapter). HOOK:
  NONE and a pull of 2 or less are the model's notes, with Right · Not
  right ("one reader's view", as the book check's Reader's pull says).
* **From the book check** (the Opening pages' current *Hook and inciting
  incident* reading): its answer and the words where the story turns, with
  no new reading, and **Ask <model> about these lines** for a reading of
  these lines alone.
* **Without a model**: the Opening pages scans on these lines (words before
  something happens; for a spoken kind, the seconds before the first
  question, turn or reveal; the sentences that look back before it, each
  with Right · Not right, counted under "scan"), each only at two in five
  (T6); what a model adds (T5); the figure.
* **The link** (``hookopen``): **Open Opening pages** (a written kind: the
  first chapter's opening, in the Critique's scorecard) or **Open the Hook
  report** (a spoken kind, an article: the Critique's Hook & Retention).
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.ai import character_tests as ct
from src.ai import hook_opening as ho
from src.ai import prompts_hook as ph

LINKS = frozenset({"hookopen", "hookask"})
OPEN_OPENING = "Open Opening pages"
OPEN_HOOK_REPORT = "Open the Hook report"
KINDS = {"question": "a question", "threat": "a threat", "voice": "a voice",
         "image": "an image", "action": "an action", "turn": "a turn", "reveal": "a reveal",
         "promise": "a promise of what is to come"}


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _project(panel: Any) -> Any:
    ce = _tc()._ce(panel)
    return getattr(ce, "project", None) if ce is not None else None


def _report_kind(project: Any) -> bool:
    """A spoken kind or an article: the Hook report is the full one."""
    try:
        from src.ai import hook_report
        return hook_report.applies(project) and not hook_report.for_paper(project)  # Z.16: Form
    except Exception:
        return False


def open_words(project: Any) -> str:
    return OPEN_HOOK_REPORT if _report_kind(project) else OPEN_OPENING


def _open_link(res: Dict[str, Any], project: Any) -> str:
    tc = _tc()
    words = open_words(project)
    tip = ("The Hook report in the Critique (Hook & Retention): the opening, the promise kept "
           "and the ending, for the whole script" if _report_kind(project) else
           f"The Opening pages row in the Critique: the first "
           f"{ho.chapter_word(project)}'s opening, as an agent reads it")
    return tc._small_link(f"hookopen:{res['_id']}", words, tip)


def _items(res: Dict[str, Any], field: str):
    return [(i, it) for i, it in enumerate(res.get("items") or []) if it.get("field") == field]


def _one_view(project: Any) -> str:
    """"one reader's view" ("one listener's view"): the kind's audience."""
    return f"one {(ho.reader(project) or 'reader').split()[-1]}'s view"


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    project = _project(panel)
    who = ho.reader(project)
    out: List[str] = []
    for i, it in _items(res, "first"):
        out.append("<b>First sentence</b>: " + tc._go(res, f"{i}:q", _bare(it)))
    by = res.get("by")
    if res.get("from_book_check"):
        out += _book_lines(panel, res, {"short": res.get("short"), "model": res.get("model"),
                                        "message": res.get("book_message", "")})
        out.append(tc._small_link(f"hookask:{res['_id']}",
                                  f"Ask {res.get('short') or 'the model'} about these lines",
                                  "Read these lines alone with the model (prompt 17), not the "
                                  "opening pages as a whole"))
    elif by == ct.MODEL:
        out += _model_lines(panel, res, project, who)
    else:
        out += _plain_lines(panel, res, project, who)
    out.append(_open_link(res, project))
    return out


def _model_lines(panel: Any, res: Dict[str, Any], project: Any, who: str) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out: List[str] = []
    hooks = _items(res, "hook")
    if hooks:
        i, it = hooks[0]
        kind = KINDS.get(it.get("kind", ""), "")
        out.append("<b>Hook</b>: " + tc._go(res, f"{i}:q", it.get("quote", ""))
                   + (f" — {e(kind)}" if kind else ""))
    elif res.get("hook_none"):
        out.append("<b>Hook</b>: " + e(f"nothing here catches {who}")
                   + faint(f" (the model's note, {_one_view(project)})")
                   + tc._scored(panel, res, "none"))
    else:
        out.append("<b>Hook</b>: " + faint("no words the model quoted are in the text"))
    if res.get("promises"):
        out.append("<b>Promises</b>: " + e(res["promises"]))
    elif res.get("compact"):
        out.append("<b>Promises</b>: " + faint("not asked of an on-device model (the short "
                                                "prompt)"))
    pull = res.get("pull")
    if isinstance(pull, int):
        line = f"<b>Pull</b>: {pull} of 5 " + faint(e(f"({ph.pull_scale()}; the Reader's pull "
                                                       "scale)"))
        if ho.low_pull(res):
            line += faint(f" — the model's note, {_one_view(project)}") + tc._scored(panel, res,
                                                                                      "pull")
        out.append(line)
    waits = _items(res, "waiting")
    if waits:
        i, it = waits[0]
        out.append(f"<b>Waiting</b>: " + tc._go(res, f"{i}:q", it.get("quote", ""))
                   + (f" — {e(it['why'])}" if it.get("why") else ""))
    elif res.get("waiting_none"):
        out.append("<b>Waiting</b>: " + e(f"{who[0].upper() + who[1:]} is never left waiting "
                                          "here."))
    if res.get("ending_asked"):
        ends = _items(res, "ending")
        word = ho.chapter_word(project)
        if ends:
            i, it = ends[0]
            kind = KINDS.get(it.get("kind", ""), "")
            out.append(f"<b>Ending</b>: " + tc._go(res, f"{i}:q", it.get("quote", ""))
                       + (f" — {e(kind)}" if kind else "")
                       + faint(e(f" (what makes {who} start the next {word})")))
        elif res.get("ending_none"):
            out.append("<b>Ending</b>: " + e(f"nothing at the end pulls {who} into the next "
                                             f"{word}"))
    return out


def _book_lines(panel: Any, res: Dict[str, Any], book: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    who = book.get("short") or book.get("model") or "the book check"
    out = [faint(e(f"From the book check ({who}): its reading of the opening pages, with no "
                   "new reading:"))]
    if book.get("message"):
        out.append(e(book["message"]))
    for i, it in _items(res, "book"):
        out.append("<b>Where the story turns</b>: " + tc._go(res, f"{i}:q", it.get("quote", "")))
    out.append(faint("Answer it in the Critique (Opening pages)."))
    return out


def _plain_lines(panel: Any, res: Dict[str, Any], project: Any, who: str) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out: List[str] = []
    spoken = res.get("spoken")
    if res.get("first_on"):
        happens = _items(res, "happens")
        if happens:
            i, it = happens[0]
            if spoken:
                kind = KINDS.get(it.get("why", ""), it.get("why", ""))
                head = (f"<b>The first hook</b>: {e(kind)} at {_secs(it.get('seconds', 0))}, "
                        f"{it.get('words', 0):,} spoken words in: ")
            else:
                head = (f"<b>Something happens</b> ({e(it.get('why', ''))}) "
                        f"{it.get('words', 0):,} words in: ")
            out.append(head + tc._go(res, f"{i}:q", _bare(it)))
        elif res.get("nothing_happens"):
            said = ("No question, turn or reveal in these lines" if spoken else
                    "No dialogue or action in these lines")
            out.append(e(said) + faint(" (the scan's note)") + tc._scored(panel, res, "nothing"))
    else:
        out.append(faint(e(ho.NOT_SHOWN.format(
            what="Where something first happens", figure=ph.scan_figure()))))
    if res.get("back_on"):
        back = _items(res, "back")
        if back:
            out.append(faint(f"Looks back before {'the hook' if spoken else 'anything happens'} "
                             "(the Opening pages' Backstory up front):"))
        for i, it in back:
            out.append("&nbsp;&nbsp;" + tc._go(res, f"{i}:q", it.get("quote", ""))
                       + tc._scored(panel, res, f"b{i}"))
    else:
        out.append(faint(e(ho.NOT_SHOWN.format(what="Sentences that look back",
                                               figure=ph.scan_figure()))))
    book = res.get("book")
    if book:
        out += _book_lines(panel, res, book)
    out.append(faint(e(ho.SCAN_CANNOT.format(reader=who))))
    if res.get("by") == ct.SCAN:
        out.append(faint(e(ct.SCAN_LINE + f" ({res.get('figure', '')})")))
    return out


def _bare(item: Dict[str, Any]) -> str:
    """The words shown, without the quotation marks a line of dialogue opens
    and closes with (the card puts its own round them)."""
    return (item.get("quote") or "").strip().strip('"“”')


def _secs(seconds: int) -> str:
    from src.ai import hook_retention as hr
    return hr.fmt(seconds)


# ── The links ──────────────────────────────────────────────────────────

def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    tc = _tc()
    ce = tc._ce(panel)
    if ce is None:
        return
    if what == "hookask":
        request = dict(res.get("_request") or {}, fresh=True)
        if not request.get("passage"):
            tc.say(ce, "Highlight the words again and press Hook and opening.")
            return
        from src.ui import tests_tab
        tests_tab._rerun(ce, request)
    elif what == "hookopen":
        said = open_full(ce)
        if said:
            panel._tests_said[(res["_id"], "status")] = said
            tc.draw(panel)


def open_full(ce: Any) -> str:
    """Show the Critique: the Opening pages row (a written kind) or the Hook
    report (a spoken kind, an article). A sentence when it cannot."""
    project = getattr(ce, "project", None)
    try:
        from src.ui.analysis_menu import main_window_of
        mw = main_window_of(ce)
        grader = getattr(mw, "grader_widget", None) if mw is not None else None
        if grader is None:
            return ("The full report is in Revise ▸ Critique: "
                    + ("Hook & Retention." if _report_kind(project) else "the Opening pages row."))
        from src.ui import screen_groups
        screen_groups.show(mw, grader)
        if _report_kind(project):
            return ("In the Critique, Hook & Retention is among the Reports to run: tick it and "
                    "run the critique if it has no tab yet.")
        card = getattr(grader, "scorecard", None)
        from src.ai.readiness import OPENING_ROW
        if card is not None and getattr(card, "report", None) is not None \
                and card._row_of(OPENING_ROW) >= 0:
            card._show_chapter_row(OPENING_ROW)
            return ""
        return "The Opening pages row appears in the Critique once readiness has been checked."
    except Exception as e:
        print(f"[hook] {e}")
        return "The full report is in Revise ▸ Critique."
