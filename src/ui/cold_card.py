"""Cold read's card in Details (piece C.6), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and Go to
as every other test (T4).

* **A model's reading** sets each answer beside the writer's own material,
  never as a verdict: WHO beside the character's notes ("not in your
  characters" for a name with no page), WHERE and WHEN beside the chapter
  plan's setting and time (and, in a true story, the timeline's dates for
  this chapter, F.9: shown here, never sent), WHAT HAPPENED, NEXT beside the
  planned events that come after ("a first reader sees this coming", a note
  with Right · Not right), each UNCLEAR with Go to and Right · Not right,
  and READ ON.
* **The scan's card:** each finding with Go to and Right · Not right
  (counted under "scan"), and what the scan cannot say as "a model reads
  this" (T5).
* **Copy for a reader** on every card (T8): the passage as it is with the
  six questions under it, on the clipboard; nothing is sent or stored.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import cold_read as cr

LINKS = frozenset({"coldcopy"})
FIELD_WORDS = {"name": "New name", "pronoun": "Who is it?", "opening": "No place or time"}
COPY_TIP = ("Copy the words with six questions under them, to paste into an email to a "
            "reader. Nothing is sent by the app.")


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _project(panel: Any) -> Any:
    ce = _tc()._ce(panel)
    return getattr(ce, "project", None) if ce is not None else None


def _say(project: Any, text: str) -> str:
    return cr.word(project, text)


def _characters_word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "characters", plural=True)
    except Exception:
        return "characters"


def _timeline(project: Any, chapter_id: str) -> str:
    """A true story's dated events told in this chapter (F.9), on screen
    only: "3 May 1962 (The council meets)"."""
    try:
        from src.data import people_timeline as pt
        if not chapter_id or not pt.applies(project):
            return ""
        out = []
        for ev in pt._plot_events(project):
            got = pt.event(project, ev.id)
            if chapter_id in got["chapters"] and got["date"]:
                out.append(f"{got['date']} ({ev.title})" if ev.title else got["date"])
        return "; ".join(out[:3])
    except Exception:
        return ""


def _beside(material: str, what: str) -> str:
    return _tc()._faint(" · " + _tc()._e(f"{what}: {material}")) if material else ""


def _who_lines(panel: Any, res: Dict[str, Any], project: Any) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    chars = {c.name: c for c in ct.characters(project)}
    out = []
    for w in res.get("who") or []:
        line = (f"<b>{e(w.get('name'))}</b>: {e(cr.first_reader(project))} takes them as "
                f"“{e(w.get('as_'))}”")
        card = chars.get(w.get("card") or "")
        if card is not None:
            notes = cp.card_text(card) or "(no notes yet)"
            line += faint(" · " + e(f"your notes: {cp._clip(notes, 140)}"))
        elif (w.get("name") or "")[:1].isupper():
            line += faint(" · " + e(f"not in your {_characters_word(project)}"))
        out.append(line)
    return out


def _quote_item(res: Dict[str, Any], field: str) -> Optional[int]:
    return next((i for i, it in enumerate(res.get("items") or []) if it.get("field") == field),
                None)


def _said_line(res: Dict[str, Any], field: str, plan: str, label: str,
               cannot: str) -> str:
    """"Where: on a pier · from “the pier was empty” Go to · your plan: …"."""
    tc = _tc()
    e = tc._e
    said = res.get(field) or {}
    if said.get("unsure") or not said.get("answer"):
        line = f"<b>{label}</b>: {e(cannot)}"
    else:
        line = f"<b>{label}</b>: {e(said['answer'])}"
        i = _quote_item(res, field)
        if i is not None:
            line += " · from " + tc._go(res, f"{i}:q", res["items"][i].get("quote"))
    return line + _beside(plan, "your plan")


def _plan(panel: Any, res: Dict[str, Any]) -> Dict[str, str]:
    """The chapter plan's setting and time as they are now (never stored
    with a reading: the writer's own material, read when drawn)."""
    ce = _tc()._ce(panel)
    chapter = getattr(ce, "chapter", None) if ce is not None else None
    if chapter is not None and getattr(chapter, "id", "") == res.get("chapter_id"):
        return cr.plan_of(chapter)
    return res.get("plan") or {}


