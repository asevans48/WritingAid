"""Reader engagement's card in Details (piece C.17), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and Go to as
every other test (T4).

* **With a model** (prompt 19): a strip of the paragraphs (held, drifted,
  skimmed), the **Best** line, each **Lost me** with Go to (the model's
  note, Right · Not right), the **Pull** on the Reader's pull scale.
* **Without a model**: **Where a reader may drift (a scan)**: each paragraph
  the scan names, why, Go to and Right · Not right (counted under "scan");
  a part below two in five is not shown (T6); what a model adds (T5).
* **What the text shows**, in every tier: the paragraphs' lengths, the
  longest with Go to, and the share of dialogue (worked out from the words
  each time, never stored).
* **The book check's pull** for the chapter, beside, when its digest is
  current (read, never made).
* **Always**: "One reader's view, never a prediction of where real readers
  stop" (the Reader's pull check's words, in the kind's).
* **The links**: **Copy for a reader** (T8: the words and three questions;
  nothing sent) and **Open Reader's pull** (the Critique, this chapter's
  Reader's pull).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.ai import character_tests as ct
from src.ai import prompts_engage as pe
from src.ai import reader_engagement as re_
from src.ui.ui_kit import PALETTE
from src.ui.seen import word_ink

LINKS = frozenset({"engagecopy", "engageopen", "engagebook"})
OPEN_PULL = "Open Reader's pull"
COPY = "Copy for a reader"
CELLS = 40                       # the strip's most marks; more paragraphs share a mark
SIGNS = {"held": "●", "drifted": "◐", "skimmed": "○"}
ORDER = {"skimmed": 0, "drifted": 1, "held": 2}     # a shared mark shows the weakest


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


def _words(panel: Any, res: Dict[str, Any]) -> str:
    from src.ui import cold_card
    return cold_card.words_of(panel, res)


def book_of(panel: Any, res: Dict[str, Any], text: str) -> Optional[Dict[str, Any]]:
    """The book check's pull: the run's own, or (a kept reading) read again,
    kept in memory with the card."""
    if "_book" in res:
        return res["_book"]
    project, chapter = _project_chapter(panel)
    res["_book"] = re_.book_pull(project, chapter, text) if chapter is not None else None
    return res["_book"]


# ── The parts ──────────────────────────────────────────────────────────

def _strip(res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    marks = list(res.get("marks") or [])
    if not any(marks):
        return []
    per = max(1, -(-len(marks) // CELLS))
    cells = []
    for i in range(0, len(marks), per):
        got = [m for m in marks[i:i + per] if m]
        cells.append(SIGNS[min(got, key=lambda m: ORDER[m])] if got else "·")
    each = f"each mark is {per} paragraphs" if per > 1 else "a mark for each paragraph"
    counts = {k: sum(1 for m in marks if m == k) for k in SIGNS}
    said = ", ".join(f"{counts[k]} {k}" for k in SIGNS if counts[k])
    mono = f"font-family:monospace; font-size:13px; color:{word_ink('primary')}"
    return [f"<b>Paragraph by paragraph</b> ({e(said)}): "
            f"<span style='{mono}'>{e(''.join(cells))}</span>",
            faint(e(f"● held · ◐ drifted · ○ skimmed; {each}."))]


def _model_lines(panel: Any, res: Dict[str, Any], project: Any) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out = _strip(res)
    for i, it in _items(res, "best"):
        out.append(f"<b>Best</b>: paragraph {it.get('para')}: "
                   + tc._go(res, f"{i}:q", it.get("quote", ""))
                   + (f" — {e(it['why'])}" if it.get("why") else ""))
    lost = _items(res, "lost")
    for i, it in lost:
        out.append(f"<b>Lost me</b>: paragraph {it.get('para')}: "
                   + tc._go(res, f"{i}:q", it.get("quote", ""))
                   + (f" — {e(it['why'])}" if it.get("why") else "")
                   + faint(" (the model's note)") + tc._scored(panel, res, f"l{i}"))
    if not lost and res.get("lost_none"):
        out.append("<b>Lost me</b>: " + e(f"nowhere: this {re_.audience(project)} stayed with "
                                          "it"))
    if res.get("grouped"):
        out.append(faint(e(f"Read in groups of {pe.GROUP} paragraphs (the short prompt for an "
                           "on-device model).")))
    elif res.get("compact"):
        out.append(faint(e("One Lost me at most (the short prompt for an on-device model).")))
    return out


def _scan_lines(panel: Any, res: Dict[str, Any], project: Any) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out: List[str] = []
    who = re_.audience(project)
    if res.get("scan_on"):
        drifts = _items(res, "drift")
        if drifts:
            out.append(faint(e(f"Where a {who} may drift (a scan):")))
        else:
            out.append(e(f"Nothing here the scan names as where a {who} may drift."))
        for i, it in drifts:
            out.append(f"&nbsp;&nbsp;Paragraph {it.get('para')}, {e(re_.reason_words(it))}: "
                       + tc._go(res, f"{i}:q", it.get("quote", ""))
                       + tc._scored(panel, res, f"d{i}"))
        for part in pe.PARTS:
            if not pe.part_meets(part):
                out.append(faint(e(f"Not shown: {pe.PART_WORDS[part]} (below two in five on "
                                   "the marked passages).")))
    else:
        out.append(faint(e("The scan is not shown (below two in five on the marked passages): "
                           "here is what the text shows.")))
    out.append(faint(e(re_.SCAN_CANNOT.format(reader=f"a {who}"))))
    if res.get("by") == ct.SCAN:
        out.append(faint(e(ct.SCAN_LINE + f" ({res.get('figure') or pe.scan_figure()})")))
    return out


def _shows_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    """What the text shows: worked out from the words each time."""
    tc = _tc()
    e = tc._e
    words = _words(panel, res)
    if not words:
        return []
    from src.ai import character_prompts as cp
    project, _chapter = _project_chapter(panel)
    a = res.get("start", 0) or 0
    m = re_.measures(project, cp.Passage(words, a))
    rows = m["paragraphs"]
    if not rows:
        return []
    line = (f"<b>What the text shows</b>: {len(rows)} paragraph{'s' if len(rows) != 1 else ''}"
            + (f", {min(rows)} to {max(rows)} words" if len(rows) > 1 else f", {rows[0]} words"))
    longest = m["longest"]
    if longest and len(rows) > 1:
        res["_long"] = longest                     # Go to (not stored: it starts with _)
        line += (f"; the longest, paragraph {longest['para']}: “{e(longest['quote'])}…” "
                 + tc._small_link(f"engagebook:{res['_id']}:long", "Go to",
                                  "Select these words in the text"))
    if m["dialogue"] is not None:
        line += e(f"; dialogue {m['dialogue'] * 100:.0f}% of the words")
    return [line + "."]


def _pull_lines(panel: Any, res: Dict[str, Any], text: str, project: Any) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out = []
    pull = res.get("pull")
    scale = faint(e(f"({pe.pull_scale()}; the Reader's pull scale)"))
    if isinstance(pull, int):
        out.append(f"<b>Pull</b> after the last line: {pull} of 5 " + scale)
    book = book_of(panel, res, text)
    if book:
        word = re_.chapter_word(project)
        line = (f"<b>The book check's pull</b> for this {e(word)}: {book['pull']} of 5"
                + (f" ({e(book['short'])})" if book.get("short") else "")
                + (f": {e(book['why'])}" if book.get("why") else ""))
        if book.get("quote"):
            line += (f" — where {e('a ' + re_.audience(project))} might stop: "
                     f"“{e(book['quote'][:90])}” "
                     + tc._small_link(f"engagebook:{res['_id']}:book", "Go to",
                                      "Select these words in the text"))
        out.append(line)
        if not isinstance(pull, int):
            out[-1] += " " + scale
    return out


def lines(panel: Any, res: Dict[str, Any], text: str = "") -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    project, _chapter = _project_chapter(panel)
    out: List[str] = []
    if res.get("by") == ct.MODEL:
        out += _model_lines(panel, res, project)
    else:
        out += _scan_lines(panel, res, project)
    out += _shows_lines(panel, res)
    out += _pull_lines(panel, res, text, project)
    out.append(faint(e(re_.one_view(project))))
    out.append(tc._small_link(f"engagecopy:{res['_id']}", COPY,
                              "Copy the words with three questions under them (where were you "
                              "held, where did you drift, would you read on), to paste into an "
                              "email to a person. Nothing is sent.")
               + " · " + tc._small_link(f"engageopen:{res['_id']}", OPEN_PULL,
                                        "The Critique's Reader's pull for this "
                                        f"{re_.chapter_word(project)}: how strongly it pulls a "
                                        "reader on, as the book check read it"))
    return out


# ── The links ──────────────────────────────────────────────────────────

def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    tc = _tc()
    ce = tc._ce(panel)
    if ce is None:
        return
    if what == "engagecopy":
        copy_for_reader(panel, res)
    elif what == "engagebook":
        item = res.get("_long") if parts[2:3] == ["long"] else res.get("_book")
        if item and item.get("quote"):
            tc.go_to(panel, dict(res, items=[item]), "0:q")
    elif what == "engageopen":
        said = open_pull(ce)
        if said:
            panel._tests_said[(res["_id"], "status")] = said
            tc.draw(panel)


def copy_for_reader(panel: Any, res: Dict[str, Any]) -> bool:
    """The words and the three questions on the clipboard; nothing sent,
    nothing stored."""
    from PyQt6.QtWidgets import QApplication
    tc = _tc()
    words = _words(panel, res)
    if not words:
        panel._tests_said[(res["_id"], "status")] = ("The words have changed since: highlight "
                                                     "them and run Reader engagement again.")
        tc.draw(panel)
        return False
    if QApplication.instance() is not None:
        QApplication.clipboard().setText(re_.reader_copy(words))
    panel._tests_said[(res["_id"], "status")] = ("Copied the words and three questions for a "
                                                 "reader. Nothing was sent.")
    tc.draw(panel)
    return True


def open_pull(ce: Any) -> str:
    """Show the Critique on this chapter's Reader's pull. A sentence when it
    cannot."""
    word = re_.chapter_word(getattr(ce, "project", None))
    try:
        from src.ui.analysis_menu import main_window_of
        mw = main_window_of(ce)
        grader = getattr(mw, "grader_widget", None) if mw is not None else None
        if grader is None:
            return (f"Reader's pull is in Revise ▸ Critique: select this {word} and look for "
                    "Reader's pull.")
        from src.ui import screen_groups
        screen_groups.show(mw, grader)
        card = getattr(grader, "scorecard", None)
        cid = getattr(getattr(ce, "chapter", None), "id", "") or ""
        if card is not None and getattr(card, "report", None) is not None \
                and card._row_of(cid) >= 0:
            card._select_chapter(cid, ["reader_pull"])
            return ""
        return "Reader's pull appears in the Critique once readiness has been checked."
    except Exception as e:
        print(f"[engage] {e}")
        return "Reader's pull is in Revise ▸ Critique."
