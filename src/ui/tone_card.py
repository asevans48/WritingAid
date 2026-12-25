"""Tone's card in Details (piece C.8), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and Go to
as every other test (T4).

* **A model's reading:** the tone and its strength (and a second tone) with
  Right · Not right; what sets it (words, rhythm or image) with Go to; the
  strip of the paragraphs showing where it turns, and each turn with its
  words, Go to and Right · Not right; what pulls against it.
* **The scan's card:** the likeliest tone and the words that suggest it,
  with Go to and Right · Not right (counted under "scan"), no strength; the
  rhythm; what the scan cannot say as "a model reads this" (T5).
* **Below the bar** (T6), by "Your notes": the plan's tone and the rhythm
  figures, "what the text shows".
* **Your plan,** on every card, read when the card is drawn: "Reads as
  ominous; your plan says lighthearted" as a note with Right · Not right
  when the two are not alike; an empty Tone field gives one line, "Set a
  tone in the chapter's plan to compare", that opens the plan.
* **The characters:** "Mara feels calm; the passage reads ominous" when
  C.1 has a current Emotion reading of these words: information only.
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import passage_tone as pt
from src.ui.ui_kit import PALETTE
from src.ui.seen import word_ink

LINKS = frozenset({"toneplan"})
SHOWN_PARAS = 40


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _ce(panel: Any) -> Any:
    return _tc()._ce(panel)


def _chapter(panel: Any, res: Dict[str, Any]) -> Any:
    """The chapter the reading was made for, if it is the open one."""
    ce = _ce(panel)
    chapter = getattr(ce, "chapter", None) if ce is not None else None
    if chapter is not None and getattr(chapter, "id", "") == res.get("chapter_id"):
        return chapter
    return None


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


def strip(res: Dict[str, Any]) -> str:
    """"Paragraphs: 1 ominous · 2 ominous · 3 calm, turns · 4 calm"."""
    tc = _tc()
    shifts = res.get("shifts") or []
    paras = int(res.get("paras", 0) or 0)
    if not shifts or not paras:
        return ""
    tones = cp.tone_strip(res.get("tone", ""), shifts, paras)
    turns = {int(s.get("para", 0) or 0) for s in shifts}
    cells = []
    for n, tone in enumerate(tones[:SHOWN_PARAS], 1):
        words = f"{n} {pt.tone_words(tone) or '?'}"
        if n in turns:
            cells.append(f"<span style='color:{word_ink('warning')}'><b>{tc._e(words)}, "
                         f"turns</b></span>")
        else:
            cells.append(tc._e(words))
    more = len(tones) - SHOWN_PARAS
    return "Paragraphs: " + " · ".join(cells) + (tc._faint(f" · {more} more") if more > 0 else "")


def _plan_lines(panel: Any, res: Dict[str, Any], tone: str) -> List[str]:
    """Your plan beside the reading (read now, never stored)."""
    tc = _tc()
    e, faint = tc._e, tc._faint
    ce = _ce(panel)
    project = getattr(ce, "project", None) if ce is not None else None
    chapter = _chapter(panel, res)
    planned = pt.planned_of(chapter) if chapter is not None else ""
    if not planned:
        if chapter is None:
            return []
        return [tc._small_link(f"toneplan:{res['_id']}", pt.no_plan_line(project),
                               "Open the plan, where its Tone field is")]
    if not tone:
        return [faint(e(f"Your plan's tone: {planned}"))]
    if pt.matches_plan(tone, planned) is None:
        return [faint(e(f"Your plan says {planned}: {pt.UNKNOWN_PLAN}."))]
    note = pt.plan_note(tone, planned)
    if not note:
        return [faint(e(f"Your plan says {planned}: alike."))]
    who = "the scan's note" if res.get("by") == ct.SCAN else "the model's note"
    return [e(_cap(note)) + " " + faint(f"({who})") + tc._scored(panel, res, "plan")]


def _feelings(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    ce = _ce(panel)
    if ce is None or not res.get("tone"):
        return []
    line = pt.feelings_line(getattr(ce, "project", None), res, ce.editor.toPlainText())
    return [tc._faint(tc._e(line))] if line else []


def _model_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    items = res.get("items") or []
    tone = res.get("tone", "")
    line = f"<b>{e(_cap(pt.tone_words(tone)))}</b>"
    if res.get("strength") is not None:
        line += f" {int(res['strength'])}/5"
    if res.get("also"):
        line += faint(f" (and {e(pt.tone_words(res['also']))})")
    out = [line + tc._scored(panel, res, "tone")]
    sets = [(i, it) for i, it in enumerate(items) if it.get("field") == "set"]
    if sets:
        out.append("Set by: " + " · ".join(
            tc._go(res, f"{i}:q", it.get("quote", ""))
            + (faint(f" ({pt.HOW_WORDS[it['how']]})") if it.get("how") in pt.HOW_WORDS
               else "") for i, it in sets))
    row = strip(res)
    if row:
        out.append(row)
    for n, s in enumerate(res.get("shifts") or []):
        i = s.get("item", -1)
        quote = items[i].get("quote", "") if isinstance(i, int) and 0 <= i < len(items) else ""
        turn = f"{pt.tone_words(s.get('before', '')) or '?'} → {pt.tone_words(s.get('after', '')) or '?'}"
        out.append(f"<b>¶{int(s.get('para', 0) or 0)} turns</b> {e(turn)}: "
                   + tc._go(res, f"{i}:q", quote) + tc._scored(panel, res, f"s{n}"))
    if not res.get("shifts") and res.get("paras"):
        n = int(res["paras"])
        out.append(faint(f"The tone holds through the {n} paragraph{'s' if n != 1 else ''}: "
                         "no turn."))
    for i, it in enumerate(items):
        if it.get("field") == "against":
            out.append("Pulls against it: " + tc._go(res, f"{i}:q", it.get("quote", ""))
                       + (f" — {e(it['why'])}" if it.get("why") else ""))
    out += _plan_lines(panel, res, tone)
    out += _feelings(panel, res)
    if res.get("cut"):
        n = res["cut"]
        out.append(faint(e(f"{n} more paragraph{'s' if n != 1 else ''} not read: the model is "
                           "given so many at most.")))
    return out


def _scan_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    tone = res.get("tone", "")
    out: List[str] = []
    if tone:
        items = res.get("items") or []
        shown = " · ".join(tc._go(res, f"{i}:q", it.get("quote", ""))
                           for i, it in enumerate(items[:pt.WORDS_SHOWN]))
        rest: List[str] = []
        seen = {(it.get("quote") or "").lower() for it in items[:pt.WORDS_SHOWN]}
        for it in items[pt.WORDS_SHOWN:]:
            w = (it.get("quote") or "").lower()
            if w and w not in rest and w not in seen:
                rest.append(w)
        line = f"<b>{e(_cap(tone))}</b>, from " + shown
        if rest:
            line += faint(" also: " + e(", ".join(rest[:6])))
        out.append(line + tc._scored(panel, res, "tone"))
    else:
        out.append(e(res.get("none") or pt.NO_TONE))
    out.append(faint("Rhythm: ") + e(pt.rhythm_line(res.get("rhythm") or {})))
    out += _plan_lines(panel, res, tone)
    out += _feelings(panel, res)
    out.append(faint(e(pt.SCAN_CANNOT)))
    out.append(faint(e(ct.SCAN_LINE + (f" ({res['figure']})" if res.get("figure") else ""))))
    return out


def _notes_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out = _plan_lines(panel, res, "")
    out.append(faint("Rhythm: ") + e(pt.rhythm_line(res.get("rhythm") or {})))
    out.append(faint(e(pt.TEXT_SHOWS)))
    if res.get("figure"):
        out.append(faint(e(f"No scan: {res['figure']}.")))
    return out


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    by = res.get("by")
    if by == ct.MODEL:
        return _model_lines(panel, res)
    if by == ct.SCAN:
        return _scan_lines(panel, res)
    return _notes_lines(panel, res)


def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    """``toneplan``: open the chapter's plan at its Tone field (nothing is
    written to it)."""
    if what == "toneplan":
        open_plan(_ce(panel))


def open_plan(ce: Any) -> bool:
    """The side panel on the Planner, the cursor in its Tone field."""
    if ce is None:
        return False
    try:
        planner = getattr(ce, "planner_widget", None)
        if planner is None:
            return False
        edit = getattr(planner, "tone_edit", None)
        ce._show_right_panel(edit if edit is not None else planner)   # E.4: its inner tab too
        if edit is not None:
            edit.setFocus()
        return True
    except Exception as e:
        print(f"[tests] {e}")
        return False
