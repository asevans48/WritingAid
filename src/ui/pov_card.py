"""Whose head?'s card in Details (piece C.5), drawn inside C.1's card
(``tests_cards.card_html``): the same heading, notice, Try again and
Go to as every other test (T4).

* The line: "planned: Mara · this scene: Mara, then Jonah in paragraph 6"
  ("point of view: Mara (most paragraphs)" when the plan sets none; "first
  person: told from inside one head"; "told by an all-knowing narrator:
  slips are not counted").
* The strip: each paragraph's number and whose head it is in, in reading
  order, so a screen reader reads it as a list; a paragraph with a slip is
  marked "slip" in words as well as colour.
* The slips (or, all-knowing or with no planned point of view, the notes),
  each with its words, Go to and Right · Not right · **Meant** (the book
  check's "Is that intended?"): the model's counted under its name, the
  scan's under "scan" (M.2).
* What the scan cannot say is said as "a model reads this" (T5).
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import whose_head as wh
from src.ui.ui_kit import PALETTE
from src.ui.seen import word_ink

SHOWN_PARAS = 40
SHOWN_SLIPS = 12


def _tc():
    from src.ui import tests_cards
    return tests_cards


def _head_words(head: str) -> str:
    if head == cp.NARRATOR:
        return "narrator"
    if head == cp.NO_ONE:
        return "no one"
    return head or wh.UNSURE


def strip(res: Dict[str, Any]) -> str:
    """"Paragraphs: 1 Mara · 2 Mara · 3 ? · 4 Jonah, slip · …"."""
    tc = _tc()
    cells = []
    paras = res.get("paras") or []
    for p in paras[:SHOWN_PARAS]:
        words = f"{int(p.get('n', 0))} {_head_words(p.get('head', ''))}"
        if p.get("slip"):
            cells.append(f"<span style='color:{word_ink('warning')}'><b>{tc._e(words)}, "
                         f"slip</b></span>")
        elif p.get("head") == wh.UNSURE:
            cells.append(tc._faint(tc._e(words)))
        else:
            cells.append(tc._e(words))
    more = len(paras) - SHOWN_PARAS
    tail = tc._faint(f" · {more} more") if more > 0 else ""
    return "Paragraphs: " + " · ".join(cells) + tail if cells else ""


def _meant(panel: Any, res: Dict[str, Any], note: str) -> str:
    """Right · Not right · Meant on one slip."""
    tc = _tc()
    links = tc._scored(panel, res, note)
    if panel._tests_said.get((res["_id"], note)) in ("right", "wrong", "meant"):
        return links
    return links.replace("</span>", " · " + tc._small_link(
        f"score:{res['_id']}:{note}:meant", "Meant",
        "Meant: the point of view moves here on purpose") + "</span>", 1)


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    tc = _tc()
    e, faint = tc._e, tc._faint
    out: List[str] = []
    by = res.get("by")
    if res.get("line"):
        out.append(e(res["line"]))
    if res.get("from_book_check"):
        ce = tc._ce(panel)
        chapter = wh._chapter_word(getattr(ce, "project", None) if ce is not None else None)
        out.append(faint(e(f"{wh.FROM_BOOK[0].upper()}{wh.FROM_BOOK[1:]}: its stored reading "
                           f"of this {chapter}, with no new call to the model.")))
    row = strip(res)
    if row:
        out.append(row)
    items = res.get("items") or []
    slips = [i for i in items if i.get("slip")]
    word = "slip" if slips else "note"
    if items:
        if not slips and res.get("omniscient"):
            out.append(faint("Where the narration enters a head (notes, not slips):"))
        elif not slips and res.get("no_plan"):
            out.append(faint("Thought and feeling verbs on more than one character (notes):"))
    for i, item in enumerate(items[:SHOWN_SLIPS]):
        who = item.get("who") or ""
        lead = f"¶{int(item.get('para', 0))}"
        if item.get("slip"):
            lead += f" into {who}'s head" if who else " a slip"
        elif who:
            lead += f" {who}"
        line = f"<b>{e(lead)}</b>: " + tc._go(res, f"{i}:q", item.get("quote", ""))
        if item.get("why"):
            line += f" — {e(item['why'])}"
        if by in (ct.MODEL, ct.SCAN):
            line += _meant(panel, res, str(i))
        out.append(line)
    if len(items) > SHOWN_SLIPS:
        out.append(faint(e(f"{len(items) - SHOWN_SLIPS} more {word}s not shown.")))
    if not items and res.get("paras") and res.get("person") != "first" \
            and not res.get("omniscient") and not res.get("empty"):
        out.append(faint("No slip found: the point of view holds here."))
    if res.get("cut"):
        n = res["cut"]
        out.append(faint(e(f"{n} more paragraph{'s' if n != 1 else ''} not read: the model is "
                           "given so many at most.")))
    if by == ct.SCAN and res.get("scan") != "off":
        if res.get("person") == "first":
            out.append(faint("Slips into another's thoughts in the first person: a model "
                             "reads this."))
        else:
            pov = res.get("planned") or "the point of view"
            out.append(faint(e(f"What each slip tells us that {pov} could not know, and "
                               "all-knowing narration: a model reads this.")))
        out.append(faint(e(ct.SCAN_LINE + (f" ({res['figure']})" if res.get("figure") else ""))))
    return out