def _model_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    project = _project(panel)
    plan = _plan(panel, res)
    fr = cr.first_reader(project)
    out = [faint(e(f"{fr[0].upper()}{fr[1:]} given nothing but these words (no notes, no "
                   "story so far):"))]
    out += _who_lines(panel, res, project)
    out.append(_said_line(res, "where", plan.get("where", ""), "Where",
                          f"{fr} can't tell where this is"))
    when = res.get("when")
    timeline = _timeline(project, res.get("chapter_id", ""))
    if when is not None or plan.get("when") or timeline:
        line = _said_line(res, "when", plan.get("when", ""), "When",
                          f"{fr} can't tell when this is") if when is not None \
            else "<b>When</b>: " + faint("not asked of a compact model") + \
            _beside(plan.get("when", ""), "your plan")
        out.append(line + _beside(timeline, "your timeline"))
    if res.get("happened"):
        out.append(f"<b>What happened</b>: {e(res['happened'])}")
    nxt = res.get("next") or {}
    if nxt.get("text"):
        line = f"<b>Next</b>: they expect “{e(nxt['text'])}”"
        if nxt.get("coming"):
            line += (" · " + e(_say(project, f"{fr} sees this coming: your plan has "
                                             f"“{nxt['coming']}” later in this chapter"))
                     + tc._scored(panel, res, "next"))
        elif nxt.get("later"):
            line += faint(" · " + e(_say(project, "not one of the events your plan has later "
                                                  "in this chapter")))
        out.append(line)
    unclear = [(i, it) for i, it in enumerate(res.get("items") or [])
               if it.get("field") == "unclear"]
    if unclear:
        out.append(faint(e(f"Where {fr} got lost:")))
    for i, it in unclear:
        line = f"&nbsp;&nbsp;¶{int(it.get('para', 0))} " + tc._go(res, f"{i}:q", it.get("quote"))
        if it.get("why"):
            line += f" — {e(it['why'])}"
        out.append(line + tc._scored(panel, res, str(i)))
    if not unclear:
        out.append(faint("Nothing unclear, the model says."))
    if res.get("read_on"):
        out.append(f"<b>Read on</b>: {e(res['read_on'])}")
    elif not res.get("compact"):
        out.append("<b>Read on</b>: " + faint("the model found no question pulling it on"))
    if res.get("cut"):
        n = res["cut"]
        out.append(faint(e(f"{n} more paragraph{'s' if n != 1 else ''} not read: the model is "
                           "given so many at most.")))
    return out


def _scan_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out = []
    items = res.get("items") or []
    for i, it in enumerate(items):
        label = FIELD_WORDS.get(it.get("field"), "Note")
        line = f"<b>{e(label)}</b>: " + tc._go(res, f"{i}:q", it.get("quote"))
        if it.get("why"):
            line += f" — {e(it['why'])}"
        out.append(line + tc._scored(panel, res, str(i)))
    if res.get("scan") != "off":
        if not items:
            out.append(faint(e("Nothing here that the scan sees "
                               f"{cr.first_reader(_project(panel))} tripping on.")))
        fr = cr.first_reader(_project(panel))
        out.append(faint(e(f"Who {fr} takes each person to be, what happened, what they "
                           "expect next and what pulls them on: a model reads this.")))
        out.append(faint(e(ct.SCAN_LINE + (f" ({res['figure']})" if res.get("figure") else ""))))
    else:
        plan = _plan(panel, res)
        project = _project(panel)
        if plan.get("where") or plan.get("when"):
            out.append(e(_say(project, "Your plan for this chapter: ")
                         + " · ".join(b for b in (f"where: {plan.get('where')}"
                                                  if plan.get("where") else "",
                                                  f"when: {plan.get('when')}"
                                                  if plan.get("when") else "") if b)))
        out.append(faint(e("The six questions to ask a reader: "
                           + " ".join(cr.QUESTIONS))))
    return out


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    body = _model_lines(panel, res) if res.get("by") == ct.MODEL else _scan_lines(panel, res)
    body.append(tc._small_link(f"coldcopy:{res['_id']}", "Copy for a reader", COPY_TIP))
    return body


# ── Copy for a reader ──────────────────────────────────────────────────

def words_of(panel: Any, res: Dict[str, Any]) -> str:
    """The words the card read: from its request while the app runs, else
    from the text where they were, if they are still there ("" if not)."""
    passage = (res.get("_request") or {}).get("passage")
    if passage is not None:
        return passage.text
    ce = _tc()._ce(panel)
    if ce is None:
        return ""
    text = ce.editor.toPlainText()
    a, b = res.get("start", -1), res.get("end", -1)
    if a is not None and b is not None and 0 <= a < b <= len(text) and ct.is_current(res, text):
        return text[a:b]
    return ""


def copy_for_reader(panel: Any, res: Dict[str, Any]) -> bool:
    """The passage and the six questions on the clipboard; nothing sent,
    nothing stored."""
    from PyQt6.QtWidgets import QApplication
    tc = _tc()
    words = words_of(panel, res)
    if not words:
        panel._tests_said[(res["_id"], "status")] = ("The words have changed since: highlight "
                                                     "them and run Cold read again.")
        tc.draw(panel)
        return False
    if QApplication.instance() is not None:
        QApplication.clipboard().setText(cr.reader_copy(words))
    panel._tests_said[(res["_id"], "status")] = ("Copied the words and six questions for a "
                                                 "reader. Nothing was sent.")
    tc.draw(panel)
    return True


def on_link(panel: Any, what: str, parts: List[str], res: Dict[str, Any]) -> None:
    if what == "coldcopy":
        copy_for_reader(panel, res)
