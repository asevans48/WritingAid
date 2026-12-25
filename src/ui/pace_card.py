"""Pacing and tension's card in Details (piece C.16), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and Go to as
every other test (T4).

* **The measures, in every tier**: sentence length, paragraph length and the
  share of dialogue here, beside the open chapter's and the manuscript's own
  (and the genre's published figures where they are set); a Video series or
  Podcast in seconds at the project's pace. Measures, not a judgement: no
  Right · Not right.
* **The strip**: a mark per paragraph for its sentence length (taller is
  longer, slower), and under it a mark for its tension where there is one,
  so the two are read together; the slowest and the fastest paragraph with
  Go to.
* **With a model** (prompt 18): the **Peak**, each **Lull** (the model's note,
  Right · Not right), the **Shape**; FLAT with every paragraph calm or low is
  the model's note too.
* **From the tension curve**: each whole scene's rating and why, with no new
  reading, and **Ask <model> about each paragraph** for prompt 18.
* **Without a model**: "a model reads the tension" (T5). An article has no
  tension line.
* **The links**: **Open the tension curve** (the Critique's Scene outline for
  this chapter; not for an article) and, for a Video series or Podcast,
  **Open the pacing map** (G.5, in the Hook report).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.ai import character_tests as ct
from src.ai import passage_pace as pp
from src.ai import prompts_pace as ppr
from src.ui.ui_kit import PALETTE
from src.ui.seen import word_ink

LINKS = frozenset({"pacecurve", "pacemap", "paceask"})
OPEN_CURVE = "Open the tension curve"
OPEN_MAP = "Open the pacing map"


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


def _num(v: float) -> str:
    """9, 9.5, 16 (whole above ten)."""
    if v >= 10:
        return f"{v:.0f}"
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _secs(words: float, pace: int) -> str:
    s = words * 60.0 / (pace or 150)
    return f"{_num(s)} s" if s < 60 else f"{s / 60:.1f}".rstrip("0").rstrip(".") + " min"


def measures_of(panel: Any, res: Dict[str, Any], text: str) -> Optional[Dict[str, Any]]:
    """The measures the card draws: the run's own, or (a kept reading) worked
    out again from the words, kept in memory with the card."""
    m = res.get("_m")
    if m is None:
        project, chapter = _project_chapter(panel)
        m = pp.measures_again(res, project, chapter, text)
        if m is not None:
            res["_m"] = m
    return m


def _beside(m: Dict[str, Any], key: str, fmt) -> str:
    """"; this chapter 16; the manuscript 15"."""
    out = ""
    ch, bk = m.get("chapter"), m.get("book")
    if ch:
        out += f"; this {m.get('chapter_word') or 'chapter'} {fmt(ch)}"
    if bk:
        out += f"; the {bk.get('word') or 'manuscript'} {fmt(bk)}"
    return out


def _measure_lines(m: Dict[str, Any], res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e = tc._e
    here = m.get("here")
    if not here:
        return []
    spoken, pace = m.get("spoken"), m.get("pace") or 150
    out = []
    if spoken:
        out.append("<b>Sentences</b> here take " + e(_secs(here["sentence"], pace))
                   + " on average to say" + e(_beside(m, "sentence",
                                                      lambda x: _secs(x["sentence"], pace))) + ".")
        out.append("<b>Paragraphs</b> here take " + e(_secs(here["paragraph"], pace))
                   + " on average" + e(_beside(m, "paragraph",
                                               lambda x: _secs(x["paragraph"], pace)))
                   + tc._faint(e(f" (at {pace} words a minute)")) + ".")
    else:
        out.append("<b>Sentences</b> here average " + e(f"{_num(here['sentence'])} words")
                   + e(_beside(m, "sentence", lambda x: _num(x["sentence"]))) + ".")
        out.append("<b>Paragraphs</b> here average " + e(f"{_num(here['paragraph'])} words")
                   + e(_beside(m, "paragraph", lambda x: _num(x["paragraph"]))) + ".")
        label = "Quoted words" if res.get("article") else "Dialogue"
        out.append(f"<b>{label}</b>: " + e(f"{here['dialogue'] * 100:.0f}% of the words here")
                   + e(_beside(m, "dialogue", lambda x: f"{x['dialogue'] * 100:.0f}%")) + ".")
    for line in m.get("genre") or []:
        out.append(tc._faint(e(line)))
    return out


def _tension_by_paragraph(res: Dict[str, Any], rows: List[Dict[str, Any]]):
    """One tension per strip row: the model's, or the tension curve's scene
    holding the paragraph; None when there is none."""
    if res.get("tension"):
        values = list(res["tension"])
        return values + [None] * (len(rows) - len(values))
    scenes = [it for _i, it in _items(res, "curve")]
    if not scenes:
        return None
    base = res.get("start", 0) or 0
    out = []
    for r in rows:
        at = base + r["start"]
        hit = next((s for s in scenes if s["start"] <= at < s["end"]), None)
        out.append(hit["value"] if hit else None)
    return out


def _strip_lines(m: Dict[str, Any], res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    rows = m.get("strip") or []
    if len(rows) < 2:
        return []
    marks, per = pp.cells([r["sentence"] or None for r in rows])
    sent = "".join(pp.sentence_block(v) for v in marks)
    mono = "font-family:monospace; font-size:13px"
    cells = [f"<tr><td>{e('Sentence length')}&nbsp;</td>"
             f"<td style='{mono}; color:{word_ink('primary')}'>{e(sent)}</td></tr>"]
    tension = _tension_by_paragraph(res, rows)
    if tension and any(v is not None for v in tension):
        tmarks, _per = pp.cells(tension)
        row = "".join(pp.tension_block(v) for v in tmarks)
        cells.append(f"<tr><td>{e('Tension')}&nbsp;</td>"
                     f"<td style='{mono}; color:{word_ink('warning')}'>{e(row)}</td></tr>")
    each = (f"each mark is {per} paragraphs" if per > 1 else "a mark for each paragraph")
    out = [faint(e(f"Paragraph by paragraph ({len(rows)}; {each}): taller is longer sentences, "
                   "slower; shorter reads faster."
                   + (" Tension on the tension curve's scale, 1 calm to 5 peak."
                      if len(cells) > 1 else ""))),
           "<table cellspacing='0' cellpadding='0'>" + "".join(cells) + "</table>"]
    spoken, pace = m.get("spoken"), m.get("pace") or 150
    for field, word in (("slow", "Slowest"), ("fast", "Fastest")):
        for i, it in _items(res, field):
            size = (_secs(it.get("sentence", 0), pace) if spoken
                    else f"{_num(it.get('sentence', 0))} words")
            out.append(f"<b>{word}</b>: paragraph {it.get('para')}, sentences of "
                       f"{e(size)}: " + tc._go(res, f"{i}:q", it.get("quote", "")))
    return out


def _model_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out: List[str] = []
    for i, it in _items(res, "peak"):
        out.append(f"<b>Peak</b>: paragraph {it.get('para')}: "
                   + tc._go(res, f"{i}:q", it.get("quote", "")))
    lulls = _items(res, "lull")
    for i, it in lulls:
        out.append(f"<b>Lull</b>: paragraph {it.get('para')}: "
                   + tc._go(res, f"{i}:q", it.get("quote", ""))
                   + (f" — {e(it['why'])}" if it.get("why") else "")
                   + faint(" (the model's note)") + tc._scored(panel, res, f"l{i}"))
    if not lulls and res.get("lull_none"):
        out.append("<b>Lull</b>: " + e("none: the tension never lets go here"))
    shape = res.get("shape") or ""
    if shape and res.get("flat"):
        out.append("<b>Shape</b>: " + e("flat: nothing here rises above low")
                   + faint(" (the model's note)") + tc._scored(panel, res, "flat"))
    elif shape:
        out.append("<b>Shape</b>: " + e(shape))
    if res.get("grouped"):
        out.append(faint(e(f"Read in groups of {ppr.GROUP} paragraphs (the short prompt for an "
                           "on-device model).")))
    out.append(faint(e("One reader's view of the tension, on the tension curve's scale "
                       "(1 calm to 5 peak).")))
    return out


def _curve_lines(res: Dict[str, Any], short: str) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    scenes = _items(res, "curve")
    whole = "the whole scene" if len(scenes) == 1 else f"these {len(scenes)} whole scenes"
    out = [faint(e(f"From the tension curve ({short or 'the model'}): its reading of {whole}, "
                   "with no new reading:"))]
    for i, it in scenes:
        word = ppr.scale_word(it.get("value"))
        out.append(f"<b>Tension</b> {it.get('value')} of 5" + (f" ({e(word)})" if word else "")
                   + (f": {e(it['why'])}" if it.get("why") else "")
                   + " — scene " + e(str(it.get("scene"))) + ": "
                   + tc._go(res, f"{i}:q", it.get("quote", "")))
    return out


def lines(panel: Any, res: Dict[str, Any], text: str = "") -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    project, _chapter = _project_chapter(panel)
    out: List[str] = []
    m = measures_of(panel, res, text)
    if m is None:
        out.append(faint(e("The measures are worked out from the words as they are now, and "
                           "these have changed.")))
    else:
        out += _measure_lines(m, res)
        out += _strip_lines(m, res)
    by = res.get("by")
    reads = not res.get("article") and pp.reads_tension(project)
    if res.get("from_curve"):
        out += _curve_lines(res, res.get("short", ""))
        out.append(tc._small_link(f"paceask:{res['_id']}",
                                  f"Ask {res.get('short') or 'the model'} about each paragraph",
                                  "Read the tension of each paragraph with the model (prompt "
                                  "18), not the scene as a whole"))
    elif by == ct.MODEL:
        out += _model_lines(panel, res)
    elif reads:
        if res.get("curve"):
            out += _curve_lines(res, res["curve"].get("short", ""))
        out.append(faint(e(pp.SCAN_CANNOT)))
    out.append(faint(e(pp.MEASURES_LINE)))
    out += _links(res, project, reads)
    return out


def _links(res: Dict[str, Any], project: Any, reads: bool) -> List[str]:
    tc = _tc()
    links = []
    if reads:
        links.append(tc._small_link(f"pacecurve:{res['_id']}", OPEN_CURVE,
                                    "The Critique's Scene outline for this "
                                    f"{pp.chapter_word(project)}: each scene's length, "
                                    "dialogue and tension, and the chart of every scene"))
    if pp.spoken(project):
        links.append(tc._small_link(f"pacemap:{res['_id']}", OPEN_MAP,
                                    "The pacing map in the Critique's Hook & Retention report: "
                                    "the stretches with nothing new, in minutes"))
    return [" · ".join(links)] if links else []


# ── The links ──────────────────────────────────────────────────────────

def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    tc = _tc()
    ce = tc._ce(panel)
    if ce is None:
        return
    if what == "paceask":
        request = dict(res.get("_request") or {}, fresh=True)
        if not request.get("passage"):
            tc.say(ce, "Highlight the words again and press Pacing and tension.")
            return
        from src.ui import tests_tab
        tests_tab._rerun(ce, request)
        return
    said = open_curve(ce) if what == "pacecurve" else open_map(ce)
    if said:
        panel._tests_said[(res["_id"], "status")] = said
        tc.draw(panel)


def _grader(ce: Any):
    from src.ui.analysis_menu import main_window_of
    mw = main_window_of(ce)
    return mw, (getattr(mw, "grader_widget", None) if mw is not None else None)


def open_curve(ce: Any) -> str:
    """Show the Critique on this chapter with its Scene outline open (the
    tension curve's ratings and chart). A sentence when it cannot."""
    word = pp.chapter_word(getattr(ce, "project", None))
    try:
        mw, grader = _grader(ce)
        if grader is None:
            return (f"The tension curve is in Revise ▸ Critique: select this {word} and open "
                    "its Scene outline.")
        from src.ui import screen_groups
        screen_groups.show(mw, grader)
        card = getattr(grader, "scorecard", None)
        cid = getattr(getattr(ce, "chapter", None), "id", "") or ""
        if card is not None and getattr(card, "report", None) is not None \
                and card._row_of(cid) >= 0:
            card.issues.outline_open = True
            card._show_chapter_row(cid)
            return ""
        return ("The tension curve appears in the Critique's Scene outline once readiness has "
                "been checked.")
    except Exception as e:
        print(f"[pace] {e}")
        return "The tension curve is in Revise ▸ Critique, in the Scene outline."


def open_map(ce: Any) -> str:
    """The pacing map is part of the Hook report (G.5): C.15's way there."""
    from src.ui import hook_card
    said = hook_card.open_full(ce)
    return said.replace("Hook & Retention.", "Hook & Retention, its Pacing part.") if said else ""
