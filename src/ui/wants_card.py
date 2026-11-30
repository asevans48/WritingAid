"""Wants and subtext's card in Details (piece C.7), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and Go to
as every other test (T4).

* **A model's reading:** one line per speaker ("Mara wants him to stay ·
  says she doesn't care · leaves unsaid that she's afraid · deflects ·
  doesn't get it") with Right · Not right, the words where the gap shows
  with Go to, and WANTS beside the goal in their notes ("this goes beside
  their goal: …" when the two share no distinctive word, plainly); the
  TURN with Go to and Right · Not right; "everyone says what they want
  here: no subtext" as a model's note with Right · Not right.
* **Without a model (the writer's material):** for each speaker their goal
  from their notes, their share of the words, and what the text shows:
  questions left unanswered, changes of subject and lines that trail off,
  each with Go to; then "What the text shows; a model reads what they
  want." It judges nothing, so it has no Right · Not right.

The goals are read from the character's page as the card is drawn.
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.ai import character_tests as ct
from src.ai import wants_subtext as ws

MEASURES = (("unanswered", "Asks, and gets no answer in the next line"),
            ("change", "Changes the subject"),
            ("trail", "Trails off"))


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _project(panel: Any) -> Any:
    ce = _tc()._ce(panel)
    return getattr(ce, "project", None) if ce is not None else None


def _goal_line(project: Any, name: str, wants: str = "") -> str:
    goal = ws.goal_of(project, name)
    if wants:
        return ws.beside_goal(wants, goal)
    return f"their goal: {goal}" if goal else ws.NO_GOAL


def _model_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    project = _project(panel)
    items = res.get("items") or []
    out: List[str] = []
    for n, s in enumerate(res.get("speakers") or []):
        out.append(f"<b>{e(s.get('name', ''))}</b>{e(ws.speaker_line(s)[len(s.get('name', '')):])}"
                   + tc._scored(panel, res, f"s{n}"))
        i = s.get("item", -1)
        if isinstance(i, int) and 0 <= i < len(items):
            out.append("&nbsp;&nbsp;where the gap shows: "
                       + tc._go(res, f"{i}:q", items[i].get("quote", "")))
        out.append("&nbsp;&nbsp;" + faint(e(_goal_line(project, s.get("name", ""),
                                                        s.get("wants", "")))))
    turn = res.get("turn")
    if isinstance(turn, dict):
        i = turn.get("item", -1)
        quote = items[i].get("quote", "") if isinstance(i, int) and 0 <= i < len(items) else ""
        line = f"<b>The turn</b> (¶{int(turn.get('para', 0) or 0)}): " + tc._go(res, f"{i}:q", quote)
        if turn.get("who"):
            line += f" — {e(turn['who'])}"
        out.append(line + tc._scored(panel, res, "turn"))
    elif not res.get("compact"):
        out.append(faint("The model found no moment where the balance shifts."))
    if res.get("no_subtext"):
        out.append(e(ws.NO_SUBTEXT[0].upper() + ws.NO_SUBTEXT[1:]) + " "
                   + faint("(the model's note)") + tc._scored(panel, res, "plain"))
    if res.get("not_read"):
        out.append(faint(e("Speaks here, not read by the model: "
                           + ", ".join(res["not_read"]) + ".")))
    if res.get("silent"):
        out.append(faint(e("Named here but silent: " + ", ".join(res["silent"]) + ".")))
    if res.get("unknown"):
        n = res["unknown"]
        out.append(faint(e(f"{n} answer{'s' if n != 1 else ''} named someone not listed "
                           "(left out).")))
    if res.get("cut"):
        n = res["cut"]
        out.append(faint(e(f"{n} more paragraph{'s' if n != 1 else ''} not read: the model is "
                           "given so many at most.")))
    return out


def _plain_lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    project = _project(panel)
    items = res.get("items") or []
    out: List[str] = []
    for s in res.get("speakers") or []:
        name = s.get("name", "")
        lines = int(s.get("lines", 0) or 0)
        out.append(f"<b>{e(name)}</b> · {int(s.get('share', 0) or 0)}% of the words "
                   f"({lines} line{'s' if lines != 1 else ''}) · "
                   + faint(e(_goal_line(project, name))))
        for field, words in MEASURES:
            mine = [(i, it) for i, it in enumerate(items)
                    if it.get("field") == field and it.get("who") == name]
            if not mine:
                continue
            shown = " · ".join(tc._go(res, f"{i}:q", it.get("quote", ""))
                               for i, it in mine[:ws.SHOWN_EACH])
            more = len(mine) - ws.SHOWN_EACH
            out.append(f"&nbsp;&nbsp;{e(words)}: {shown}"
                       + (faint(f" · {more} more") if more > 0 else ""))
    if res.get("speakers") and not items:
        out.append(faint("Every question here gets an answer, no one changes the subject, and "
                         "no line trails off."))
    if res.get("silent"):
        out.append(faint(e("Named here but silent: " + ", ".join(res["silent"]) + ".")))
    if res.get("untagged"):
        n = res["untagged"]
        out.append(faint(e(f"{n} line{'s' if n != 1 else ''} with no speaker the text settles "
                           "(not counted).")))
    out.append(faint(e(ws.TEXT_SHOWS)))
    return out


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    if res.get("by") == ct.MODEL:
        return _model_lines(panel, res)
    return _plain_lines(panel, res)
