"""Senses' card in Details (piece C.11), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and Go to
as every other test (T4).

* One bar per sense: how many of the narration's sentences use it, of how
  many ("Sound ██░░░░░░░░ 3 of 30 sentences, 1 sentence in 10").
* "Never used here: smell, taste."
* The strip of the paragraphs: which senses each one uses.
* The words themselves, by sense, with Go to (the first few; the rest
  listed).
* A model's card adds "Figures of speech, not counted", each with Go to.
* **Across the manuscript** (the kind's word): the link works out the same
  shares for the whole open manuscript and draws them beside each bar
  ("1 sentence in 9 across the manuscript"), kept in memory only.
* Information, not a flag: no Right · Not right, no note, nothing kept.
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.ai import character_tests as ct
from src.ai import senses as sn
from src.ui.ui_kit import PALETTE
from src.ui.seen import word_ink

LINKS = frozenset({"sensesall"})
BAR = 10                          # cells in a bar


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _ce(panel: Any) -> Any:
    return _tc()._ce(panel)


def bar(n: int, total: int) -> str:
    """Ten cells, filled in proportion (one at least when the sense is used)."""
    filled = 0 if not total or not n else max(1, min(BAR, round(BAR * n / total)))
    return (f"<span style='color:{word_ink('primary')}'>{'█' * filled}</span>"
            f"<span style='color:{PALETTE['border_strong']}'>{'█' * (BAR - filled)}</span>")


def _bars(res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    counts = res.get("counts") or {}
    total = int(res.get("sentences", 0) or 0)
    whole = res.get("across")
    out = []
    for s in sn.order():
        n = int(counts.get(s, 0) or 0)
        line = (f"<b>{e(s.capitalize())}</b> {bar(n, total)} {n} of {total} sentence"
                f"{'s' if total != 1 else ''}")
        if 1 < n < total:
            line += faint(e(f", {sn.one_in(n, total)}"))
        if whole:
            line += faint(e(f" · {sn.across_line(res, whole, s)}"))
        out.append(line)
    return out


def strip(res: Dict[str, Any]) -> str:
    """"Paragraphs: 1 sight, sound · 2 none · 3 touch"."""
    tc = _tc()
    rows = res.get("strip") or []
    if len(rows) < 2:
        return ""
    cells = []
    for n, used in rows[:sn.SHOWN_PARAS]:
        cells.append(tc._e(f"{n} {', '.join(used)}") if used else tc._faint(f"{n} none"))
    more = len(rows) - sn.SHOWN_PARAS
    return "Paragraphs: " + " · ".join(cells) + (tc._faint(f" · {more} more") if more > 0 else "")


def _words(res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    items = res.get("items") or []
    out = []
    for s in sn.order():
        mine = [(i, it) for i, it in enumerate(items)
                if it.get("sense") == s and it.get("field") != sn.FIGURE]
        if not mine:
            continue
        shown = " · ".join(tc._go(res, f"{i}:q", it.get("quote", ""))
                           for i, it in mine[:sn.SHOWN_WORDS])
        rest: List[str] = []
        seen = {(it.get("quote") or "").lower() for _i, it in mine[:sn.SHOWN_WORDS]}
        for _i, it in mine[sn.SHOWN_WORDS:]:
            w = (it.get("quote") or "").lower()
            if w and w not in rest and w not in seen:
                rest.append(w)
        line = f"{e(s.capitalize())}: {shown}"
        if rest:
            line += faint(" also: " + e(", ".join(rest[:8]))
                          + (f" and {len(rest) - 8} more" if len(rest) > 8 else ""))
        out.append(line)
    return out


def _figures(res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    figs = [(i, it) for i, it in enumerate(res.get("items") or [])
            if it.get("field") == sn.FIGURE]
    if not figs:
        return [tc._faint("Figures of speech, not counted: none.")]
    return ["Figures of speech, not counted: "
            + " · ".join(tc._go(res, f"{i}:q", it.get("quote", "")) for i, it in figs)]


def _across_link(res: Dict[str, Any], project: Any) -> List[str]:
    tc = _tc()
    if res.get("across"):
        w = res["across"]
        n = int(w.get("chapters", 0) or 0)
        parts = _chapter_word(project, n != 1)
        return [tc._faint(tc._e(f"Across the {w['word']}: {w['sentences']} sentences of "
                                f"narration in {n} {parts}, worked out now and not kept."))]
    word = sn.manuscript_word(project)
    return [tc._small_link(f"sensesall:{res['_id']}", f"Compare with the whole {word}",
                           f"The same shares for the whole {word}, worked out now and not "
                           "kept")]


def _chapter_word(project: Any, plural: bool) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter", plural=plural)
    except Exception:
        return "chapters" if plural else "chapter"


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    by = res.get("by")
    ce = _ce(panel)
    project = getattr(ce, "project", None) if ce is not None else None
    total = int(res.get("sentences", 0) or 0)
    if by == ct.NOTES_BY:                         # below the bar (T6)
        paras = int(res.get("paras", 0) or 0)
        out = [e(f"{total} sentence{'s' if total != 1 else ''} of narration in {paras} "
                 f"paragraph{'s' if paras != 1 else ''}; a model reads which senses they use.")]
        if res.get("figure"):
            out.append(faint(e(f"No scan: {res['figure']}.")))
        return out
    out: List[str] = []
    if total:
        out.append(faint(e(f"Counts the narration's sentences ({total}), the dialogue left "
                           "out.")))
    if res.get("none"):
        out.append(e(res["none"]))
    if total and (not res.get("none") or res.get("across")):
        out += _bars(res)                         # with nothing found, only beside the whole
    if total and not res.get("none"):
        out.append(e(sn.never_line(res.get("never") or [])))
        row = strip(res)
        if row:
            out.append(row)
        out += _words(res)
    if by == ct.MODEL:
        out += _figures(res)
        if res.get("unsent"):
            n = res["unsent"]
            out.append(faint(e(f"{n} more word{'s' if n != 1 else ''} not sent: counted as the "
                               "scan found them (the model is given so many at most).")))
    if total:
        out += _across_link(res, project)
    out.append(faint(e(sn.NOT_A_FLAG)))
    if by == ct.SCAN:
        out.append(faint(e(sn.SCAN_CANNOT)))
        out.append(faint(e(ct.SCAN_LINE + (f" ({res['figure']})" if res.get("figure") else ""))))
    return out


def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    """``sensesall``: the whole manuscript's shares, worked out now, put on
    the card (in memory only)."""
    if what != "sensesall":
        return
    ce = _ce(panel)
    if ce is None:
        return
    whole = sn.across(getattr(ce, "project", None), res.get("chapter_id", ""),
                      ce.editor.toPlainText())
    tc = _tc()
    if whole is None:
        panel._tests_said[(res["_id"], "status")] = "There is nothing else to read yet."
    else:
        res["across"] = whole
    tc.draw(panel)
