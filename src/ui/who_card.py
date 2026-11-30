"""Who said it?'s card in Details (piece C.4), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and
Right · Not right as every other test (T4).

* The figure beside chance ("9 of 12 right; chance is 4 in 12"), who was
  mistaken for whom, and a note where two speakers are mistaken for each
  other in three lines or more ("Mara and Jonah sound alike here", with
  Right · Not right: the model's under its name, the scan's under "scan").
* Each line with the speaker chosen and the tagged one, a tick or a cross,
  and Go to (selects the words; nothing changes).
* **Try it yourself** (T8): the lines with the names hidden and a menu on
  each; **Show the answers** gives the writer's score as a card of its own
  (by "You"), beside the scan's and the model's. **Keep the score** keeps a
  scan's or the writer's score (T9); nothing is kept until then.

The words for what is told apart come from ``WORDS`` by the result's kind,
so C.12 (whose narration?) draws narrators and passages with the same card
(``narration_card`` adds its *This passage* line above it).
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.ai import character_prompts as cp
from src.ai import character_tests as ct

WORDS = {"who": {"unit": "line", "units": "lines", "doing": "speaking", "people": "speakers"},
         # C.12: narrators and passages ({ch}: the kind's word for chapters)
         "narration": {"unit": "passage", "units": "passages", "doing": "telling it",
                       "people": "narrators",
                       "lead": "By their measured telling alone (sentence length, person and "
                               "tense, punctuation, how sentences open)",
                       "alike": "{a}'s and {b}'s {ch} read alike",
                       "alike_measured": " (their {ch} measure the same)",
                       "mistaken": "{a}'s {ch} taken for {b}'s {n}",
                       "key": "{x}'s {c}", "go": "ngo", "clip": 0,
                       "pick": "The narrators' names are hidden. Pick whose telling each "
                               "passage is, then Show the answers.",
                       "why": "What in the telling points to each narrator: a model reads "
                              "this."}}
SHOWN_LINES = 20
TRY = "Try it yourself"
SHOW = "Show the answers"
KEEP = "Keep the score"
CANT_TELL = "Can't tell"
LINKS = ("try", "pick", "answers", "untry", "keepscore")


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _words(res: Dict[str, Any]) -> Dict[str, str]:
    return WORDS.get(res.get("kind", ""), WORDS["who"])


def _who(res: Dict[str, Any]) -> str:
    by = res.get("by")
    if by == ct.SCAN:
        return "the scan"
    if by == ct.YOU:
        return "You"
    return res.get("short") or res.get("model") or "the model"


def _fig(s: Dict[str, Any], choices: int) -> str:
    chance = cp.chance_words(s.get("scored", 0), choices)
    return f"{s.get('right', 0)} of {s.get('scored', 0)}" + (f"; {chance}" if chance else "")


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint, link = tc._e, tc._faint, tc._small_link
    w = _words(res)
    rid = res["_id"]
    out: List[str] = []
    trying = panel._tests_said.get((rid, "try"))
    s = res.get("score") or {}
    choices = int(s.get("choices") or len(res.get("measured") or []) or 1)
    by = res.get("by")
    chs = res.get("chapters_word") or (res.get("chapter_word") or "chapter") + "s"
    if trying is None and s.get("scored"):
        lead = _who(res)
        lead = lead[0].upper() + lead[1:]
        if by == ct.SCAN:
            from src.ai import who_said_it as ws
            lead = f"{w.get('lead') or ws.SCAN_WORDS}, the scan"
        fig = (f"{lead} told who was {w['doing']} in {s['right']} of {s['scored']} "
               f"{w['units']}")
        chance = cp.chance_words(s["scored"], choices)
        out.append(e(fig + (f"; {chance}." if chance else ".")))
        if s.get("unsure"):
            out.append(faint(e(f"{s['unsure']} unsure, counted as wrong.")))
        beside = res.get("beside") or {}
        if by == ct.YOU and beside:
            out.append(faint(e(" · ".join(f"{'The scan' if k == 'scan' else k}: "
                                          f"{_fig(v, int(v.get('choices') or choices))}"
                                          for k, v in beside.items()))))
        elif by == ct.MODEL and res.get("scan_score"):
            v = res["scan_score"]
            out.append(faint(e(f"The scan: {_fig(v, int(v.get('choices') or choices))}.")))
        for i, (a, b, n) in enumerate(res.get("alike") or []):
            why = (f" (mistaken for each other in {n} {w['units']})" if n else
                   w.get("alike_measured", " (their usual lines measure the same)").format(ch=chs))
            said = w.get("alike", "{a} and {b} sound alike here").format(a=a, b=b, ch=chs)
            note = f"<b>{e(said)}</b>{e(why)}"
            if by in (ct.SCAN, ct.MODEL):
                note += tc._scored(panel, res, f"a{i}")
            out.append(note)
        for name, row in (res.get("mistaken") or {}).items():
            if w.get("mistaken"):
                out.append(", ".join(e(w["mistaken"].format(a=name, b=o, n=cp.times(n), ch=chs))
                                     for o, n in sorted(row.items(), key=lambda kv: -kv[1])))
                continue
            bits = [f"mistaken for {e(o)} {cp.times(n)}" for o, n in
                    sorted(row.items(), key=lambda kv: -kv[1])]
            out.append(f"<b>{e(name)}</b>: " + ", ".join(bits))
    if res.get("left_out"):
        out.append(faint(e((res.get("left_out_words") or "Left out (fewer than five lines "
                            f"elsewhere in the {res.get('where') or 'manuscript'})") + ": "
                           + ", ".join(res["left_out"]) + ".")))
    if res.get("not_asked"):
        out.append(faint(e(f"Not asked (the model is given {len(res.get('measured') or [])} "
                           f"{w.get('people', 'speakers')} at most): "
                           + ", ".join(res["not_asked"]) + ".")))
    if res.get("cut"):
        n = res["cut"]
        out.append(faint(e(f"{n} more {w['unit'] if n == 1 else w['units']} left out: the "
                           "model is given so many at most.")))
    if res.get("unknown"):
        n = res["unknown"]
        out.append(faint(e(f"{n} answer{'s' if n != 1 else ''} named someone not in the list "
                           "(dropped).")))
    rows = res.get("items") or []
    if trying is not None:
        out += _trying(panel, res, trying)
    else:
        for i, r in enumerate(rows[:SHOWN_LINES]):
            out.append(_row(res, i, r))
        if len(rows) > SHOWN_LINES:
            out.append(faint(e(f"{len(rows) - SHOWN_LINES} more {w['units']} not shown.")))
        links = []
        if by != ct.YOU and any(r.get("tagged") for r in rows):
            links.append(link(f"try:{rid}", TRY, f"The {w['units']} with the names hidden: "
                              f"pick {'a speaker' if w['unit'] == 'line' else 'a narrator'} "
                              "for each, then see the answers"))
        if by in (ct.SCAN, ct.YOU) and s.get("scored"):
            if res.get("kept") or panel._tests_said.get((rid, "kept")):
                links.append(faint("score kept"))
            else:
                links.append(link(f"keepscore:{rid}", KEEP, "Keep this score with the "
                                  "chapter's readings (nothing is kept until you do)"))
        if links:
            out.append(" · ".join(links))
    if by == ct.SCAN and res.get("scan") != "off" and s.get("scored"):
        out.append(faint(e(w.get("why") or "What in the wording points to each speaker: a "
                           "model reads this.")))
        out.append(faint(e(ct.SCAN_LINE + f" ({_scan_figure(res)})")))
    return out


def _scan_figure(res: Dict[str, Any]) -> str:
    if res.get("kind") == "narration":            # C.12
        from src.ai import prompts_narration as pn
        return pn.narration_scan_figure()
    return cp.who_scan_figure()


def _mark(r: Dict[str, Any], w: Dict[str, str] = WORDS["who"], ch: str = "chapter") -> str:
    tagged, chosen = r.get("tagged", ""), r.get("chosen", "")
    if w.get("key"):                              # C.12: "Mara's chapter" is the answer key
        key = w["key"].format(x=tagged, c=ch)
        if chosen == tagged and r.get("scored"):
            return f"{key} ✓"
        if not r.get("scored"):
            return f"{key} (not asked)" if r.get("cut") else f"{key} (not scored)"
        if not chosen or chosen == cp.UNSURE:
            return f"unsure ✗ ({key})"
        return f"reads like {chosen}; {key} ✗"
    if not tagged:
        return "no answer key" + (f"; chose {chosen}" if chosen and chosen != cp.UNSURE else "")
    if not r.get("scored"):
        if r.get("cut"):
            return f"{tagged} (not asked)"
        return f"{tagged} (not scored)"
    if chosen == tagged:
        return f"{tagged} ✓"
    if not chosen or chosen == cp.UNSURE:
        return f"unsure ✗ (tagged {tagged})"
    return f"chose {chosen}, tagged {tagged} ✗"


def _row(res: Dict[str, Any], i: int, r: Dict[str, Any]) -> str:
    tc = _tc()
    w = _words(res)
    if w.get("go"):                               # C.12: in its own chapter, opened if need be
        go = (f"“{tc._e(cp._clip(r.get('line', ''), 90))}” "
              + tc._small_link(f"{w['go']}:{res['_id']}:{i}", "Go to",
                               "Show these words in their chapter"))
    else:
        go = tc._go(res, f"{i}:w", r.get("line", ""))
    line = f"[{int(r.get('n', i + 1))}] " + go
    line += " — " + tc._e(_mark(r, w, res.get("chapter_word") or "chapter"))
    if r.get("why"):
        line += tc._faint(" · " + tc._e(r["why"]))
    return line


def _trying(panel: Any, res: Dict[str, Any], picks: Dict[int, str]) -> List[str]:
    from src.ai import who_said_it as ws
    tc = _tc()
    e, link = tc._e, tc._small_link
    rid = res["_id"]
    w = _words(res)
    out = [tc._faint(w.get("pick") or "The names are hidden. Pick who says each line, then "
                     "Show the answers.")]
    clip = w.get("clip", 90)
    for r in ws.self_test_rows(res)[:SHOWN_LINES]:
        n = int(r["n"])
        chosen = picks.get(n, "")
        words = cp._clip(r.get("line", ""), clip) if clip else " ".join(r.get("line", "").split())
        out.append(f"[{n}] “{e(words)}” "
                   + link(f"pick:{rid}:{n}", f"{chosen or 'Who?'} ▾",
                          "Pick the speaker" if w["unit"] == "line" else "Pick the narrator"))
    out.append(link(f"answers:{rid}", SHOW, "Your score beside the scan's and the model's")
               + " · " + link(f"untry:{rid}", "Stop"))
    return out


# ── Links ──────────────────────────────────────────────────────────────

def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    tc = _tc()
    rid = res["_id"]
    if what == "try":
        panel._tests_said[(rid, "try")] = {}
    elif what == "untry":
        panel._tests_said.pop((rid, "try"), None)
    elif what == "pick" and len(parts) > 2:
        _menu(panel, res, int(parts[2]))
        return
    elif what == "answers":
        show_answers(panel, res)
        return
    elif what == "keepscore":
        keep_score(panel, res)
        return
    tc.draw(panel)


def pick(panel: Any, res: Dict[str, Any], n: int, name: str) -> None:
    """The writer's speaker for line ``n`` ("" or Can't tell: unsure)."""
    picks = panel._tests_said.setdefault((res["_id"], "try"), {})
    picks[int(n)] = "" if name == CANT_TELL else name
    _tc().draw(panel)


def _menu(panel: Any, res: Dict[str, Any], n: int) -> None:
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QCursor
    from PyQt6.QtWidgets import QMenu
    label = getattr(panel, "tests_label", None)
    if label is None:
        return
    menu = QMenu(label)
    menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
    for name in list(res.get("speakers") or []) + [CANT_TELL]:
        act = menu.addAction(name)
        act.triggered.connect(lambda _=False, nm=name: pick(panel, res, n, nm))
    menu.popup(QCursor.pos())


def show_answers(panel: Any, res: Dict[str, Any]) -> Dict[str, Any]:
    """The writer's score, as a card of its own (by "You"), at the top."""
    from src.ai import who_said_it as ws
    tc = _tc()
    picks = panel._tests_said.pop((res["_id"], "try"), None) or {}
    mine = ws.self_test(res, picks)
    if res.get("by") == ct.SCAN and res.get("scan") == "off":
        mine["beside"] = {}
    for other in panel._tests:                    # a model's reading of the same words
        if other is res or other.get("kind") != res.get("kind") or other.get("by") != ct.MODEL:
            continue
        if (other.get("start"), other.get("end")) == (res.get("start"), res.get("end")) \
                and (other.get("score") or {}).get("scored"):
            mine["beside"].setdefault(other.get("short") or other.get("model") or "the model",
                                      other["score"])
    ce = tc._ce(panel)
    if ce is not None:
        return tc.add(ce, mine)
    mine = tc._with_id(mine)
    panel._tests.insert(0, mine)
    tc.draw(panel)
    return mine


def keep_score(panel: Any, res: Dict[str, Any]) -> bool:
    """Keep the score (T9): only now is a scan's or the writer's result kept."""
    from src.ai import who_said_it as ws
    tc = _tc()
    ce = tc._ce(panel)
    project = getattr(ce, "project", None) if ce is not None else None
    if project is None or not ws.keep_score(project, res):
        panel._tests_said[(res["_id"], "status")] = "The score could not be kept."
        tc.draw(panel)
        return False
    panel._tests_said[(res["_id"], "kept")] = "kept"
    res["kept"] = True
    tc.draw(panel)
    return True
